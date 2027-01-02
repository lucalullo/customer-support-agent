export type Labelled = { id: number; username: string };
export type Entry = {
  id: number;
  body: string;
  received_at: string;
  author_id?: number;
};
export type Ticket = {
  id: number;
  triage_state: "pending" | "checked" | "referred" | "supervised";
  customer: string;
  subject: string;
  category: string;
  priority: string;
  status: string;
  assignee: number | null;
  language: string;
  created_at: string;
  updated_at: string;
  version: number;
  conversation: Entry[];
  notes: Entry[];
  history: {
    action: string;
    actor_id: number;
    status: string;
    version: number;
    occurred_at: string;
    assignee: number | null;
  }[];
  risk?: string;
  disposition?: string;
  reason?: string;
};
export type Page = { total: number; backlog: number; items: Ticket[] };
export type Evidence = {
  id: number;
  revision: number;
  position: number;
  body: string;
  title: string;
};
export type Analysis = {
  reason: string;
  provider_ms?: number;
  provider_stage_attempts?: string[];
  usage?: { total: number | null; estimated_usd: number | null };
  outcome: string;
  control?: {
    next: string;
    recovery?: string;
    version: number;
    policy: number;
  };
  semantic?: { topic: string; hazard: string; tie: boolean };
  triage?: {
    summary: string;
    reason?: string;
    category: string;
    risk: string;
    priority: string;
    missing: string[];
  };
  draft?: string;
  evidence?: Evidence;
};
export type Draft = {
  channel: "demo" | "gmail_test";
  id: number;
  revision: number;
  ticket_version: number;
  run_id: number;
  author: number;
  recipient: string;
  content: string;
  disposition: string;
  reason: string;
  decision?: string;
  review_reason?: string;
  reviewer?: number;
  delivery_id?: number;
  state?: string;
};
export type Workflow = {
  policy: number;
  run: {
    policy_version: number;
    id: number;
    ticket_version: number;
    provider: string;
    model: string;
    elapsed_ms: number;
    result: Analysis;
  } | null;
  versions: Draft[];
  alternatives: string[];
};
export type Metrics = {
  backlog: number;
  important: number;
  pending: number;
  total: number;
  decisions: number;
  rejected: number;
  analyses: number;
  escalations: number;
  failures: number;
  median_ms: number | null;
  p95_ms: number | null;
  series: { date: string; total: number }[];
  simulated: number;
};
export type Article = {
  id: number;
  scope: string;
  title: string;
  revision: number;
  state: string;
  language: string;
  category: string;
  body: string;
  valid_until?: string;
};
