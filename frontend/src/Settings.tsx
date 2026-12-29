import { useState } from "react";
import {
  Archive,
  BookOpen,
  Check,
  ChevronLeft,
  ChevronRight,
  Plus,
  Search,
  UserRoundPlus,
  ShieldCheck,
  LockKeyhole,
} from "lucide-react";
import {
  useAction,
  useLang,
  useName,
  useUser,
  useRequest,
  api,
  fields,
  roles,
  categories,
  Pick,
  Notice,
  Empty,
  Badge,
  type User,
  type FormEventData,
} from "./core";
import type { Article, Evidence } from "./model";

function Users() {
  const me = useUser(),
    t = useLang(),
    a = useAction();
  const users = useRequest<User[]>("users");
  function create(e: FormEventData) {
    const form = e.currentTarget,
      data = fields(e);
    void a.act(async () => {
      await api("users", data);
      form.reset();
      users.retry();
    });
  }
  return (
    <>
      <section className="panel padded">
        <h2>
          <UserRoundPlus />
          {t("Nuovo account", "New account")}
        </h2>
        <form onSubmit={create} className="grid">
          <label>
            {t("Nome utente", "Username")}
            <input
              name="username"
              required
              pattern="[a-z0-9._\\-]{3,48}"
              autoComplete="off"
              maxLength={48}
            />
          </label>
          <Pick name="role" choices={roles} label={t("Ruolo", "Role")} />
          <label>
            {t(
              "Password di prova · almeno 15 caratteri",
              "Demo password · 15 characters minimum",
            )}
            <input
              type="password"
              autoComplete="new-password"
              name="password"
              minLength={15}
              maxLength={128}
              required
            />
          </label>
          <button disabled={a.busy} className="primary">
            {t("Crea account", "Create account")}
          </button>
        </form>
      </section>
      {a.feedback}
      <section className="panel padded">
        <h2>{t("Gestione accessi", "Access management")}</h2>
        {users.data ? (
          users.data.map((u) => (
            <form
              key={u.id + "-" + u.role + "-" + u.active}
              className="userControl"
              onSubmit={(e) => {
                const data = fields(e);
                void a.act(
                  async () => {
                    await api(
                      "users/" + u.id + "/access",
                      { role: data.role, active: data.active === "on" },
                      "PUT",
                    );
                    users.retry();
                  },
                  t(
                    "Salvare e revocare tutte le sessioni di ",
                    "Save and revoke all sessions for ",
                  ) +
                    u.username +
                    "?",
                );
              }}
            >
              <b>
                {u.username} <small>#{u.id}</small>
              </b>
              <fieldset disabled={u.id === me.id || a.busy}>
                <Pick
                  name="role"
                  choices={roles}
                  value={u.role}
                  label={t("Ruolo", "Role")}
                />
                <label className="check">
                  <input
                    name="active"
                    type="checkbox"
                    defaultChecked={u.active}
                  />
                  {t("Attivo", "Active")}
                </label>
                <button>{t("Salva", "Save")}</button>
                <button
                  type="button"
                  onClick={() =>
                    a.act(
                      () => api("users/" + u.id + "/revoke", {}),
                      t(
                        "Revocare tutte le sessioni di ",
                        "Revoke all sessions for ",
                      ) +
                        u.username +
                        "?",
                    )
                  }
                >
                  {t("Revoca sessioni", "Revoke sessions")}
                </button>
              </fieldset>
            </form>
          ))
        ) : (
          <Notice error={users.error} retry={users.retry} />
        )}
      </section>
    </>
  );
}

export function Settings() {
  const t = useLang(),
    fmt = useName(),
    user = useUser();
  return (
    <div className="stack">
      <h1>{t("Impostazioni", "Settings")}</h1>
      <section className="panel padded">
        <h2>
          <ShieldCheck />
          {user.username} · {fmt(user.role)}
        </h2>
        <dl className="stats">
          <div>
            <dt>{t("Analisi", "Analysis")}</dt>
            <dd>{t("Simulatore locale", "Local simulator")}</dd>
          </div>
          <div>
            <dt>{t("Posta", "Mail")}</dt>
            <dd>{t("Ricevuta locale", "Local receipt")}</dd>
          </div>
          <div>
            <dt>{t("Servizi esterni", "External integrations")}</dt>
            <dd>
              <LockKeyhole />
              {t("Disattivati", "Disabled")}
            </dd>
          </div>
          <div>
            <dt>{t("Autorizzazione", "Authorization")}</dt>
            <dd>
              {t(
                "Approvazione umana per ogni risposta",
                "Human approval for every reply",
              )}
            </dd>
          </div>
        </dl>
        <p className="hint">
          {t(
            "Ogni ticket consente tre analisi. Le modifiche richiedono una nuova revisione.",
            "Each ticket allows three analyses. Changes require a fresh review.",
          )}
        </p>
      </section>
      {user.role === "admin" && <Users />}
    </div>
  );
}

type Selected = { id: number; revision: number };
function ArticleView({
  selection,
  choose,
  close,
}: {
  selection: Selected;
  choose: (a: Selected) => void;
  close: () => void;
}) {
  const t = useLang(),
    user = useUser(),
    a = useAction();
  const { id, revision } = selection;
  const admin = user.role === "admin",
    url = "documents/" + id;
  const { data, error, retry } = useRequest<Article>(
    id ? url + "/revisions/" + revision : "documents",
  );
  if (id && !data)
    return (
      <>
        <button onClick={close}>{t("Indietro", "Back")}</button>
        <Notice error={error} retry={retry} />
      </>
    );
  const article = id ? data : undefined;
  function submit(e: FormEventData) {
    const form = fields(e);
    void a.act(
      async () => {
        const result = await api<Selected>(
          id ? url + "/revisions" : "documents",
          {
            ...form,
            ...(id ? { revision } : {}),
            valid_until: form.valid_until
              ? new Date(form.valid_until).toISOString()
              : null,
          },
        );
        choose({ id: result.id, revision: result.revision });
      },
      id
        ? t(
            "Creare una revisione? La fonte pubblicata sarà ritirata.",
            "Create a revision? The published source will be withdrawn.",
          )
        : undefined,
    );
  }
  function publish(state: string) {
    void a.act(
      async () => {
        await api(url + "/publication", { revision, state }, "PUT");
        retry();
      },
      state === "active"
        ? t(
            "Pubblicare questo testo come fonte per il team?",
            "Publish this text as a team source?",
          )
        : t("Archiviare la fonte?", "Archive this source?"),
    );
  }
  return (
    <div className="stack">
      <div className="heading">
        <h1>{article?.title ?? t("Nuovo documento", "New document")}</h1>
        <button onClick={close}>
          <ChevronLeft />
          {t("Documenti", "Documents")}
        </button>
      </div>
      <section className="panel padded formPage">
        {article && (
          <>
            <div className="row">
              <Badge value={article.state} /> v{revision}{" "}
              <Badge value={article.scope} />
              {admin && revision > 1 && (
                <button onClick={() => choose({ id, revision: revision - 1 })}>
                  {t("Precedente", "Previous")}
                </button>
              )}
            </div>
            <p className="text">{article.body}</p>
            {admin && (
              <div className="row">
                {article.state === "draft" && (
                  <button
                    className="primary"
                    disabled={a.busy}
                    onClick={() => publish("active")}
                  >
                    <Check />
                    {t("Pubblica", "Publish")}
                  </button>
                )}
                {article.state !== "archived" && (
                  <button disabled={a.busy} onClick={() => publish("archived")}>
                    <Archive />
                    {t("Archivia", "Archive")}
                  </button>
                )}
              </div>
            )}
          </>
        )}
        {admin && (
          <details open={!article}>
            <summary>
              {article
                ? t("Crea revisione", "Create revision")
                : t("Contenuto", "Article content")}
            </summary>
            <form onSubmit={submit} key={revision}>
              <label>
                {t("Titolo", "Title")}
                <input
                  required
                  name="title"
                  defaultValue={article?.title}
                  minLength={2}
                  maxLength={150}
                />
              </label>
              <div className="grid">
                <Pick
                  name="language"
                  label={t("Lingua", "Language")}
                  value={article?.language}
                  choices={["it", "en"]}
                />
                <Pick
                  name="category"
                  label={t("Categoria", "Category")}
                  choices={categories}
                  value={article?.category}
                />
                {!article && (
                  <Pick
                    name="scope"
                    label={t("Visibilità", "Visibility")}
                    choices={["team", "supervisor"]}
                  />
                )}
                <label>
                  {t(
                    "Scadenza locale facoltativa",
                    "Optional expiry, local time",
                  )}
                  <input
                    name="valid_until"
                    type="datetime-local"
                    defaultValue={
                      article?.valid_until
                        ? new Date(
                            Date.parse(article.valid_until) -
                              new Date(
                                article.valid_until,
                              ).getTimezoneOffset() *
                                60000,
                          )
                            .toISOString()
                            .slice(0, 16)
                        : ""
                    }
                  />
                </label>
              </div>
              <label>
                {t(
                  "Testo · solo procedure generali senza dati dei clienti",
                  "Body · general guidance without customer data",
                )}
                <textarea
                  required
                  name="body"
                  maxLength={32000}
                  rows={10}
                  defaultValue={article?.body}
                />
              </label>
              <small>
                {t(
                  "Separa i paragrafi con una riga vuota. Massimo 1200 caratteri per paragrafo.",
                  "Separate paragraphs with a blank line. Up to 1200 characters each.",
                )}
              </small>
              <button disabled={a.busy} className="primary">
                {t("Salva bozza", "Save draft")}
              </button>
            </form>
          </details>
        )}
        {a.feedback}
      </section>
    </div>
  );
}

function Lookup({ choose }: { choose: (s: Selected) => void }) {
  const t = useLang(),
    a = useAction();
  const [hits, results] = useState<Evidence[]>();
  return (
    <section className="panel padded">
      <form
        className="grid"
        onSubmit={(e) => {
          const query = new URLSearchParams(fields(e));
          void a.act(async () => {
            results(undefined);
            results(await api<Evidence[]>("documents/search?" + query));
          });
        }}
      >
        <label>
          {t("Cerca nel testo", "Search content")}
          <input name="q" minLength={2} maxLength={200} required />
        </label>
        <Pick
          name="category"
          choices={categories}
          label={t("Categoria", "Category")}
        />
        <Pick
          name="language"
          choices={["it", "en"]}
          label={t("Lingua", "Language")}
        />
        <button disabled={a.busy}>
          <Search />
          {t("Cerca", "Search")}
        </button>
      </form>
      {a.feedback}
      {hits?.map((hit) => (
        <button
          key={hit.id + "-" + hit.position}
          className="result"
          onClick={() => choose(hit)}
        >
          <b>
            {hit.title} · v{hit.revision} §{hit.position}
          </b>
          <span>{hit.body}</span>
        </button>
      ))}
      {hits?.length === 0 && (
        <Empty>{t("Nessuna fonte trovata.", "No matching source.")}</Empty>
      )}
    </section>
  );
}

export function Library() {
  const t = useLang(),
    fmt = useName(),
    user = useUser(),
    admin = user.role === "admin";
  const [selection, choose] = useState<Selected>();
  const [filter, search] = useState("");
  const { data, error, retry } = useRequest<Article[]>(
    "documents",
    selection?.id,
  );
  const [previous, change] = useState(0);
  if (selection)
    return (
      <ArticleView
        key={selection.id + "-" + selection.revision}
        selection={selection}
        choose={choose}
        close={() => {
          choose(undefined);
          change(0);
          retry();
        }}
      />
    );
  const visible = data?.filter((a) =>
    a.title.toLocaleLowerCase().includes(filter.toLocaleLowerCase()),
  );
  return (
    <div className="stack">
      <div className="heading">
        <h1>{t("Base di conoscenza", "Knowledge base")}</h1>
        {admin && (
          <button
            className="primary"
            onClick={() => choose({ id: 0, revision: 0 })}
          >
            <Plus />
            {t("Nuovo documento", "New document")}
          </button>
        )}
      </div>
      {!admin && <Lookup choose={choose} />}
      <section className="panel">
        <div className="sectionHead">
          <h2>
            <BookOpen />
            {t("Documenti", "Documents")}
          </h2>
          <input
            type="search"
            aria-label={t("Filtra titoli", "Filter titles")}
            placeholder={t("Filtra titoli", "Filter titles")}
            onChange={(e) => search(e.target.value)}
          />
        </div>
        {!visible ? (
          <Notice error={error} retry={retry} />
        ) : !visible.length ? (
          <Empty>
            {t("Nessun documento disponibile.", "No documents available.")}
          </Empty>
        ) : (
          visible.map((article) => (
            <button
              key={article.id}
              className="listItem"
              onClick={() => choose(article)}
            >
              <div>
                <strong>{article.title}</strong>
                <small>
                  {fmt(article.category)} · {article.language.toUpperCase()} · v
                  {article.revision}
                </small>
              </div>
              <Badge value={article.state} />
              <ChevronRight />
            </button>
          ))
        )}
        {admin && data?.length ? (
          <details className="padded">
            <summary>
              {t("Apri una revisione storica", "Open an earlier revision")}
            </summary>
            <form
              className="grid"
              onSubmit={(event) => {
                const d = fields(event);
                choose({ id: +d.id, revision: +d.revision });
              }}
            >
              <label>
                {t("Documento", "Document")}
                <select name="id" onChange={(e) => change(+e.target.value)}>
                  {data.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.title}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {t("Revisione", "Revision")}
                <input
                  name="revision"
                  required
                  type="number"
                  min={1}
                  max={
                    data.find((x) => x.id === previous)?.revision ??
                    data[0].revision
                  }
                />
              </label>
              <button>{t("Apri", "Open")}</button>
            </form>
          </details>
        ) : null}
      </section>
    </div>
  );
}
