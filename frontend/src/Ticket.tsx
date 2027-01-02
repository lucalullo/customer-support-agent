import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  PanelLeftOpen,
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
import type { Page, Ticket, Workflow, Labelled, Draft } from "./model";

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
  const canProgress =
    ticket.triage_state === "checked" ||
    (lead && ticket.triage_state === "supervised");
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
              ...next[ticket.status].filter(
                (x) => x === "OPEN" || (canProgress && (x !== "CLOSED" || lead)),
              ),
            ]}
            value={ticket.status}
          />
          {!locked && !canProgress && (
            <small>
              {ticket.triage_state === "pending"
                ? t(
                    "Completa il triage prima di mettere in attesa o risolvere il ticket.",
                    "Complete human triage before putting the ticket on hold or resolving it.",
                  )
                : t(
                    "La gestione del caso richiede il supervisore.",
                    "A supervisor must handle this case.",
                  )}
            </small>
          )}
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

function Conversation({ item }: { item: Ticket }) {
  const t = useLang(),
    date = useDate();
  return (
    <section className="customerPart">
      <h2>
        <MessageSquare />
        {t("Richiesta del cliente", "Customer request")}
      </h2>
      {item.conversation.map((message) => (
        <article key={message.id}>
          <div className="entryHead">
            <b>{item.customer}</b>
            <time dateTime={message.received_at}>
              {date(message.received_at)}
            </time>
          </div>
          <p className="text" lang={item.language}>
            {message.body}
          </p>
        </article>
      ))}
    </section>
  );
}

function Extras({ item, refresh }: { item: Ticket; refresh: () => void }) {
  const t = useLang(),
    date = useDate(),
    fmt = useName(),
    action = useAction();
  return (
    <div className="supplements">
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
            {h.action.startsWith("triage.") && (
              <strong>{fmt(h.action)} · #{h.actor_id} · </strong>
            )}
            v{h.version} · {fmt(h.status)} · {date(h.occurred_at)} ·{" "}
            {h.assignee ? "#" + h.assignee : t("Da assegnare", "Unassigned")}
          </p>
        ))}
      </details>
      <details>
        <summary>{t("Dettagli ticket", "Ticket details")}</summary>
        <Properties ticket={item} refresh={refresh} />
      </details>
    </div>
  );
}

function RecoveryHint({ step }: { step: string }) {
  const t = useLang();
  const hints: Record<string, [string, string]> = {
    publish_then_retry: [
      "Pubblica una fonte pertinente e ripeti l’analisi.",
      "Publish a relevant source and run the analysis again.",
    ],
    resolve_conflict_then_retry: [
      "Chiarisci quale fonte è valida e ripeti l’analisi.",
      "Resolve the competing sources and run the analysis again.",
    ],
    check_scope: [
      "Verifica se la fonte copre tutti i dettagli della richiesta.",
      "Check whether the source covers every part of the request.",
    ],
    quarantine_source: [
      "Chiedi al supervisore di verificare la fonte prima di riutilizzarla.",
      "Ask the supervisor to check this source before reusing it.",
    ],
    reconcile_history: [
      "Rileggi i messaggi precedenti prima di preparare la risposta.",
      "Read the earlier messages before drafting a reply.",
    ],
    manual_only: [
      "Procedi manualmente con il supervisore.",
      "Continue manually with a supervisor.",
    ],
    refresh_analysis: [
      "Ripeti l’analisi con la fonte aggiornata.",
      "Run the analysis again with the current source.",
    ],
  };
  const hint = hints[step];
  return hint ? <p className="hint">{t(...hint)}</p> : null;
}

function riskLabel(risk: string | undefined, t: ReturnType<typeof useLang>) {
  switch (risk) {
    case "low":
      return t("Basso", "Low");
    case "medium":
      return t("Medio", "Medium");
    case "high":
      return t("Alto", "High");
    case "unknown":
      return t("Non determinabile", "Undetermined");
    default:
      return t("Da valutare", "Not assessed");
  }
}

function NextStep({ outcome }: { outcome: string }) {
  const user = useUser();
  const t = useLang();
  const advice: Record<string, string> = {
    proposed: t(
      "Confronta il testo con la fonte e salva la revisione per l’approvazione.",
      "Check the text against the source and save the revision for approval.",
    ),
    escalate:
      user.role === "supervisor"
        ? t(
            "Valuta il rischio e registra la decisione. Approva solo la versione verificata.",
            "Assess the risk and record your decision. Approve only the verified revision.",
          )
        : t(
            "Coinvolgi il supervisore. Qualsiasi risposta richiede la sua approvazione.",
            "Involve the supervisor. Any reply requires their approval.",
          ),
    uncertain: t(
      "Verifica le informazioni disponibili. Se necessario, prepara una domanda da sottoporre al supervisore.",
      "Check the available information. If needed, draft a question for supervisor review.",
    ),
    blocked: t(
      "Segnala la fonte al supervisore prima di usarla.",
      "Flag the source for supervisor review before using it.",
    ),
    manual: t(
      "Esamina la richiesta e verifica i dati prima di preparare una risposta.",
      "Review the request and verify the details before preparing a reply.",
    ),
  };
  if (!Object.hasOwn(advice, outcome)) return null;
  return (
    <p className="nextStep">
      <strong>{t("Prossimo passo", "Next step")}</strong> {advice[outcome]}
    </p>
  );
}

type Update = { item: Ticket; flow: Workflow; refresh: () => void };
function Guidance({ item, flow }: { item: Ticket; flow: Workflow }) {
  const t = useLang(),
    fmt = useName();
  const run = flow.run,
    info = run?.result,
    source = info?.evidence;
  const draft = flow.versions[0];
  const saved =
    draft && draft.ticket_version === item.version && draft.run_id === run?.id;
  const signals =
    run?.provider === "demo" ? (info?.triage?.reason?.split("|") ?? []) : [];
  const riskSignal = signals.find(
    (s) => s.startsWith("risk:") && s !== "risk:none",
  );
  const route = signals.find((s) => s.startsWith("route:"));
  // A later safety or retrieval gate can override the initial routing advice.
  const reason =
    info?.outcome === "escalate" && info.reason === "sensitive_request"
      ? riskSignal
      : info?.outcome === "uncertain" && info.reason === "missing_facts"
        ? route
        : undefined;
  const explanation =
    info?.reason === "encoder_unavailable"
      ? t("Modello locale indisponibile", "Local model unavailable")
      : info?.reason === "evidence_changed"
        ? t(
            "Fonte cambiata, ripeti l’analisi",
            "Source changed, refresh analysis",
          )
        : reason && fmt(reason) !== reason
          ? fmt(reason)
          : info?.reason;
  return (
    <section className="sourcePart">
      <h2>{t("Fonte e analisi", "Source and analysis")}</h2>
      {!info || !run || run.ticket_version !== item.version || run.policy_version !== flow.policy ? (
        <p className="hint">
          {t(
            "Analizza il ticket aggiornato per verificare le fonti.",
            "Analyze the current ticket to check sources.",
          )}
        </p>
      ) : (
        <>
          <div className="analysis">
            <p className="focusStep">
              {info.control?.next === "supervisor"
                ? t(
                    "Richiesta riservata al supervisore",
                    "Supervisor review required",
                  )
                : info.control?.next === "review_evidence"
                  ? t(
                      "Verifica la fonte prima di approvare",
                      "Check the source before approval",
                    )
                  : t(
                      "Risposta in attesa di verifica",
                      "Reply on hold for review",
                    )}
            </p>
            {info.control?.recovery && (
              <RecoveryHint step={info.control.recovery} />
            )}
            {info.semantic && (
              <small>
                {t("Analisi locale E5", "Local E5 analysis")} ·{" "}
                {t("Argomento suggerito", "Suggested topic")}:{" "}
                {fmt(info.semantic.topic)}
              </small>
            )}

            <div className="row">
              <Badge value={info.outcome} />
              {explanation && <span>{fmt(explanation)}</span>}
            </div>
            {run.provider === "adk" && (
              <small>
                {run.model} · {run.elapsed_ms} ms · {info.usage?.total ?? "—"}{" "}
                token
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
                <div className="estimate">
                  <strong>{t("Stima", "Estimate")}</strong>
                  <span>{fmt(info.triage.category)}</span>
                  <span>
                    {t("Priorità", "Priority")} · {fmt(info.triage.priority)}
                  </span>
                  <span>
                    {t("Rischio", "Risk")} · {riskLabel(info.triage.risk, t)}
                  </span>
                </div>
                {info.triage.missing.length > 0 &&
                  info.outcome !== "escalate" &&
                  !reason && (
                    <p>
                      {t("Da verificare", "To verify")} ·{" "}
                      {info.triage.missing.map(fmt).join(", ")}
                    </p>
                  )}
              </>
            )}
            {!source &&
              !["no_source", "missing_evidence"].includes(info.reason) && (
                <small className="sourceState">
                  {t("Nessuna fonte associata", "No source linked")}
                </small>
              )}
            {!saved && <NextStep outcome={info.outcome} />}
            {source && (
              <details className="focusSource" open>
                <summary>
                  <FileText />
                  {source.title} · v{source.revision} §{source.position}
                </summary>
                <blockquote lang={item.language}>{source.body}</blockquote>
                <p className="hint">
                  {t(
                    "Verifica che questa fonte si applichi alla richiesta. Il riferimento da solo non garantisce la correttezza della risposta.",
                    "Check that this source applies to the request. A citation alone does not guarantee a correct reply.",
                  )}
                </p>
              </details>
            )}
            {info.draft && (
              <details>
                <summary>
                  {t("Proposta originale", "Original suggestion")}
                </summary>
                <p className="text">{info.draft}</p>
              </details>
            )}
          </div>
        </>
      )}
    </section>
  );
}

function Compose({
  item,
  flow,
  refresh,
  setUnsaved,
}: Update & { setUnsaved: (dirty: boolean) => void }) {
  const t = useLang(),
    a = useAction();
  const run = flow.run,
    info = run?.result,
    source = info?.evidence;
  const lead = useUser().role === "supervisor";
  const [screening, screen] = useState("");
  const recent = flow.versions[0];
  const [value, setValue] = useState(
    recent &&
      recent.ticket_version === item.version &&
      recent.run_id === run?.id
      ? recent.content
      : (info?.draft ?? ""),
  );
  const canDraft =
    !!run &&
    !!info &&
    run.ticket_version === item.version &&
    run.policy_version === flow.policy &&
    item.status !== "RESOLVED";
  const state = item.triage_state;
  const manualCheck = state === "pending" || (lead && state === "referred");
  const canRefer = state !== "referred" && item.status !== "RESOLVED";
  const manual =
    screening === "checked" ? manualCheck : screening === "refer" && canRefer;
  const context = {
    version: item.version,
    run_id: run?.id ?? 0,
    screening,
    previous: recent?.revision ?? 0,
  };
  function recordTriage() {
    if (!manual) return;
    void a.act(
      async () => {
        await api("tickets/" + item.id + "/triage", context);
        refresh();
      },
      run || recent
        ? t(
            "Registrare il triage senza risposta? Le modifiche locali andranno perse e le autorizzazioni precedenti scadranno.",
            "Record triage without a reply? Local edits will be discarded and previous approvals will expire.",
          )
        : undefined,
    );
  }
  if (!canDraft && !manualCheck && !canRefer) return null;
  const variations = [info?.draft, source?.body, ...flow.alternatives].filter(
    (v): v is string => !!v,
  );
  function edit(next: string) {
    setValue(next);
    setUnsaved(!!recent && next !== recent.content);
  }
  function save(e: FormEventData) {
    e.preventDefault();
    if (!canDraft) return recordTriage();
    if (!screening || !value.trim()) return;
    void a.act(async () => {
      await api("tickets/" + item.id + "/drafts", { ...context, body: value });
      refresh();
    });
  }
  return (
    <>
      <form onSubmit={save}>
        <label>
          {t("Triage umano", "Human triage")}
          <select
            name="screening"
            required
            value={screening}
            onChange={(e) => screen(e.target.value)}
          >
            <option value="" disabled>
              {t(
                "Verifica la richiesta prima di procedere",
                "Check the request before continuing",
              )}
            </option>
            {(manualCheck || canDraft) && (
              <option value="checked">
                {state === "referred" && lead
                  ? t("Ho verificato il caso come supervisore", "I checked the case as supervisor")
                  : t(
                      "Ho verificato il caso e il percorso previsto",
                      "I checked the case and required route",
                    )}
              </option>
            )}
            {canRefer && (
              <option value="refer">
                {t("Richiedo il supervisore", "I request a supervisor")}
              </option>
            )}
          </select>
        </label>
        {manual && (
          <button type="button" disabled={a.busy} onClick={recordTriage}>
            {screening === "refer"
              ? t("Inoltra senza bozza", "Refer without a draft")
              : t("Registra senza risposta", "Record without a reply")}
          </button>
        )}
        {canDraft && (
          <>
            {recent &&
              (recent.run_id !== run?.id || recent.ticket_version !== item.version) && (
                <p className="hint" role="status">
                  {t(
                    "La revisione precedente è scaduta. Salva una nuova versione.",
                    "The previous revision is stale. Save a new version.",
                  )}
                </p>
              )}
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
                    {v === info?.draft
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
                lang={item.language}
                rows={9}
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
          </>
        )}
        {a.feedback}
      </form>
    </>
  );
}

function Decision({
  draft,
  flow,
  item,
  refresh,
  unsaved,
}: Update & { draft: Draft; unsaved: boolean }) {
  const t = useLang(),
    fmt = useName(),
    user = useUser(),
    a = useAction();
  const url = "tickets/" + item.id + "/drafts/" + draft.id;
  const [verified, confirmReview] = useState(false);
  const supervisor = user.role === "supervisor";
  const stale =
    draft.ticket_version !== item.version ||
    draft.run_id !== flow.run?.id ||
    flow.run?.policy_version !== flow.policy ||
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
    if (
      unsaved ||
      !decision ||
      (decision === "approve" && (!verified || blocked))
    )
      return;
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
    <section className="panel padded reviewControls">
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
      <p className="reviewStatus" role="status">
        {draft.state
          ? draft.channel === "demo" && draft.state === "SENT"
            ? t("Invio simulato completato", "Simulated delivery complete")
            : draft.channel === "gmail_test" && draft.state === "SENT"
              ? fmt("GMAIL_SENT")
              : fmt(draft.state)
          : stale
            ? draft.decision === "approve"
              ? t("Approvazione invalidata", "Approval invalidated")
              : t("Revisione non più attuale", "Outdated revision")
            : draft.decision === "approve"
              ? t("Approvata da una persona", "Human approval recorded")
              : draft.decision === "reject"
                ? t("Risposta da correggere", "Reply needs changes")
                : blocked
                  ? t("Bozza bloccata", "Draft blocked")
                  : forbidden || draft.disposition !== "ordinary"
                    ? t("Serve il supervisore", "Supervisor review required")
                    : t("In attesa di decisione", "Awaiting decision")}
      </p>
      <p className="sub">
        {!stale && flow.run?.result.reason === draft.reason ? null : (
          <>{fmt(draft.reason)} · </>
        )}
        {draft.recipient} · {t("Autore", "Author")} #{draft.author}
      </p>
      <p className="text approved" lang={item.language}>
        {draft.content}
      </p>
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
      {unsaved && !draft.state ? (
        <p role="status" className="hint">
          {t(
            "Il testo modificato è ancora locale. Salvane una nuova versione per richiedere un’altra decisione o ripristina il testo registrato.",
            "There are local edits. Save a new version for review or restore the recorded text.",
          )}
        </p>
      ) : stale ? (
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
          {!blocked && (
            <p className="hint">
              {t(
                "Per approvare, conferma i controlli e inserisci una motivazione di almeno due caratteri. Per rifiutare basta la motivazione.",
                "To approve, confirm the checks and enter a reason of at least two characters. Rejecting requires just the reason.",
              )}
            </p>
          )}
          {!blocked && (
            <label className="check readCheck">
              <input
                type="checkbox"
                checked={verified}
                onChange={(event) => confirmReview(event.target.checked)}
              />
              {t(
                "Ho controllato destinatario, testo e riferimenti.",
                "I checked the recipient, text and references.",
              )}
            </label>
          )}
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
              hidden={blocked}
              disabled={blocked || a.busy || !verified}
            >
              <Check />
              {t("Approva", "Approve")}
            </button>
          </div>
        </form>
      ) : draft.decision === "approve" &&
        !draft.state &&
        !blocked &&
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
    fmt = useName(),
    a = useAction();
  const url = "tickets/" + item.id;
  const [unsaved, setUnsaved] = useState(false);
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
      <section className="panel padded assistedPanel">
        {pending && <p role="status">{t("Analisi in corso…", "Analyzing…")}</p>}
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
        {item.triage_state !== "pending" && (
          <p role="status" className="reviewStatus">
            {fmt("triage." + item.triage_state)}
          </p>
        )}
        {inactive && (
          <p>
            {t(
              "Per rispondere occorre un ticket attivo.",
              "An active ticket is required to reply.",
            )}
          </p>
        )}
        {item.status !== "CLOSED" && !pending && (
          <Compose
            setUnsaved={setUnsaved}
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
          unsaved={unsaved}
          key={[draft.id, item.version, flow.run?.id, unsaved].join("-")}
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
      onOpen={onOpen}
      url={url}
      serial={serial}
      refresh={() => set((x) => x + 1)}
      back={back}
    />
  );
}

function Active({
  onOpen,
  url,
  serial,
  refresh,
  back,
}: {
  onOpen: (id: number) => void;
  url: string;
  serial: number;
  refresh: () => void;
  back: () => void;
}) {
  const t = useLang(),
    fmt = useName();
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
  const flow = workflow.data;
  const latest = flow.versions[0];
  const fresh =
    flow.run?.ticket_version === item.version &&
    flow.run?.policy_version === flow.policy &&
    !["CLOSED", "RESOLVED"].includes(item.status);
  const analysis = fresh ? flow.run?.result : undefined;
  const stale =
    latest &&
    (!fresh ||
      latest.ticket_version !== item.version ||
      latest.run_id !== flow.run?.id);
  function currentStatus() {
    if (item.status === "CLOSED" || item.status === "RESOLVED")
      return fmt(item.status);
    if (!stale && latest?.channel === "demo" && latest.state === "SENT")
      return t("Invio simulato completato", "Simulated delivery complete");
    if (!stale && latest?.state) return fmt(latest.state);
    if (item.triage_state === "referred")
      return t("Al supervisore", "Supervisor review");
    if (stale && latest?.decision === "approve")
      return t("Approvazione invalidata", "Approval invalidated");
    if (stale || (!fresh && flow.run))
      return t("Da rianalizzare", "Requires fresh analysis");
    if (latest?.decision === "approve") return t("Approvata", "Approved");
    if (latest?.decision === "reject" || latest?.disposition === "blocked")
      return t("Da correggere", "Needs changes");
    if (latest?.disposition === "escalated" || analysis?.outcome === "escalate")
      return t("Al supervisore", "Supervisor review");
    if (latest) return t("Da approvare", "Awaiting review");
    if (analysis?.draft) return t("Bozza disponibile", "Draft available");
    if (analysis) return fmt(analysis.outcome);
    return item.triage_state === "pending"
      ? t("Da analizzare", "Needs analysis")
      : fmt(item.status);
  }
  const status = currentStatus();
  const risk = analysis?.triage?.risk ?? (flow.run ? undefined : item.risk);
  return (
    <article className="focusCase">
      <div className="focusPath">
        <button className="link" onClick={back}>
          <ArrowLeft />
          {t("Elenco ticket", "Ticket list")}
        </button>
        <Queue id={item.id} pick={onOpen} back={back} />
      </div>
      <div className="ticket-title">
        <div className="title-row">
          <h1 lang={item.language}>{item.subject}</h1>
          <span className="status" role="status">
            {status}
          </span>
        </div>
        <div className="meta">
          <span>#{item.id}</span>
          <span>{fmt(item.category)}</span>
          <span className={"priority-" + item.priority}>
            {t("Priorità", "Priority")} · {fmt(item.priority)}
          </span>
          <span className={"risk-" + risk}>
            {t("Rischio", "Risk")} · {riskLabel(risk, t)}
          </span>
          <span>{item.language.toUpperCase()}</span>
          <Badge value={item.status} />
        </div>
      </div>
      <div className="ticket-grid">
        <Conversation item={item} />
        <Guidance item={item} flow={flow} />
        <div className="reply-column">
          <Assistance
            item={item}
            flow={workflow.data}
            refresh={refresh}
            key={[
              serial,
              item.version,
              flow.run?.id,
              flow.versions[0]?.id,
            ].join("-")}
          />
        </div>
        <Extras item={item} refresh={refresh} />
      </div>
    </article>
  );
}

function Queue({
  id,
  pick,
  back,
}: {
  id: number;
  pick: (id: number) => void;
  back: () => void;
}) {
  const t = useLang();
  const [shown, show] = useState(false);
  const drawer = useRef<HTMLDialogElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  return (
    <>
      <button
        ref={trigger}
        className="secondary queueBtn"
        type="button"
        aria-haspopup="dialog"
        aria-expanded={shown}
        aria-controls="ticket-queue"
        onClick={() => {
          drawer.current?.showModal();
          show(true);
        }}
      >
        <PanelLeftOpen />
        {t("Coda ticket", "Ticket queue")}
      </button>
      <dialog
        id="ticket-queue"
        ref={drawer}
        className="focusDrawer"
        aria-labelledby="queue-title"
        onClose={() => {
          show(false);
          trigger.current?.focus();
        }}
        onClick={(event) => {
          if (event.target === event.currentTarget) drawer.current?.close();
        }}
      >
        <div>
          <div className="drawer-heading">
            <h2 id="queue-title">{t("Coda ticket", "Ticket queue")}</h2>
            <button
              type="button"
              className="icon"
              aria-label={t("Chiudi coda", "Close queue")}
              onClick={() => drawer.current?.close()}
            >
              <X />
            </button>
          </div>
          {shown && (
            <QueueRows
              current={id}
              choose={(next) => {
                drawer.current?.close();
                if (next !== id) pick(next);
              }}
            />
          )}
          <button
            type="button"
            className="link bottom-link"
            onClick={() => {
              drawer.current?.close();
              back();
            }}
          >
            {t("Torna all’elenco", "Return to list")} <ChevronRight />
          </button>
        </div>
      </dialog>
    </>
  );
}

function QueueRows({
  current,
  choose,
}: {
  current: number;
  choose: (id: number) => void;
}) {
  const [filter, setFilter] = useState("");
  const [number, select] = useState(1);
  const t = useLang(),
    fmt = useName();
  const { data, error, retry } = useRequest<Page>(
    "tickets?sort=action&page=" + number + "&size=20",
  );
  if (!data) return <Notice error={error} retry={retry} />;
  const visible = data.items.filter((row) =>
    [String(row.id), row.subject, row.customer]
      .join(" ")
      .toLowerCase()
      .includes(filter.trim().toLowerCase()),
  );
  return (
    <>
      <label>
        {t("Cerca in questa pagina", "Search on this page")}
        <input
          type="search"
          maxLength={100}
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
        />
      </label>
      <div role="status" className="sub">
        {visible.length}{" "}
        {visible.length === 1
          ? t("risultato", "result")
          : t("risultati", "results")}
      </div>
      {visible.map((row) => (
        <button
          key={row.id}
          type="button"
          className="queue-row"
          aria-current={row.id === current ? "page" : undefined}
          onClick={() => choose(row.id)}
        >
          <strong lang={row.language}>{row.subject}</strong>
          <small>
            #{row.id} · {fmt(row.priority)} ·{" "}
            {fmt(row.disposition ?? row.status)}
          </small>
        </button>
      ))}
      <div className="row">
        <button
          type="button"
          disabled={number === 1}
          onClick={() => {
            select(number - 1);
            setFilter("");
          }}
        >
          {t("Precedenti", "Previous")}
        </button>
        <button
          type="button"
          disabled={number * 20 >= data.total}
          onClick={() => {
            select(number + 1);
            setFilter("");
          }}
        >
          {t("Successivi", "Next")}
        </button>
      </div>
    </>
  );
}
