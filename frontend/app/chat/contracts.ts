export type Film = {
  item_id: string;
  title: string;
  year: number;
  minutes: number;
  reason: string;
  source: string;
  url: string | null;
  credit_url: string | null;
  available: boolean | null;
  watched: boolean | null;
  library_url: string | null;
  library_status: string | null;
  language: string | null;
  library_at: number | null;
  catalog_at: number | null;
};
export type Plan = {
  id: string;
  revision: number;
  movie: Film;
  when: string;
  reason: string;
};
type Proposal = {
  key: string;
  movie: Film;
  when: string;
  reason: string;
  operation: "save" | "dismiss" | "schedule" | "move" | "cancel_plan";
  expires_at: number;
};
type Item = {
  item_id: string;
  label: string;
  category: string;
  movie: Film | null;
};
type Preview = { key: string; minutes: number; expires_at: number };
export type Intent =
  | { kind: "watch" | "why" | "save" | "dismiss" | "another" }
  | { kind: "saved"; item_id: string }
  | { kind: "confirm_movie"; key: string }
  | {
      kind: "move_plan" | "cancel_plan" | "explain_plan";
      plan_id: string;
      plan_revision: number;
      day?: "tomorrow" | "friday";
    }
  | { kind: "text"; text: string }
  | { kind: "select"; item_id: string }
  | { kind: "timer"; minutes: number }
  | { kind: "confirm"; preview: Preview }
  | { kind: "date"; day: "tomorrow" | "friday" }
  | { kind: "suggest" | "plans" | "cancel" | "stop_timer" };

export type Reply = {
  status: string;
  message: string;
  intent: string;
  source: string;
  change: string;
  items: Item[];
};

export type Conversation = {
  proposal: Proposal | null;
  plans: Plan[];
  saved: Film[];
  revision: number;
  selected: Item | null;
  day: string | null;
  pending: Preview | null;
  timer_until: number | null;
  reply: Reply | null;
};

export type Settings = {
  source: string;
  status: string;
  warnings: string[];
  values: {
    city: string;
    timezone: string;
    interests: string[];
    modes: string[];
    days: string[];
    start: string;
    end: string;
    gap_minutes: number;
    event_topics: string[];
    free_events_only: boolean;
    avoid_spoilers: boolean;
    prefer_local: boolean;
    prefer_unwatched: boolean;
    ask_before_changes: boolean;
  };
};

export function record(v: unknown): v is Record<string, unknown> {
  return v !== null && typeof v === "object" && !Array.isArray(v);
}
function strings(v: unknown): v is string[] {
  return (
    Array.isArray(v) && v.every((item: unknown) => typeof item === "string")
  );
}
function film(v: unknown): v is Film {
  return (
    record(v) &&
    strings([v.item_id, v.title, v.reason, v.source]) &&
    Number.isSafeInteger(v.year) &&
    Number.isSafeInteger(v.minutes) &&
    [v.watched, v.available].every(
      (x) => x === null || typeof x === "boolean",
    ) &&
    [v.library_status, v.language].every(
      (x) => x === null || typeof x === "string",
    ) &&
    [v.library_at, v.catalog_at].every(
      (x) => x === null || Number.isSafeInteger(x),
    ) &&
    (v.library_url === null ||
      (typeof v.library_url === "string" &&
        /^https:\/\/[a-zA-Z0-9.-]+(:[0-9]+)?(\/[a-zA-Z0-9_-]+)*\/web\/#\/details\?id=[a-f0-9]{32}&serverId=[a-f0-9]{32}$/.test(
          v.library_url,
        ))) &&
    [v.url, v.credit_url].every(
      (x) => x === null || (typeof x === "string" && x.startsWith("https://")),
    )
  );
}
function plan(v: unknown): v is Plan {
  return (
    record(v) &&
    strings([v.id, v.when, v.reason]) &&
    Number.isSafeInteger(v.revision) &&
    film(v.movie)
  );
}
function proposal(v: unknown): v is Proposal {
  return (
    record(v) &&
    strings([v.key, v.when, v.reason]) &&
    Number.isSafeInteger(v.expires_at) &&
    typeof v.operation === "string" &&
    ["save", "dismiss", "schedule", "move", "cancel_plan"].includes(
      v.operation,
    ) &&
    film(v.movie)
  );
}
function item(v: unknown): v is Item {
  return (
    record(v) &&
    strings([v.item_id, v.label, v.category]) &&
    (v.movie === null || film(v.movie))
  );
}
export function isSettings(v: unknown): v is Settings {
  if (!record(v) || !record(v.values)) return false;
  const p = v.values;
  return (
    strings([v.source, v.status, p.city, p.timezone, p.start, p.end]) &&
    strings(v.warnings) &&
    [p.interests, p.modes, p.days, p.event_topics].every(strings) &&
    Number.isSafeInteger(p.gap_minutes) &&
    [
      p.free_events_only,
      p.prefer_local,
      p.prefer_unwatched,
      p.avoid_spoilers,
      p.ask_before_changes,
    ].every((value) => typeof value === "boolean")
  );
}
export function isConversation(v: unknown): v is Conversation {
  if (!record(v)) return false;
  const { revision, selected, day, pending, timer_until, reply } = v;
  return (
    Array.isArray(v.plans) &&
    v.plans.every(plan) &&
    Array.isArray(v.saved) &&
    v.saved.every(film) &&
    (v.proposal === null || proposal(v.proposal)) &&
    Number.isSafeInteger(revision) &&
    (selected === null || item(selected)) &&
    (day === null || typeof day === "string") &&
    (timer_until === null || Number.isSafeInteger(timer_until)) &&
    (pending === null ||
      (record(pending) &&
        typeof pending.key === "string" &&
        Number.isSafeInteger(pending.minutes) &&
        Number.isSafeInteger(pending.expires_at))) &&
    (reply === null ||
      (record(reply) &&
        strings([
          reply.status,
          reply.intent,
          reply.message,
          reply.source,
          reply.change,
        ]) &&
        Array.isArray(reply.items) &&
        reply.items.every(item)))
  );
}
export function isWorkspace(v: unknown): v is {
  conversation: Conversation;
  settings: Settings;
  demo: boolean;
  model_enabled: boolean;
  replay: boolean;
} {
  return (
    record(v) &&
    isConversation(v.conversation) &&
    isSettings(v.settings) &&
    typeof v.demo === "boolean" &&
    typeof v.model_enabled === "boolean" &&
    typeof v.replay === "boolean"
  );
}
