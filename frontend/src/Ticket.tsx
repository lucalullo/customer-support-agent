import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Check,
  ChevronRight,
  Clock3,
  FileText,
  Mail,
  MessageSquare,
  NotebookPen,
  PenLine,
  RefreshCw,
  Send,
  ShieldCheck,
  X,
} from "lucide-react";
import {
  api,
  Badge,
  fields,
  useLang,
  useUser,
  useDate,
  useName,
  useRequest,
  useAction,
  Pick,
  Notice,
  priorities,
  categories,
  type FormEventData,
} from "./core";
import type { Ticket, Workflow, Labelled, Draft } from "./model";

type Props = { id: number; onOpen: (id: number) => void; back: () => void };
function Create({ onOpen, back }: Props) {
  const t = useLang(),
    user = useUser(),
    a = useAction();
  const [mail, email] = useState(false);
  function submit(event: FormEventData) {
    const form = event.currentTarget,
      data = fields(event);
    const file = new FormData(form).get("file");
    const route = mail
      ? "tickets/import/email?language=" +
        data.language +
        "&verified=" +
        (data.verified === "on")
      : "tickets";
    void a.act(async () => {
      if (mail && (!(file instanceof File) || !file.size || file.size > 65536))
        throw new Error("Unsupported file");
      const result = await api<{ id: number }>(route, mail ? file : data);
      onOpen(result.id);
    });
  }
  return (
    <>
      <div className="heading">
        <h1>{t("Nuovo ticket", "New ticket")}</h1>
        <button onClick={back}>
          <ArrowLeft />
          {t("Annulla", "Cancel")}
        </button>
      </div>
      <section className="panel padded formPage">
        {user.role === "supervisor" && (
          <div className="seg">
            <button aria-pressed={!mail} onClick={() => email(false)}>
              <PenLine />
              {t("Manuale", "Manual")}
            </button>
            <button aria-pressed={mail} onClick={() => email(true)}>
              <Mail />
              {t("Importa email", "Import email")}
            </button>
          </div>
        )}
        <form onSubmit={submit}>
          {mail ? (
            <>
              <label>
                {t(
                  "Email sintetica · file .eml fino a 64 KiB",
                  "Synthetic email · .eml file up to 64 KiB",
                )}
                <input type="file" name="file" accept=".eml" required />
              </label>
              <small>
                {t(
                  "Solo testo semplice indirizzato a help@demo.invalid.",
                  "Plain text only, addressed to help@demo.invalid.",
                )}
              </small>
              <label className="check">
                <input type="checkbox" name="verified" />
                {t(
                  "Identità verificata per collegare la risposta",
                  "Identity verified for thread matching",
                )}
              </label>
            </>
          ) : (
            <>
              <label>
                {t("Indirizzo sintetico", "Synthetic address")}
                <input
                  required
                  type="email"
                  name="customer"
                  placeholder="guest@demo.invalid"
                  pattern=".+[.]invalid"
                  maxLength={190}
                />
              </label>
              <label>
                {t("Oggetto", "Subject")}
                <input required name="subject" maxLength={200} />
              </label>
              <label>
                {t("Messaggio del cliente", "Customer message")}
                <textarea required name="body" maxLength={20000} rows={6} />
              </label>
              <div className="grid">
                <Pick
                  name="priority"
                  label={t("Priorità", "Priority")}
                  choices={priorities}
                  value="normal"
                />
                <Pick
                  name="category"
                  label={t("Categoria", "Category")}
                  choices={categories}
                  value="unknown"
                />
              </div>
            </>
          )}
          <Pick
            name="language"
            label={t("Lingua del messaggio", "Message language")}
            choices={["it", "en"]}
          />
          <button className="primary" disabled={a.busy}>
            {mail
              ? t("Importa email", "Import email")
              : t("Crea ticket", "Create ticket")}
            <ChevronRight />
          </button>
          {a.feedback}
        </form>
      </section>
    </>
  );
}

const next: Record<string, string[]> = {
  NEW: ["OPEN"],
  OPEN: ["WAITING_CUSTOMER", "WAITING_INTERNAL", "RESOLVED"],
  WAITING_CUSTOMER: ["OPEN", "RESOLVED"],
  WAITING_INTERNAL: ["OPEN", "RESOLVED"],
  RESOLVED: ["OPEN", "CLOSED"],
  CLOSED: [],
};
function Properties({
  ticket,
  refresh,
}: {
  ticket: Ticket;
  refresh: () => void;
}) {
  const t = useLang(),
    name = useName(),
    user = useUser(),
    a = useAction();
  const lead = user.role === "supervisor";

  const locked = ticket.status === "CLOSED";
  function save(e: FormEventData) {
    const data = fields(e);
    const changes: Record<string, string | number | null> = {
      version: ticket.version,
    };
    for (const key of ["priority", "category", "status", "assignee"] as const) {
      if (data[key] !== undefined && data[key] !== String(ticket[key] ?? ""))
        changes[key] =
          key === "assignee" ? Number(data[key]) || null : data[key];
    }
    void a.act(
      async () => {
        await api("tickets/" + ticket.id, changes, "PATCH");
        refresh();
      },
      t(
        "Salvare le modifiche? Le autorizzazioni precedenti scadranno.",
        "Save changes? Existing approvals will expire.",
      ),
    );
  }
  return (
    <section className="panel padded">
      <h2>{t("Dettagli", "Details")}</h2>
      <form onSubmit={save} key={ticket.version}>
        <fieldset disabled={locked}>
          <Pick
            name="status"
            label={t("Stato", "Status")}
            choices={[
              ticket.status,
              ...next[ticket.status].filter((x) => x !== "CLOSED" || lead),
            ]}
            value={ticket.status}
          />
          <Pick
            name="priority"
            label={t("Priorità", "Priority")}
            choices={priorities}
            value={ticket.priority}
          />
          <Pick
            name="category"
            label={t("Categoria", "Category")}
            choices={categories}
            value={ticket.category}
          />
          {lead ? (
            <Assignees item={ticket} />
          ) : (
            <small>
              {name(user.role)} · {user.username}
            </small>
          )}
          <button disabled={a.busy}>
            {t("Salva dettagli", "Save details")}
          </button>
        </fieldset>
        {locked && <small>{t("Ticket chiuso", "Ticket closed")}</small>}
        {a.feedback}
      </form>
    </section>
  );
}

function Conversation({
  item,
  refresh,
}: {
  item: Ticket;
  refresh: () => void;
}) {
  const t = useLang(),
    date = useDate(),
    fmt = useName(),
    action = useAction();
  return (
    <section className="panel padded">
      <h2>
        <MessageSquare />
        {t("Conversazione", "Conversation")}
      </h2>
      {item.conversation.map((m) => (
        <article key={m.id}>
          <div className="entryHead">
            <b>{item.customer}</b>
            <time>{date(m.received_at)}</time>
          </div>
          <p className="text">{m.body}</p>
        </article>
      ))}
      <details>
        <summary>
          <NotebookPen />
          {t("Note interne", "Internal notes")} ({item.notes.length})
        </summary>
        {item.notes.map((m) => (
          <article key={m.id} className="note">
            <small>
              #{m.author_id} · {date(m.received_at)}
            </small>
            <p className="text">{m.body}</p>
          </article>
        ))}
        {item.status !== "CLOSED" && (
          <form
            onSubmit={(event) => {
              const form = event.currentTarget;
              const data = fields(event);
              void action.act(async () => {
                await api("tickets/" + item.id + "/notes", {
                  ...data,
                  version: item.version,
                });
                form.reset();
                refresh();
              });
            }}
          >
            <label>
              {t(
                "Aggiungi una nota privata al team",
                "Add a private team note",
              )}
              <textarea required name="body" maxLength={20000} />
            </label>
            <button disabled={action.busy}>
              {t("Salva nota", "Save note")}
            </button>
            {action.feedback}
          </form>
        )}
      </details>
      <details>
        <summary>
          <Clock3 />
          {t("Cronologia", "History")} ({item.history.length})
        </summary>
        {item.history.map((h) => (
          <p key={h.version}>
            v{h.version} · {fmt(h.status)} · {date(h.occurred_at)} ·{" "}
            {h.assignee ? "#" + h.assignee : t("Da assegnare", "Unassigned")}
          </p>
        ))}
      </details>
    </section>
  );
}

type Update = { item: Ticket; flow: Workflow; refresh: () => void };
function Compose({ item, flow, refresh }: Update) {
  const t = useLang(),
    fmt = useName(),
    a = useAction();
  const run = flow.run,
    info = run?.result,
    source = info?.evidence;
  const [value, edit] = useState(info?.draft ?? "");
  if (!run || !info || run.ticket_version !== item.version) return null;
  const last = flow.versions[0];
  const variations = [info.draft, source?.body, ...flow.alternatives].filter(
    (v): v is string => !!v,
  );
  function save(e: FormEventData) {
    e.preventDefault();
    void a.act(async () => {
      await api("tickets/" + item.id + "/drafts", {
        version: item.version,
        run_id: run!.id,
        previous: last?.revision ?? 0,
        body: value,
      });
      refresh();
    });
  }
  return (
    <>
      <div className="analysis">
        <div className="row">
          <Badge value={info.outcome} />
          <small>{fmt(info.reason)}</small>
        </div>
        {run.provider === "adk" && (
          <small>
            {run.model} · {run.elapsed_ms} ms · {info.usage?.total ?? "—"} token
            {info.provider_stage_attempts &&
              " · " +
                info.provider_stage_attempts.length +
                " " +
                t("fasi tentate", "attempted stages")}
            · {t("Stima USD", "USD estimate")}{" "}
            {info.usage?.estimated_usd?.toLocaleString(undefined, {
              maximumFractionDigits: 8,
            }) ?? "—"}
          </small>
        )}
        {info.triage && (
          <>
            <p>{info.triage.summary}</p>
            <small>
              {fmt(info.triage.category)} · {t("Rischio", "Risk")}{" "}
              {fmt(info.triage.risk)} · {fmt(info.triage.priority)}
            </small>
            {info.triage.missing.length > 0 && (
              <p>
                {t("Da verificare", "To verify")} ·{" "}
                {info.triage.missing.map(fmt).join(", ")}
              </p>
            )}
          </>
        )}
        {source && (
          <details open>
            <summary>
              <FileText />
              {source.title} · v{source.revision} §{source.position}
            </summary>
            <blockquote>{source.body}</blockquote>
          </details>
        )}
        {info.draft && (
          <details>
            <summary>{t("Proposta originale", "Original suggestion")}</summary>
            <p className="text">{info.draft}</p>
          </details>
        )}
      </div>
      <form onSubmit={save}>
        <label>
          {t("Componi risposta", "Compose reply")}
          <select
            value={variations.indexOf(value)}
            onChange={(e) => edit(variations[Number(e.target.value)] ?? "")}
          >
            <option value="-1">
              {t("Testo personalizzato", "Custom text")}
            </option>
            {variations.map((v, i) => (
              <option key={i} value={i}>
                {v === info.draft
                  ? t("Bozza assistita", "Assisted draft")
                  : v === source?.body
                    ? t("Solo estratto", "Excerpt only")
                    : flow.alternatives[0] === v
                      ? t("Chiedi chiarimenti", "Ask for clarification")
                      : t("Conferma ricezione", "Acknowledge receipt")}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t("Testo per il cliente", "Customer-facing text")}
          <textarea
            name="body"
            rows={6}
            value={value}
            required
            maxLength={4000}
            onChange={(e) => edit(e.target.value)}
          />
        </label>
        <small>
          {t(
            "Le modifiche libere senza prova restano bloccate. Per chiarimenti o conferme serve il supervisore.",
            "Unsupported edits remain blocked. Clarifications and acknowledgments require a supervisor.",
          )}
        </small>
        <button disabled={a.busy || !value.trim()} className="primary">
          {t("Salva revisione", "Save revision")}
        </button>
        {a.feedback}
      </form>
    </>
  );
}

function Decision({ draft, flow, item, refresh }: Update & { draft: Draft }) {
  const t = useLang(),
    fmt = useName(),
    user = useUser(),
    a = useAction();
  const url = "tickets/" + item.id + "/drafts/" + draft.id;
  const supervisor = user.role === "supervisor";
  const stale =
    draft.ticket_version !== item.version ||
    draft.run_id !== flow.run?.id ||
    item.status === "CLOSED" ||
    item.status === "RESOLVED";
  const forbidden = draft.disposition !== "ordinary" && !supervisor;
  const blocked = draft.disposition === "blocked";
  function cancelDelivery(entry: Draft) {
    return a.act(
      async () => {
        await api(
          "tickets/" + item.id + "/deliveries/" + entry.delivery_id + "/cancel",
          {},
        );
        refresh();
      },
      t(
        "Annullare l’invio Gmail non ancora avviato? Servirà una nuova revisione approvata.",
        "Cancel the unclaimed Gmail delivery? A newly approved revision will be required.",
      ),
    );
  }
  function canCancel(entry: Draft) {
    return (
      supervisor &&
      entry.channel === "gmail_test" &&
      entry.state === "PENDING" &&
      !!entry.delivery_id
    );
  }
  function decide(e: FormEventData) {
    const which = (e.nativeEvent as SubmitEvent)
      .submitter as HTMLButtonElement | null;
    const decision = which?.value;
    const { reason } = fields(e);
    if (!decision) return;
    void a.act(
      async () => {
        await api(url + "/review", { decision, reason });
        refresh();
      },
      decision === "approve"
        ? t(
            "Approvare esattamente questo testo e destinatario?",
            "Approve this exact text and recipient?",
          )
        : t("Rifiutare questa revisione?", "Reject this revision?"),
    );
  }
  return (
    <section className="panel padded">
      <div className="sectionHead">
        <h2>
          <ShieldCheck />
          {t("Revisione", "Review")} {draft.revision}
        </h2>
        <Badge
          value={
            draft.channel === "gmail_test" && draft.state === "SENT"
              ? "GMAIL_SENT"
              : draft.state || draft.decision || draft.disposition
          }
        />
      </div>
      <p className="sub">
        {fmt(draft.reason)} · {draft.recipient} · {t("Autore", "Author")} #
        {draft.author}
      </p>
      <p className="text approved">{draft.content}</p>
      {draft.channel === "gmail_test" && (
        <p role="status">
          {t(
            "Casella Gmail di prova. Invio solo dalla console autorizzata.",
            "Test Gmail mailbox. Dispatch from the authorized console only.",
          )}{" "}
          {draft.delivery_id && "#" + draft.delivery_id}
        </p>
      )}
      {draft.review_reason && (
        <p>
          {t("Decisione", "Decision")} · #{draft.reviewer} ·{" "}
          {draft.review_reason}
        </p>
      )}
      {draft.channel === "demo" && draft.state === "UNKNOWN" && supervisor && (
        <button
          onClick={() =>
            a.act(
              async () => {
                await api(
                  "tickets/" +
                    item.id +
                    "/deliveries/" +
                    draft.delivery_id +
                    "/reconcile",
                  {},
                );
                refresh();
              },
              t("Verificare la ricevuta locale?", "Check local receipt?"),
            )
          }
        >
          {t("Riconcilia", "Reconcile")}
        </button>
      )}
      {canCancel(draft) && (
        <button disabled={a.busy} onClick={() => cancelDelivery(draft)}>
          {t("Annulla invio in coda", "Cancel queued delivery")}
        </button>
      )}
      {stale ? (
        <p className="hint">
          {t(
            "Ticket cambiato. Avvia una nuova analisi.",
            "Ticket changed. Request a new analysis.",
          )}
        </p>
      ) : forbidden ? (
        <p className="hint">
          {t(
            "Serve una revisione del supervisore.",
            "This requires supervisor review.",
          )}
        </p>
      ) : !draft.decision ? (
        <form onSubmit={decide}>
          <label>
            {t("Motivo della decisione", "Decision reason")}
            <textarea name="reason" minLength={2} maxLength={400} required />
          </label>
          {blocked && (
            <small>
              {t(
                "Correggi il testo e salva una nuova versione prima di approvarla.",
                "Correct the content and submit a new version before approval.",
              )}
            </small>
          )}
          <div className="row">
            <button name="decision" value="reject" disabled={a.busy}>
              <X />
              {t("Rifiuta", "Reject")}
            </button>
            <button
              className="primary"
              name="decision"
              value="approve"
              disabled={blocked || a.busy}
            >
              <Check />
              {t("Approva", "Approve")}
            </button>
          </div>
        </form>
      ) : draft.decision === "approve" &&
        !draft.state &&
        (draft.channel === "demo" || supervisor) ? (
        <button
          className="primary"
          disabled={a.busy}
          onClick={() =>
            a.act(
              async () => {
                await api(url + "/send", {});
                refresh();
              },
              t(
                draft.channel === "demo"
                  ? "Registrare solo nell’outbox locale per "
                  : "Autorizzare la coda Gmail di prova per ",
                draft.channel === "demo"
                  ? "Record only in the local outbox for "
                  : "Authorize the Gmail trial queue for ",
              ) +
                draft.recipient +
                "?",
            )
          }
        >
          <Send />
          {draft.channel === "demo"
            ? t("Simula invio", "Simulate send")
            : t("Accoda per Gmail di prova", "Queue for Gmail trial")}
        </button>
      ) : null}
      {a.feedback}
      {flow.versions.slice(1).map((old, i) => (
        <details key={old.id}>
          <summary>
            v{old.revision} · {fmt(old.decision ?? old.disposition)}
          </summary>
          <p>{t("Prima", "Before")}</p>
          <del className="text">{old.content}</del>
          <p>{t("Dopo", "After")}</p>
          <ins className="text">{flow.versions[i].content}</ins>
          <p>{old.review_reason}</p>
          {old.state && <Badge value={old.state} />}
          {canCancel(old) && (
            <button disabled={a.busy} onClick={() => cancelDelivery(old)}>
              {t("Annulla invio in coda", "Cancel queued delivery")}
            </button>
          )}
        </details>
      ))}
    </section>
  );
}

function Assistance({ item, flow, refresh }: Update) {
  const t = useLang(),
    a = useAction();
  const url = "tickets/" + item.id;
  const job = useRequest<{ state: string; ticket_version: number }[]>(
    url + "/analysis-jobs",
  );
  const current = job.data?.find((j) => j.ticket_version === item.version);
  const pending =
    current && ["PENDING", "QUEUED", "RUNNING"].includes(current.state);
  const draft = flow.versions[0];
  const waiting = draft && ["PENDING", "SENDING"].includes(draft.state ?? "");
  useEffect(() => {
    if (!pending && !waiting) return;
    const timer = window.setTimeout(refresh, 1600);
    return () => clearTimeout(timer);
  }, [pending, waiting, refresh]);
  const inactive = ["CLOSED", "RESOLVED"].includes(item.status);
  return (
    <>
      <section className="panel padded">
        <div className="sectionHead">
          <h2>
            <FileText />
            {t("Risposta assistita", "Assisted reply")}
          </h2>
          <button
            className="icon"
            aria-label={t("Aggiorna", "Refresh")}
            onClick={refresh}
          >
            <RefreshCw />
          </button>
        </div>
        <div className="row">
          {!inactive && (
            <button
              disabled={a.busy || pending}
              onClick={() =>
                a.act(
                  async () => {
                    await api(
                      url + (current ? "/analysis" : "/analysis-jobs"),
                      { version: item.version },
                    );
                    refresh();
                  },
                  flow.run
                    ? t(
                        "Ripetere l’analisi? La bozza precedente perde validità.",
                        "Run again? The previous draft becomes stale.",
                      )
                    : undefined,
                )
              }
            >
              {pending
                ? t("Analisi in corso…", "Analyzing…")
                : current
                  ? t("Ripeti analisi", "Run again")
                  : t("Analizza ticket", "Analyze ticket")}
            </button>
          )}
          {current && <Badge value={current.state} />}
        </div>
        {job.error ? <Notice error={job.error} retry={job.retry} /> : null}
        {a.feedback}
        {inactive ? (
          <p>
            {t(
              "Per rispondere occorre un ticket attivo.",
              "An active ticket is required to reply.",
            )}
          </p>
        ) : (
          <Compose
            key={
              String(flow.run?.id) + "-" + item.version + "-" + (draft?.id ?? 0)
            }
            item={item}
            flow={flow}
            refresh={refresh}
          />
        )}
      </section>
      {draft && (
        <Decision
          key={draft.id}
          item={item}
          flow={flow}
          draft={draft}
          refresh={refresh}
        />
      )}
    </>
  );
}

function Assignees({ item }: { item: Ticket }) {
  const t = useLang(),
    team = useRequest<Labelled[]>("operators");
  if (!team.data) return <Notice error={team.error} retry={team.retry} />;
  return (
    <label>
      {t("Assegnazione", "Assignment")}
      <select name="assignee" defaultValue={item.assignee ?? ""}>
        <option value="">{t("Non assegnato", "Unassigned")}</option>
        {team.data.map((person) => (
          <option key={person.id} value={person.id}>
            {person.username}
          </option>
        ))}
      </select>
    </label>
  );
}

export function TicketPage({ id, onOpen, back }: Props) {
  const [serial, set] = useState(0);
  const url = "tickets/" + id;
  if (id === 0) return <Create id={0} back={back} onOpen={onOpen} />;
  return (
    <Active
      url={url}
      serial={serial}
      refresh={() => set((x) => x + 1)}
      back={back}
    />
  );
}

function Active({
  url,
  serial,
  refresh,
  back,
}: {
  url: string;
  serial: number;
  refresh: () => void;
  back: () => void;
}) {
  const t = useLang();
  const ticket = useRequest<Ticket>(url, serial);
  const workflow = useRequest<Workflow>(url + "/drafts", serial);
  if (!ticket.data || !workflow.data)
    return (
      <>
        <button onClick={back}>
          <ArrowLeft />
          {t("Torna alla lista", "Return to list")}
        </button>
        <Notice error={ticket.error ?? workflow.error} retry={refresh} />
      </>
    );
  const item = ticket.data;
  return (
    <>
      <div className="heading">
        <div>
          <p className="overline">
            #{item.id} · {item.language.toUpperCase()} ·{" "}
            <Badge value={item.priority} />
          </p>
          <h1>{item.subject}</h1>
        </div>
        <Badge value={item.status} />
      </div>
      <div className="caseGrid">
        <div className="stack">
          <Conversation item={item} refresh={refresh} />
          <Properties ticket={item} refresh={refresh} />
        </div>
        <div className="stack">
          <Assistance
            item={item}
            flow={workflow.data}
            refresh={refresh}
            key={serial}
          />
        </div>
      </div>
    </>
  );
}
