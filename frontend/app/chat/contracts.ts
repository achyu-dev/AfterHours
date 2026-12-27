type Item = { item_id: string; label: string; category: string };
type Preview = { key: string; minutes: number; expires_at: number };
export type Intent =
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
function item(v: unknown): v is Item {
  return record(v) && strings([v.item_id, v.label, v.category]);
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
} {
  return (
    record(v) &&
    isConversation(v.conversation) &&
    isSettings(v.settings) &&
    typeof v.demo === "boolean" &&
    typeof v.model_enabled === "boolean"
  );
}
