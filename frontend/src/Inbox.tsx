import { useState } from "react";
import {
  ArrowRight,
  Plus,
  Search,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  MailOpen,
  ListFilter,
  RotateCcw,
  CalendarDays,
} from "lucide-react";
import {
  useLang,
  useName,
  useRequest,
  useUser,
  Notice,
  fields,
  Pick,
  categories,
  priorities,
  states,
  Badge,
  Empty,
  useDate,
} from "./core";
import type { Ticket, Page, Metrics, Labelled } from "./model";

type Navigation = { open: (id: number) => void; newCase: () => void };
function Create({ newCase }: { newCase: () => void }) {
  const t = useLang();
  return (
    <button className="primary" onClick={newCase}>
      <Plus />
      {t("Nuovo ticket", "New ticket")}
    </button>
  );
}
function Rows({
  items,
  open,
}: {
  items: Ticket[];
  open: (id: number) => void;
}) {
  const t = useLang(),
    fmt = useName(),
    date = useDate();
  return (
    <div className="rows">
      {items.map((item) => (
        <button
          key={item.id}
          className="ticketRow"
          onClick={() => open(item.id)}
        >
          <span className="mono">#{item.id}</span>
          <span className="subject">
            <strong lang={item.language}>{item.subject}</strong>
            {item.priority === "urgent" && !["CLOSED","RESOLVED"].includes(item.status) && (
              <small className="mobileUrgent">{fmt(item.priority)}</small>
            )}
            <small>{item.customer || fmt(item.reason ?? "")}</small>
          </span>
          <span className="priority">
            <b className={item.priority} aria-hidden />
            {fmt(item.priority)}
          </span>
          <span>
            <Badge
              value={
                item.triage_state === "referred" &&
                !["CLOSED", "RESOLVED"].includes(item.status)
                  ? "escalated"
                  : (item.disposition ?? item.status)
              }
            />
          </span>
          <time dateTime={item.updated_at || item.created_at}>
            {date(item.updated_at || item.created_at)}
          </time>
          <ArrowRight aria-label={t("Apri", "Open")} />
        </button>
      ))}
    </div>
  );
}

export function Dashboard({
  details,
  open,
  newCase,
  review,
  inbox,
}: Navigation & { details: boolean; review: () => void; inbox: () => void }) {
  const t = useLang(),
    user = useUser();
  const [days, range] = useState(7);
  const { data, error, retry } = useRequest<Metrics>("analytics?days=" + days);
  const latest = useRequest<Page>("tickets?size=6&sort=action");
  if (!data) return <Notice error={error} retry={retry} />;
  const peak = Math.max(1, ...data.series.map((day) => day.total));
  const scope =
    user.role === "supervisor"
      ? t("Tutto il team", "Whole team")
      : t("Assegnati a me", "Assigned to me");
  const metrics = [
    [t("Analisi eseguite", "Analyses"), data.analyses],
    [
      t("Escalation su analisi", "Escalations per analysis"),
      data.escalations + " / " + data.analyses,
    ],
    [
      t("Fallback manuali", "Manual fallbacks"),
      data.failures + " / " + data.analyses,
    ],
    [
      t("Rifiuti su decisioni", "Rejections per decision"),
      data.rejected + " / " + data.decisions,
    ],
    [
      t("Latenza mediana", "Median latency"),
      data.median_ms === null ? "—" : data.median_ms + " ms",
    ],
    [
      t("Latenza p95", "p95 latency"),
      data.p95_ms === null ? "—" : data.p95_ms + " ms",
    ],
    [t("Invii simulati", "Simulated sends"), data.simulated],
  ];
  return (
    <>
      <div className="heading">
        <div>
          <p className="overline">{scope}</p>
          <h1>
            {details
              ? t("Analisi delle attività", "Activity analytics")
              : t("Panoramica", "Overview")}
          </h1>
        </div>
        {details ? (
          <button onClick={retry}>
            <RefreshCw />
            {t("Aggiorna", "Refresh")}
          </button>
        ) : (
          <Create newCase={newCase} />
        )}
      </div>
      <div className="facts">
        <button onClick={inbox}>
          <span>{t("Ticket attivi", "Active tickets")}</span>
          <strong>{data.backlog}</strong>
          <small>
            {t("Di cui a priorità alta o urgente", "Including high and urgent")}{" "}
            · {data.important}
          </small>
        </button>
        <button onClick={review}>
          <span>{t("In revisione", "In review")}</span>
          <strong>{data.pending}</strong>
          <small>
            {t("Bozze e richieste al supervisore", "Drafts and referrals")}
          </small>
        </button>
        <div>
          <span>{t("Nuove richieste", "New requests")}</span>
          <strong>{data.total}</strong>
          <small>
            {t("Ultimi", "Last")} {days} {t("giorni", "days")}
          </small>
        </div>
      </div>
      <section className="panel trend">
        <div className="sectionHead">
          <h2>{t("Ticket ricevuti", "Incoming tickets")}</h2>
          <label className="inline">
            <CalendarDays />
            <select
              aria-label={t("Periodo", "Time range")}
              value={days}
              onChange={(e) => range(+e.target.value)}
            >
              {[7, 14, 30].map((n) => (
                <option key={n} value={n}>
                  {n} {t("giorni", "days")}
                </option>
              ))}
            </select>
          </label>
        </div>
        {data.total ? (
          <div className="series">
            {data.series.map((day) => (
              <div key={day.date} title={day.date + " · " + day.total}>
                <span>{day.total}</span>
                <meter
                  min={0}
                  value={day.total}
                  max={peak}
                  aria-label={day.date}
                />
                <small>
                  {day.date.slice(8)}/{day.date.slice(5, 7)}
                </small>
              </div>
            ))}
          </div>
        ) : (
          <Empty>
            {t(
              "Nessuna richiesta ricevuta nel periodo selezionato.",
              "No requests received in this period.",
            )}
          </Empty>
        )}
      </section>
      {details ? (
        <section className="panel">
          <div className="sectionHead">
            <h2>{t("Controlli e revisioni", "Checks and decisions")}</h2>
            <small>
              {t("Ultimi", "Last")} {days} {t("giorni", "days")} · UTC
            </small>
          </div>
          <dl className="stats">
            {metrics.map(([key, value]) => (
              <div key={key}>
                <dt>{key}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          <p className="hint">
            {t(
              "I conteggi si basano sui ticket oggi accessibili. Tempi di analisi in millisecondi. Il simulatore locale non usa token a pagamento.",
              "Counts use tickets currently in scope. Analysis duration is in milliseconds. The local simulator uses no paid tokens.",
            )}
          </p>
        </section>
      ) : (
        <section className="panel">
          <div className="sectionHead">
            <h2>{t("Richieste in ordine di intervento", "Requests by action priority")}</h2>
            <button className="link" onClick={inbox}>
              {t("Vedi tutti", "View all")}
              <ArrowRight />
            </button>
          </div>
          {latest.data ? (
            latest.data.items.length ? (
              <Rows items={latest.data.items} open={open} />
            ) : (
              <Empty action={newCase}>
                {t(
                  "Non ci sono ancora ticket visibili.",
                  "There are no visible tickets yet.",
                )}
              </Empty>
            )
          ) : (
            <Notice error={latest.error} retry={latest.retry} />
          )}
        </section>
      )}
    </>
  );
}

function Assignment({ change }: { change: (id: string) => void }) {
  const t = useLang();
  const { data, error, retry } = useRequest<Labelled[]>("operators");
  if (!data) return <Notice error={error} retry={retry} />;
  return (
    <label>
      {t("Operatore", "Operator")}
      <select name="assignee" onChange={(e) => change(e.target.value)}>
        <option value="">{t("Tutti", "All")}</option>
        {data.map((u) => (
          <option key={u.id} value={u.id}>
            {u.username}
          </option>
        ))}
      </select>
    </label>
  );
}
export function InboxPage({
  open,
  newCase,
  queue,
}: Navigation & { queue: boolean }) {
  const user = useUser(),
    t = useLang();
  const [page, go] = useState(1),
    [filters, set] = useState<Record<string, string>>({});
  const [expanded, show] = useState(false);
  const [reset, clear] = useState(0);
  function filter(name: string, value: string) {
    go(1);
    set((prev) => ({ ...prev, [name]: value }));
  }
  const query = new URLSearchParams(
    Object.entries(filters).filter(([, v]) => v),
  );
  query.set("page", String(page));
  if (!queue && !filters.sort) query.set("sort", "action");
  const { data, error, retry } = useRequest<Page | Ticket[]>(
    (queue ? "review-queue?" : "tickets?") + query,
  );
  const items = Array.isArray(data)
    ? [...data].sort((a,b) => Number(b.priority === "urgent") - Number(a.priority === "urgent")).slice(0,25)
    : data?.items;
  const more = Array.isArray(data)
    ? data.length > 25
    : (data?.total ?? 0) > page * 25;
  return (
    <>
      <div className="heading">
        <h1>
          {queue
            ? t("Coda di revisione", "Review queue")
            : t("Ticket", "Tickets")}
        </h1>
        <div className="row">
          <button
            title={t("Aggiorna", "Refresh")}
            aria-label={t("Aggiorna", "Refresh")}
            onClick={retry}
            className="icon"
          >
            <RefreshCw />
          </button>
          {!queue && <Create newCase={newCase} />}
        </div>
      </div>
      {!queue && (
        <form
          key={reset}
          className="toolbar"
          onSubmit={(event) => filter("q", fields(event).q)}
        >
          <div className="search">
            <Search />
            <input
              aria-label={t("Cerca ticket", "Search tickets")}
              name="q"
              maxLength={100}
              defaultValue={filters.q}
              placeholder={t(
                "Cerca per oggetto o messaggio",
                "Search subjects and messages",
              )}
            />
            <button>{t("Cerca", "Search")}</button>
          </div>
          <button
            type="button"
            aria-expanded={expanded}
            onClick={() => show(!expanded)}
          >
            <ListFilter />
            {t("Filtri", "Filters")}{" "}
            {Object.values(filters).filter(Boolean).length || ""}
          </button>
          <button
            type="button"
            aria-label={t("Azzera filtri", "Reset filters")}
            className="icon"
            onClick={() => {
              set({});
              go(1);
              clear((v) => v + 1);
            }}
          >
            <RotateCcw />
          </button>
          <div hidden={!expanded} className="filters">
            <Pick
              name="status"
              label={t("Stato", "Status")}
              choices={states}
              all
              change={(v) => filter("status", v)}
            />
            <Pick
              name="priority"
              label={t("Priorità", "Priority")}
              choices={priorities}
              all
              change={(v) => filter("priority", v)}
            />
            <Pick
              name="category"
              label={t("Categoria", "Category")}
              choices={categories}
              all
              change={(v) => filter("category", v)}
            />
            {user.role === "supervisor" && (
              <Assignment change={(v) => filter("assignee", v)} />
            )}
            <label>
              {t("Ordina per", "Sort by")}
              <select
                name="sort"
                value={filters.sort || "action"}
                onChange={(e) => filter("sort", e.target.value)}
              >
                <option value="action">{t("Urgenti aperti prima", "Urgent open first")}</option>
                <option value="recent">{t("Più recenti", "Newest")}</option>
                <option value="oldest">{t("Meno recenti", "Oldest")}</option>
              </select>
            </label>
          </div>
        </form>
      )}
      <section className="panel">
        <div className="sectionHead">
          <h2>
            <MailOpen />
            {queue
              ? t("Bozze da esaminare", "Drafts to check")
              : t("Posta in arrivo", "Inbox")}
          </h2>
          {data && !Array.isArray(data) && (
            <small>
              {data.total} {data.total === 1 ? t("risultato", "result") : t("risultati", "results")}
            </small>
          )}
        </div>
        {!items ? (
          <Notice error={error} retry={retry} />
        ) : items.length ? (
          <Rows items={items} open={open} />
        ) : (
          <Empty>
            {queue
              ? t("Nessun ticket in revisione.", "No tickets awaiting review.")
              : t(
                  "Nessun ticket per questa selezione.",
                  "No tickets match this selection.",
                )}
          </Empty>
        )}
        {(more || page > 1) && (
          <div className="pager">
            <button disabled={page === 1} onClick={() => go(page - 1)}>
              <ChevronLeft />
              {t("Indietro", "Previous")}
            </button>
            {page}
            <button disabled={!more} onClick={() => go(page + 1)}>
              {t("Avanti", "Next")}
              <ChevronRight />
            </button>
          </div>
        )}
      </section>
    </>
  );
}
