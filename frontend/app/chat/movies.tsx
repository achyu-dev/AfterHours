import { CalendarDays, X, Clapperboard, ArrowUpRight } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { Conversation, Film, Intent, Plan } from "./contracts";
import styles from "./chat.module.css";

type Controls = {
  busy: boolean;
  submit: (intent: Intent, label: string) => void;
};
export const example =
  "Can you tell me a detective movie starring the guy who plays Iron Man?";

function useAge(timestamp: number | null) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (timestamp === null) return;
    const timer = setInterval(() => setNow(Date.now()), 30000);
    return () => clearInterval(timer);
  }, [timestamp]);
  return timestamp === null
    ? null
    : Math.max(0, Math.floor((now / 1000 - timestamp) / 60));
}

export function FilmCard({
  movie,
  busy,
  submit,
  number,
  exchange,
}: Controls & { movie: Film; number: number; exchange: number }) {
  const id = `library-${exchange}-${movie.item_id}`;
  const libraryAge = useAge(movie.library_at);
  const catalogAge = useAge(movie.catalog_at);
  const stale = libraryAge !== null && libraryAge >= 15;
  const watched =
    stale || movie.watched === null
      ? "Watch status unknown"
      : movie.watched
        ? "Watched"
        : "Unwatched";
  const local = stale
    ? "Stale · search again"
    : (movie.library_status ??
      (movie.available === null
        ? "Availability unknown"
        : movie.available
          ? "Local (demo)"
          : "Not local"));
  return (
    <article className={styles.film}>
      <div className={styles.line}>
        <strong>
          {number}. {movie.title}
        </strong>
        <span>{movie.year}</span>
      </div>
      <div className={styles.facts}>
        {movie.minutes} min · {local} · {watched}
        {catalogAge !== null && (
          <div>
            {movie.language} · TMDB {catalogAge} min ago
            {catalogAge >= 15 && " (stale)"}
            {libraryAge !== null && ` · Jellyfin ${libraryAge} min ago`}
          </div>
        )}
      </div>
      <div className={styles.line}>
        <div className={styles.links}>
          {movie.credit_url && (
            <a href={movie.credit_url} target="_blank" rel="noreferrer">
              Cast <ArrowUpRight size={12} />
            </a>
          )}
          {movie.url ? (
            <a href={movie.url} target="_blank" rel="noreferrer">
              {movie.source} <ArrowUpRight size={12} />
            </a>
          ) : (
            movie.source
          )}
          {movie.library_url && !stale && movie.available && (
            <a href={movie.library_url} target="_blank" rel="noreferrer">
              Open in Jellyfin <ArrowUpRight size={12} />
            </a>
          )}
          {movie.available && catalogAge === null && (
            <a
              href={`#${id}`}
              onClick={() =>
                document.getElementById(id)?.setAttribute("open", "")
              }
            >
              Library item
            </a>
          )}
        </div>
        <button
          disabled={busy}
          aria-label={`Choose ${movie.title}`}
          onClick={() =>
            submit({ kind: "select", item_id: movie.item_id }, movie.title)
          }
        >
          Choose
        </button>
      </div>
      <details id={id}>
        <summary>Why this film?</summary>
        <p>{movie.reason}</p>
        <small>
          {catalogAge === null ? "Demo library" : movie.source} · {movie.title}{" "}
          ({movie.year}) · {local} · {watched}
        </small>
      </details>
    </article>
  );
}

export function Agenda({
  session,
  busy,
  submit,
}: Controls & { session: Conversation }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const locked = busy || !!session.pending || !!session.proposal;
  function act(
    plan: Plan,
    kind: "explain_plan" | "cancel_plan" | "move_plan",
    day?: "tomorrow" | "friday",
  ) {
    dialog.current?.close();
    const label =
      kind === "explain_plan"
        ? "Why this plan?"
        : kind === "cancel_plan"
          ? "Cancel plan"
          : `Move to ${day}`;
    submit(
      { kind, plan_id: plan.id, plan_revision: plan.revision, day },
      label,
    );
  }
  return (
    <>
      <button
        className={styles.settingsButton}
        onClick={() => dialog.current?.showModal()}
        disabled={busy}
      >
        <CalendarDays size={16} aria-hidden />
        Agenda{session.plans.length ? ` · ${session.plans.length}` : ""}
      </button>
      <dialog
        ref={dialog}
        className={`${styles.settings} ${styles.agenda}`}
        aria-labelledby="agenda-title"
      >
        <div className={styles.line}>
          <h2 id="agenda-title">Your agenda</h2>
          <button
            aria-label="Close agenda"
            onClick={() => dialog.current?.close()}
          >
            <X size={20} />
          </button>
        </div>
        <p>Private · Local only · Demo calendar</p>
        {locked && (
          <small>
            Finish the current preview in chat before making changes.
          </small>
        )}
        {!session.plans.length && <p>No confirmed plans.</p>}
        {session.plans.map((plan) => (
          <article key={plan.id} className={styles.film}>
            <strong>
              {plan.movie.title} ({plan.movie.year})
            </strong>
            <div className={styles.facts}>{plan.when}</div>
            <small>
              Confirmed · {plan.movie.minutes} min · {plan.movie.source} ·
              Revision {plan.revision}
            </small>
            <div className={styles.choices}>
              <button
                disabled={locked}
                onClick={() => act(plan, "explain_plan")}
              >
                Why this plan?
              </button>
              <button
                disabled={locked}
                onClick={() => act(plan, "move_plan", "tomorrow")}
              >
                Move to tomorrow
              </button>
              <button
                disabled={locked}
                onClick={() => act(plan, "move_plan", "friday")}
              >
                Move to Friday
              </button>
              <button
                disabled={locked}
                onClick={() => act(plan, "cancel_plan")}
              >
                Cancel plan
              </button>
            </div>
          </article>
        ))}
        <h3>Saved for later</h3>
        {!session.saved.length && <small>No saved films.</small>}
        {session.saved.map((m) => (
          <button
            className={styles.saved}
            key={m.item_id}
            disabled={locked}
            onClick={() => {
              dialog.current?.close();
              submit({ kind: "saved", item_id: m.item_id }, m.title);
            }}
          >
            <Clapperboard size={15} /> {m.title} · {m.minutes} min
          </button>
        ))}
      </dialog>
    </>
  );
}

export function MovieTools({
  session,
  busy,
  submit,
}: Controls & { session: Conversation }) {
  const preview = session.proposal;
  const film = preview?.movie ?? session.selected?.movie;
  if (!film) return null;
  const ask = (
    kind: "watch" | "why" | "save" | "dismiss" | "another" | "cancel",
    label: string,
  ) => (
    <button disabled={busy} onClick={() => submit({ kind }, label)}>
      {label}
    </button>
  );
  const labels = {
    schedule: "Confirm plan",
    move: "Confirm move",
    cancel_plan: "Confirm cancellation",
    save: "Confirm save",
    dismiss: "Confirm dismissal",
  };
  const scheduled = session.plans.some((p) => p.movie.item_id === film.item_id);
  return (
    <div
      role="region"
      aria-label={preview ? "Movie preview" : "Selected film"}
      className={preview ? styles.approval : styles.selection}
    >
      <strong>{film.title}</strong>
      {preview ? (
        <>
          <div className={styles.facts}>{preview.when}</div>
          <small>{preview.reason}</small>
          <small>
            Local only · Expires{" "}
            {new Date(preview.expires_at * 1000).toLocaleTimeString()}
          </small>
          <div className={styles.choices}>
            <button
              className={styles.primary}
              disabled={busy}
              onClick={() =>
                submit(
                  { kind: "confirm_movie", key: preview.key },
                  labels[preview.operation],
                )
              }
            >
              {labels[preview.operation]}
            </button>
            {["schedule", "move"].includes(preview.operation) &&
              ask("another", "Another time")}
            {preview.operation === "schedule" && (
              <>
                {ask("save", "Save for later")}
                {ask("dismiss", "Dismiss")}
              </>
            )}
            {ask("cancel", "Cancel")}
          </div>
        </>
      ) : (
        <>
          <small>
            {film.year} · {film.minutes} minutes ·{" "}
            {scheduled ? "On your agenda" : film.source}
          </small>
          <div className={styles.choices}>
            {!scheduled && (
              <>
                <button
                  disabled={busy}
                  className={styles.primary}
                  onClick={() =>
                    submit({ kind: "watch" }, "Can I watch it tonight?")
                  }
                >
                  Watch tonight
                </button>
                {ask("save", "Save for later")}
                {ask("dismiss", "Dismiss")}
              </>
            )}
            {ask("why", "Why?")}
            {ask("cancel", "Clear selection")}
          </div>
        </>
      )}
    </div>
  );
}
