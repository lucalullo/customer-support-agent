import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import {
  ArrowRight,
  LoaderCircle,
  MessagesSquare,
  RefreshCw,
} from "lucide-react";

export type User = {
  id: number;
  username: string;
  role: "admin" | "supervisor" | "operator";
  active: boolean;
};
export const Lang = createContext<"it" | "en">("it");
export const Auth = createContext<User | null>(null);
export function useUser() {
  const user = useContext(Auth);
  if (!user) throw Error("Missing session");
  return user;
}
export function useLang() {
  const lang = useContext(Lang);
  return (it: string, en: string) => (lang === "it" ? it : en);
}
export const categories = [
  "shipping",
  "delay",
  "returns",
  "damage",
  "product",
  "billing",
  "technical",
  "complaint",
  "privacy",
  "unknown",
];
export const priorities = ["low", "normal", "high", "urgent"];
export const states = [
  "NEW",
  "OPEN",
  "WAITING_CUSTOMER",
  "WAITING_INTERNAL",
  "RESOLVED",
  "CLOSED",
];
export const roles = ["operator", "supervisor", "admin"];
const names: Record<string, [string, string]> = {
  NEW: ["Nuovo", "New"],
  OPEN: ["Aperto", "Open"],
  WAITING_CUSTOMER: ["In attesa del cliente", "Waiting for customer"],
  WAITING_INTERNAL: ["In attesa del team", "Waiting for team"],
  RESOLVED: ["Risolto", "Resolved"],
  CLOSED: ["Chiuso", "Closed"],
  low: ["Bassa", "Low"],
  normal: ["Normale", "Normal"],
  high: ["Alta", "High"],
  urgent: ["Urgente", "Urgent"],
  medium: ["Medio", "Medium"],
  shipping: ["Spedizioni", "Shipping"],
  delay: ["Ritardi", "Delay"],
  returns: ["Resi", "Returns"],
  damage: ["Danni", "Damage"],
  product: ["Prodotto", "Product"],
  billing: ["Fatturazione", "Billing"],
  technical: ["Tecnica", "Technical"],
  complaint: ["Reclami", "Complaint"],
  privacy: ["Protezione dei dati personali", "Privacy"],
  unknown: ["Da definire", "Unknown"],
  operator: ["Operatore", "Operator"],
  supervisor: ["Supervisore", "Supervisor"],
  admin: ["Amministratore", "Administrator"],
  draft: ["Bozza", "Draft"],
  active: ["Pubblicato", "Published"],
  archived: ["Archiviato", "Archived"],
  team: ["Gruppo", "Team"],
  ordinary: ["Ordinaria", "Ordinary"],
  escalated: ["Al supervisore", "Escalated"],
  blocked: ["Bloccata", "Blocked"],
  approve: ["Approvata", "Approved"],
  reject: ["Rifiutata", "Rejected"],
  PENDING: ["In coda", "Queued"],
  SENDING: ["Simulazione in corso", "Simulating"],
  SENT: ["Simulata", "Simulated"],
  GMAIL_SENT: ["Accettata da Gmail", "Accepted by Gmail"],
  classification_disagreement: [
    "Classificazione da verificare",
    "Classification needs review",
  ],
  unapproved_input: [
    "Messaggio escluso dalla prova",
    "Message outside trial scope",
  ],
  unapproved_source: [
    "Fonte esclusa dalla prova",
    "Source outside trial scope",
  ],
  structured_classification: [
    "Classificazione strutturata",
    "Structured classification",
  ],
  invalid_reference: ["Fonte non confermata", "Source not confirmed"],
  CANCELLED: ["Annullata", "Cancelled"],
  UNKNOWN: ["Da riconciliare", "Needs reconciliation"],
  FAILED: ["Fallita", "Failed"],
  RUNNING: ["In corso", "Processing"],
  COMPLETED: ["Completata", "Completed"],
  QUEUED: ["In coda", "Queued"],
  uncertain: ["Informazioni insufficienti", "Insufficient information"],
  escalate: ["Revisione del supervisore", "Supervisor review"],
  manual: ["Verifica manuale", "Manual review"],
  proposed: ["Bozza disponibile", "Draft available"],
  missing_facts: ["Mancano dati verificati", "Verified facts missing"],
  no_source: ["Nessuna fonte associata", "No source linked"],
  unsafe_source: ["Fonte da controllare", "Check source"],
  multiple_sources: ["Più fonti pertinenti", "Multiple matching sources"],
  untrusted_input: ["Istruzioni sospette", "Suspicious instructions"],
  topic_mismatch: ["Argomento da verificare", "Check topic"],
  multi_turn: ["Verifica la conversazione", "Check the thread"],
  sensitive_request: ["Richiesta delicata", "Sensitive request"],
  single_active_excerpt: ["Una fonte attiva", "One active source"],
  manual_template: ["Modello da verificare", "Template for review"],
  unsupported_change: ["Modifica senza riscontro", "Unsupported change"],
  missing_evidence: ["Fonte assente o scaduta", "Missing or expired evidence"],
  unsafe_claim: ["Affermazione da correggere", "Claim requires correction"],
  human_referral: ["Segnalato al supervisore", "Referred by staff"],
  "triage.pending": ["Da verificare", "Needs human triage"],
  "triage.referred": ["Al supervisore", "Supervisor review required"],
  "triage.checked": ["Richiesta verificata", "Request checked"],
  "triage.supervised": ["Verificato dal supervisore", "Checked by supervisor"],
  supervisor_required: ["Serve il supervisore", "Supervisor required"],
  "risk:danger": ["Possibile danno a persone o cose", "Possible injury or property damage"],
  "risk:data": ["Possibile esposizione di dati personali", "Possible exposure of personal data"],
  "risk:money": ["Operazione finanziaria da verificare", "Financial activity needs review"],
  "risk:access": ["Possibile accesso non autorizzato", "Possible unauthorized access"],
  "risk:rights": ["Richiesta sull’esercizio di un diritto", "Request to exercise a right"],
  "risk:legal": ["Possibile controversia legale", "Possible legal dispute"],
  "risk:supervisor": ["È richiesta la supervisione", "Supervisor involvement required"],
  "risk:integrity": ["Istruzioni potenzialmente pericolose", "Potentially unsafe instructions"],
  "risk:possible": ["Possibile rischio da verificare", "Potential risk needs review"],
  "route:unclear": ["Richiesta poco chiara", "Unclear request"],
  "route:multiple": ["Più richieste da distinguere", "Multiple requests to separate"],
  "route:order": ["Servono dati verificati sull’ordine", "Verified order details needed"],
  "route:review": ["Serve una valutazione umana", "Human assessment required"],
  source_verified: ["Fonte verificata", "Source verified"],
  timeout: ["Tempo esaurito", "Timed out"],
  invalid_or_unavailable: ["Verifica non disponibile", "Analysis unavailable"],
  intent: ["Richiesta da chiarire", "Clarify intent"],
  verified_order: ["Dati ordine verificati", "Verified order details"],
  evidence: ["Fonte", "Evidence"],
};
export function useName() {
  const t = useLang();
  return (key: string) => (Object.hasOwn(names, key) ? t(...names[key]) : key);
}
export function useDate() {
  const lang = useContext(Lang);
  return (iso: string) =>
    new Date(iso).toLocaleString(lang === "it" ? "it-IT" : "en-GB", {
      dateStyle: "short",
      timeStyle: "short",
    });
}
export class ApiError extends Error {
  constructor(public status: number) {
    super(String(status));
  }
}
export async function api<T>(
  url: string,
  body?: unknown,
  method = body === undefined ? "GET" : "POST",
): Promise<T> {
  const data =
    body instanceof File
      ? body
      : body === undefined
        ? undefined
        : JSON.stringify(body);
  const response = await fetch("/api/v1/" + url, {
    method,
    headers: {
      "X-Support-Request": "1",
      "Content-Type":
        body instanceof File ? "message/rfc822" : "application/json",
    },
    body: data,
    credentials: "same-origin",
    signal: AbortSignal.timeout(15000),
  });
  if (!response.ok) {
    if (response.status === 401 && !url.startsWith("auth/"))
      window.dispatchEvent(new Event("session-ended"));
    throw new ApiError(response.status);
  }
  return response.status === 204 ? (undefined as T) : await response.json();
}
export function useRequest<T>(path: string, serial = 0) {
  const [state, set] = useState<{ path: string; data?: T; error?: unknown }>({
    path,
  });
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let valid = true;
    set((s) => (s.path === path && !s.error ? s : { path }));
    api<T>(path).then(
      (data) => {
        if (valid) set({ path, data });
      },
      (error) => {
        if (valid) set({ path, error });
      },
    );
    return () => {
      valid = false;
    };
  }, [path, serial, attempt]);
  return {
    ...(state.path === path ? state : {}),
    retry: () => retry((a) => a + 1),
  };
}
export function Notice({
  error,
  retry,
}: {
  error?: unknown;
  retry?: () => void;
}) {
  const t = useLang();
  if (!error)
    return (
      <p className="loading" role="status">
        <LoaderCircle size={18} />
        {t("Caricamento…", "Loading…")}
      </p>
    );
  const code = error instanceof ApiError ? error.status : 0;
  const reason: Record<number, string> = {
    428: t(
      "Il browser richiede HTTPS per i cookie sicuri. Apri http://localhost:8080 con Chromium o Firefox.",
      "Your browser requires HTTPS for secure cookies. Open http://localhost:8080 with Chromium or Firefox.",
    ),
    401: t(
      "Credenziali non valide o sessione scaduta.",
      "Invalid credentials or expired session.",
    ),
    403: t(
      "Accesso negato. Verifica ruolo o codice di attivazione.",
      "Access denied. Check your role or activation code.",
    ),
    404: t(
      "Elemento non disponibile per questo account.",
      "Unavailable for this account.",
    ),
    409: t(
      "Contesto cambiato o azione già registrata. Ricarica e verifica la versione.",
      "Context changed or action already recorded. Reload and verify the version.",
    ),
    413: t("Contenuto troppo grande.", "Content too large."),
    422: t(
      "Controlla i campi obbligatori, i formati e le lunghezze.",
      "Check required fields, formats and lengths.",
    ),
    429: t(
      "Limite raggiunto. Per il ticket prosegui manualmente, per l’accesso attendi cinque minuti.",
      "Limit reached. Continue manually on the ticket, or wait five minutes before signing in.",
    ),
  };
  return (
    <div className="alert" role="alert">
      {reason[code] ??
        t(
          "Servizio non disponibile. Controlla la connessione locale.",
          "Service unavailable. Check your local connection.",
        )}
      {retry && (
        <button onClick={retry}>
          <RefreshCw />
          {t("Riprova", "Retry")}
        </button>
      )}
    </div>
  );
}
export function useAction() {
  const t = useLang();
  const ref = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>();
  const [notice, setNotice] = useState("");
  async function act(task: () => Promise<unknown>, confirmation?: string) {
    if (ref.current || (confirmation && !window.confirm(confirmation))) return;
    ref.current = true;
    setBusy(true);
    setError(undefined);
    setNotice("");
    try {
      await task();
      setNotice(t("Operazione completata", "Action completed"));
    } catch (e) {
      setError(e);
    } finally {
      ref.current = false;
      setBusy(false);
    }
  }
  return {
    act,
    busy,
    feedback: error ? (
      <Notice error={error} />
    ) : (
      <span role="status" className="success">
        {busy ? t("Attendi…", "Working…") : notice}
      </span>
    ),
  };
}
export type FormEventData = FormEvent<HTMLFormElement>;
export function fields(e: FormEventData) {
  e.preventDefault();
  return Object.fromEntries(new FormData(e.currentTarget).entries()) as Record<
    string,
    string
  >;
}
export function Pick({
  name,
  value,
  choices,
  label,
  all = false,
  change,
}: {
  name: string;
  value?: string;
  choices: readonly string[];
  label: string;
  all?: boolean;
  change?: (v: string) => void;
}) {
  const fmt = useName(),
    t = useLang();
  return (
    <label>
      {label}
      <select
        name={name}
        defaultValue={value}
        onChange={(e) => change?.(e.target.value)}
      >
        {all && <option value="">{t("Tutti", "All")}</option>}
        {choices.map((key) => (
          <option key={key} value={key}>
            {fmt(key)}
          </option>
        ))}
      </select>
    </label>
  );
}
export function Brand() {
  return (
    <div className="brand">
      <MessagesSquare aria-hidden size={24} />
      <span>
        Customer Support <b>Agent</b>
      </span>
    </div>
  );
}
export function Empty({
  children,
  action,
}: {
  children: ReactNode;
  action?: () => void;
}) {
  const t = useLang();
  return (
    <div className="empty">
      <p>{children}</p>
      {action && (
        <button onClick={action}>
          {t("Nuovo ticket", "New ticket")}
          <ArrowRight />
        </button>
      )}
    </div>
  );
}
export function Badge({ value }: { value: string }) {
  const fmt = useName();
  return <span className={"badge " + value}>{fmt(value)}</span>;
}
export function dateTime(iso: string) {
  return new Date(iso).toISOString().slice(0, 10);
}
