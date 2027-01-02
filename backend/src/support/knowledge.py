import re
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import AwareDatetime, Field
from sqlalchemy import Connection, text

from support.auth import DB, Actor, Admin
from support.db import audit
from support.providers import normalize, topic, unsafe_reply, untrusted
from support.tickets import Category, Input, Language, Record

router = APIRouter(prefix="/documents")
Scope = Literal["team", "supervisor"]


class Article(Input):
    title: str = Field(min_length=2, max_length=150)
    language: Language
    category: Category
    body: str = Field(min_length=1, max_length=32000)
    valid_until: AwareDatetime | None = None


class NewArticle(Article):
    scope: Scope = "team"


class Revision(Article):
    revision: int = Field(gt=0)


class Publication(Input):
    revision: int = Field(gt=0)
    state: Literal["active", "archived"]


def chunks(body: str) -> list[str]:
    parts = []
    current = ""
    for line in body.splitlines():
        line = line.strip()
        if not line:
            if current:
                parts.append(current)
                current = ""
            continue
        if len(current) + len(line) + int(bool(current)) > 1200:
            raise HTTPException(422, "Use paragraphs up to 1200 characters")
        current = (current + " " + line).strip()
    if current:
        parts.append(current)
    if not parts or len(parts) > 100:
        raise HTTPException(422, "Expected 1 to 100 paragraphs")
    return parts


def write(db: Connection, actor: Admin, doc: int, revision: int, data: Article) -> Record:
    params = dict(
        doc=doc,
        rev=revision,
        author=actor.id,
        title=data.title,
        lang=data.language,
        category=data.category,
        expiry=data.valid_until,
    )
    db.execute(
        text("""
        INSERT INTO document_versions(document_id,revision,author_id,title,language,category,valid_until)
        VALUES (:doc,:rev,:author,:title,:lang,:category,:expiry)
    """),
        params,
    )
    db.execute(
        text("""
        INSERT INTO document_chunks(document_id,revision,position,body,search)
        VALUES (:doc,:rev,:pos,:body,
          to_tsvector(CASE WHEN :lang='it' THEN 'italian'::regconfig ELSE 'english'::regconfig END, :body))
    """),
        [{**params, "pos": pos, "body": part} for pos, part in enumerate(chunks(data.body), 1)],
    )
    audit(db, actor.id, "document.write", f"document/{doc}/v{revision}")
    return {"id": doc, "revision": revision, "state": "draft"}


@router.post("", status_code=201)
def create(data: NewArticle, actor: Admin, db: DB) -> Record:
    doc = db.scalar(
        text("INSERT INTO documents(scope,state) VALUES (:scope,'draft') RETURNING id"),
        dict(scope=data.scope),
    )
    return write(db, actor, doc, 1, data)


@router.post("/{doc}/revisions", status_code=201)
def revise(doc: int, data: Revision, actor: Admin, db: DB) -> Record:
    revision = db.scalar(
        text("""
        UPDATE documents SET current_revision=current_revision+1,state='draft'
        WHERE id=:doc AND current_revision=:rev RETURNING current_revision
    """),
        dict(doc=doc, rev=data.revision),
    )
    if not revision:
        raise HTTPException(409, "Reload document")
    return write(db, actor, doc, revision, data)


@router.put("/{doc}/publication")
def publish(doc: int, data: Publication, actor: Admin, db: DB) -> Record:
    row = (
        db.execute(
            text("""
        UPDATE documents d SET state=:state FROM document_versions v
        WHERE d.id=:doc AND d.current_revision=:rev AND v.document_id=d.id AND v.revision=:rev
        AND d.state<>:state AND (:state='archived' OR
        (d.state='draft' AND (v.valid_until IS NULL OR v.valid_until>now())))
        RETURNING d.id,d.current_revision AS revision,d.state
    """),
            dict(doc=doc, rev=data.revision, state=data.state),
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(409, "Stale, expired or unavailable revision")
    audit(db, actor.id, "document." + data.state, f"document/{doc}/v{data.revision}")
    return dict(row)


@router.get("")
def catalog(actor: Actor, db: DB) -> list[Record]:
    return [
        dict(row)
        for row in db.execute(
            text("""
        SELECT d.id,d.scope,d.state,v.title,v.revision,v.category,v.language,v.valid_until
        FROM documents d JOIN document_versions v ON d.id=v.document_id AND d.current_revision=v.revision
        WHERE :admin OR (d.state='active' AND (v.valid_until IS NULL OR v.valid_until>now())
          AND (d.scope='team' OR :lead)) ORDER BY d.id DESC
    """),
            dict(admin=actor.role == "admin", lead=actor.role == "supervisor"),
        ).mappings()
    ]


@router.get("/{doc}/revisions/{revision}")
def read(doc: int, revision: int, actor: Actor, db: DB) -> Record:
    row = (
        db.execute(
            text("""
        SELECT v.*,d.scope,d.state,string_agg(c.body,E'\\n\\n' ORDER BY c.position) AS body
        FROM document_versions v JOIN documents d ON v.document_id=d.id
        JOIN document_chunks c ON c.document_id=d.id AND c.revision=v.revision
        WHERE d.id=:doc AND v.revision=:rev AND (:admin OR
          (d.current_revision=v.revision AND d.state='active' AND (d.scope='team' OR :lead)
           AND (v.valid_until IS NULL OR v.valid_until>now())))
        GROUP BY v.document_id,v.revision,d.id
    """),
            dict(
                doc=doc, rev=revision, admin=actor.role == "admin", lead=actor.role == "supervisor"
            ),
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(404, "Document unavailable")
    audit(db, actor.id, "document.read", f"document/{doc}/v{revision}")
    return dict(row)


def retrieve(
    db: Connection,
    actor: Actor | None,
    query: str,
    language: Language,
    category: Category,
    *,
    customer_safe: bool = False,
) -> list[Record]:
    # Scope is applied before ranking. Only team material can become a customer excerpt.
    # Lock the cited revision through the current authorization transaction.
    lock = " FOR SHARE OF d" if customer_safe else ""
    rows = db.execute(
        text(
            """
        WITH terms AS (SELECT plainto_tsquery(
          CASE WHEN :lang='it' THEN 'italian'::regconfig ELSE 'english'::regconfig END,:query) AS q)
        SELECT d.id,v.revision,c.position,v.title,c.body,ts_rank_cd(c.search,terms.q) AS rank,
        :safe AND EXISTS (
          SELECT FROM document_chunks peer WHERE peer.document_id=d.id
          AND peer.revision=v.revision AND peer.position<>c.position
        ) AS partial
        FROM documents d JOIN document_versions v ON d.id=v.document_id AND d.current_revision=v.revision
        JOIN document_chunks c ON c.document_id=d.id AND c.revision=v.revision CROSS JOIN terms
        WHERE d.state='active' AND (v.valid_until IS NULL OR v.valid_until>clock_timestamp())
        AND (d.scope='team' OR :lead) AND v.language=:lang AND v.category=:category
        AND c.search @@ terms.q ORDER BY rank DESC, d.id,c.position LIMIT 5
    """
            + lock
        ),
        dict(
            query=query,
            lang=language,
            category=category,
            safe=customer_safe,
            lead=actor is not None and actor.role == "supervisor" and not customer_safe,
        ),
    ).mappings()
    hits = [dict(row) for row in rows]
    if not customer_safe:
        for hit in hits:
            hit.pop("partial")
    return hits


# PostgreSQL may discard key interrogatives, negations and short country codes.
# Require preserved intent and avoid quoting conditions out of context.
restricted = re.compile(
    r"\b(?:only|unless|except\w*|if|eligible|international|domestic|abroad|internal|confidential|"
    r"solo|soltanto|esclus\w*|salvo|tranne|se|riservat\w*|intern[oaie]|estero|nazional\w*|"
    r"internazional\w*|business|premium|wholesale|ingrosso|staff)\b"
)
questions = (
    (
        r"\b(?:when|how long|quando|quanto tempo)\b",
        r"\b(?:day\w*|hour\w*|time\w*|giorn\w*|or[ae]|temp[io])\b",
    ),
    (
        r"\b(?:how much|quanto costa\w*|quanto cost\w*)\b",
        r"\b(?:cost\w*|price\w*|fees?|prezz\w*|spes[ae]|free|gratis|gratuit\w*)\b|[€$£]",
    ),
    (r"\b(?:where|dove)\b", r"\b(?:at|on|under|in|al|alla|presso|sul|nella|nel)\b"),
)


def applicable(query: str, hit: Record, category: Category) -> bool:
    # A paragraph may omit a condition in the preceding or following paragraph.
    if hit["partial"] or topic(hit["body"]) != category:
        return False
    source = hit["title"] + " " + hit["body"]
    if unsafe_reply(source) or untrusted.search(source):
        return False
    body, request = normalize(hit["body"]), normalize(query)
    if restricted.search(normalize(source)):
        return False
    if re.search(r"\b(?:not|never|no|without|non|mai|senza)\b|n['’]t\b", request):
        return False
    # Stemming and stop-word removal can lose customer-specific qualifiers.
    for token in re.findall(r"\b(?:[A-Z]{2,3}|\d+)\b", query):
        if not re.search(r"\b" + token.casefold() + r"\b", body):
            return False
    return all(not re.search(ask, request) or re.search(answer, body) for ask, answer in questions)


@router.get("/search")
def search(
    actor: Actor,
    db: DB,
    q: Annotated[str, Query(min_length=2, max_length=200)],
    language: Language,
    category: Category,
) -> list[Record]:
    return retrieve(db, actor, q, language, category)
