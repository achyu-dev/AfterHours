import { History, X } from "lucide-react";
import { useRef, useState } from "react";
import { LocalError, send } from "../local-api";
import { record } from "./contracts";
import styles from "./chat.module.css";

const labels = {
  references: "Conversation references",
  actions: "Actions",
  dismissals: "Dismissals",
  notifications: "Notifications",
};
type Scope = keyof typeof labels;
type Listing = {
  scope: Scope;
  mode: "demo" | "live";
  temporary: boolean;
  entries: { summary: string; timestamp: number; deadline: boolean }[];
  page: number;
  total: number;
  preview: {
    scope: Scope;
    key: string;
    count: number;
    expires_at: number;
  } | null;
};
function valid(data: unknown, scope: Scope, page: number): data is Listing {
  if (!record(data) || data.scope !== scope || data.page !== page) return false;
  const preview = data.preview;
  return (
    (data.mode === "demo" || data.mode === "live") &&
    typeof data.temporary === "boolean" &&
    Number.isSafeInteger(data.total) &&
    Array.isArray(data.entries) &&
    data.entries.every(
      (row: unknown) =>
        record(row) &&
        typeof row.summary === "string" &&
        Number.isSafeInteger(row.timestamp) &&
        typeof row.deadline === "boolean",
    ) &&
    (preview === null ||
      (record(preview) &&
        preview.scope === scope &&
        preview.count === data.total &&
        typeof preview.key === "string" &&
        Number.isSafeInteger(preview.expires_at)))
  );
}

export function Activity({
  busy,
  refreshed,
}: {
  busy: boolean;
  refreshed: () => Promise<void>;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [list, setList] = useState<Listing>();
  const [scope, setScope] = useState<Scope>("references");
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const preview = list?.preview;

  function failure(e: unknown) {
    setList(undefined);
    setError(
      e instanceof LocalError && e.status === 409
        ? "History or the preview changed. Refresh the list before trying again."
        : "Couldn’t verify local history. Check the API and database, then refresh or reload the page.",
    );
  }

  async function load(next: Scope, page = 0, review = false, message = "") {
    setWorking(true);
    setError("");
    setNotice(message);
    setScope(next);
    if (next !== scope) setList(undefined);
    try {
      const data = await send(review ? "history/preview" : "history", {
        scope: next,
        page,
      });
      if (!valid(data, next, page) || !!data.preview !== review)
        throw new Error();
      setList(data);
    } catch (e) {
      failure(e);
    } finally {
      setWorking(false);
    }
  }

  async function decide(choice: "cancel" | "confirm", dismiss = false) {
    if (!preview || working) return;
    setWorking(true);
    try {
      const result = await send("history/decision", { choice, preview });
      if (
        !record(result) ||
        result.scope !== scope ||
        result.removed !== (choice === "confirm" ? preview.count : 0)
      )
        throw new Error();
      if (
        choice === "confirm" &&
        (scope === "references" || scope === "actions")
      )
        await refreshed();
      if (dismiss) {
        dialog.current?.close();
        setList(undefined);
        setWorking(false);
        return;
      }
      await load(
        scope,
        0,
        false,
        choice === "cancel"
          ? "Cancelled. Nothing cleared."
          : `Cleared ${preview.count} ${preview.count === 1 ? "record" : "records"}.`,
      );
    } catch (e) {
      failure(e);
      setWorking(false);
    }
  }

  function close() {
    if (working) return;
    if (preview) {
      void decide("cancel", true);
      return;
    }
    dialog.current?.close();
    setList(undefined);
  }

  return (
    <>
      <button
        disabled={busy}
        className={styles.settingsButton}
        onClick={() => {
          dialog.current?.showModal();
          void load(scope);
        }}
      >
        <History size={16} aria-hidden />
        History
      </button>
      <dialog
        ref={dialog}
        className={`${styles.settings} ${styles.activity}`}
        aria-labelledby="activity-title"
        onCancel={(event) => {
          event.preventDefault();
          close();
        }}
      >
        <div className={styles.line}>
          <h2 id="activity-title">Local history</h2>
          <button aria-label="Close history" disabled={working} onClick={close}>
            <X size={20} />
          </button>
        </div>
        <label>
          History type
          <select
            value={scope}
            disabled={working || !!preview}
            onChange={(event) => void load(event.target.value as Scope)}
          >
            {Object.entries(labels).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <div role="status">{working ? "Checking…" : notice}</div>
        {error && (
          <div className={styles.warning} role="alert">
            {error}
            <button onClick={() => void load(scope)} disabled={working}>
              Refresh history
            </button>
          </div>
        )}
        {list && (
          <>
            <small>
              All {list.mode === "demo" ? "demo" : "private"} sessions ·{" "}
              {list.total} {list.total === 1 ? "record" : "records"}
            </small>
            {!preview && (
              <code>
                {list.temporary ? "Temporary folder · " : "runtime/"}
                {list.mode}/afterhours.sqlite3
              </code>
            )}
            {!list.total ? (
              <p>No records in this category.</p>
            ) : (
              <>
                <ol className={styles.entries}>
                  {list.entries.map((entry, i) => (
                    <li key={i}>
                      {entry.summary}
                      <small>
                        {entry.deadline ? "Deadline · " : ""}
                        {new Date(entry.timestamp * 1000).toLocaleString()}
                      </small>
                    </li>
                  ))}
                </ol>
                {list.total > 20 && !preview && (
                  <div className={styles.line}>
                    <button
                      disabled={working || !list.page}
                      onClick={() => void load(scope, list.page - 1)}
                    >
                      Previous
                    </button>
                    Page {list.page + 1}
                    <button
                      disabled={working || (list.page + 1) * 20 >= list.total}
                      onClick={() => void load(scope, list.page + 1)}
                    >
                      Next
                    </button>
                  </div>
                )}
                {preview ? (
                  <div className={styles.warning}>
                    <strong>
                      Clear {preview.count}{" "}
                      {preview.count === 1 ? "record" : "records"}
                      {preview.count > 20 ? " across all pages" : ""}?
                    </strong>
                    <p>
                      {labels[scope]} only.{" "}
                      {scope === "references"
                        ? "Selections and draft dates will be forgotten. "
                        : ""}
                      Active work and permissions stay. Clearing is permanent.
                    </p>
                    <small>
                      Expires{" "}
                      {new Date(preview.expires_at * 1000).toLocaleTimeString()}
                    </small>
                    <div className={styles.choices}>
                      <button
                        disabled={working}
                        onClick={() => void decide("cancel")}
                      >
                        Cancel
                      </button>
                      <button
                        disabled={working}
                        className={styles.primary}
                        onClick={() => void decide("confirm")}
                      >
                        Confirm clear
                      </button>
                    </div>
                  </div>
                ) : (
                  <button
                    disabled={working}
                    onClick={() => void load(scope, 0, true)}
                    className={styles.primary}
                  >
                    Preview clear
                  </button>
                )}
              </>
            )}
          </>
        )}
      </dialog>
    </>
  );
}
