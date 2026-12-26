"use client";

import { ArrowRight, Clock3, Film, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import styles from "./demo.module.css";

type Format = "12h" | "24h";
type Setting = { format: Format; revision: number };
type Snapshot = {
  setting: Setting;
  movie: {
    result: {
      title: string;
      runtime_minutes: number;
      source: { attribution: string; observed_at: string };
    };
    freshness: "fresh" | "stale";
    age_seconds: number;
  };
};
type Preview = {
  action: "set_clock_format";
  target: "demo.clock";
  revision: number;
  proposed: Format;
  previous: Format;
  expires_at: number;
  idempotency_key: string;
};

const sample = { "12h": "9:30 PM", "24h": "21:30" };
const labels = { "12h": "12-hour", "24h": "24-hour" };

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isSetting(value: unknown): value is Setting {
  return (
    isObject(value) &&
    (value.format === "12h" || value.format === "24h") &&
    Number.isSafeInteger(value.revision)
  );
}

function isSnapshot(value: unknown): value is Snapshot {
  if (!isObject(value) || !isSetting(value.setting) || !isObject(value.movie))
    return false;
  const { result, age_seconds, freshness } = value.movie;
  return (
    isObject(result) &&
    typeof result.title === "string" &&
    Number.isSafeInteger(result.runtime_minutes) &&
    isObject(result.source) &&
    typeof result.source.attribution === "string" &&
    typeof result.source.observed_at === "string" &&
    Number.isSafeInteger(age_seconds) &&
    (freshness === "fresh" || freshness === "stale")
  );
}

function isPreview(value: unknown, current: Setting): value is Preview {
  return (
    isObject(value) &&
    value.action === "set_clock_format" &&
    value.target === "demo.clock" &&
    value.previous === current.format &&
    value.revision === current.revision &&
    value.proposed === (current.format === "12h" ? "24h" : "12h") &&
    Number.isSafeInteger(value.expires_at) &&
    typeof value.idempotency_key === "string"
  );
}

async function send(
  path: "session" | "preview" | "decision",
  data: object,
  signal?: AbortSignal,
): Promise<unknown> {
  const response = await fetch(`http://127.0.0.1:8000/local/${path}`, {
    method: "POST",
    credentials: "include",
    redirect: "error",
    headers: { "Content-Type": "application/json", "X-AfterHours": "demo" },
    body: JSON.stringify(data),
    signal: signal ?? AbortSignal.timeout(5000),
  });
  if (!response.ok) throw new Error("Check the local session");
  return response.json();
}

export default function Demo() {
  const [snapshot, setSnapshot] = useState<Snapshot>();
  const [preview, setPreview] = useState<Preview>();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("Opening the local demo…");
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    void send(
      "session",
      {},
      AbortSignal.any([controller.signal, AbortSignal.timeout(5000)]),
    )
      .then((result) => {
        if (!controller.signal.aborted) {
          if (!isSnapshot(result)) throw new Error("Invalid snapshot");
          setSnapshot(result);
          setMessage("");
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setMessage(
            "Start the demo API on port 8000 and open this page using 127.0.0.1.",
          );
          setFailed(true);
        }
      });
    return () => controller.abort();
  }, []);

  async function submit(step: "preview" | "confirm" | "cancel") {
    if (!snapshot || busy || failed) return;
    setBusy(true);
    setMessage("");
    try {
      if (step === "preview") {
        const { format, revision } = snapshot.setting;
        const next = await send("preview", {
          action: "set_clock_format",
          target: "demo.clock",
          revision,
          proposed: format === "12h" ? "24h" : "12h",
        });
        if (!isPreview(next, snapshot.setting)) throw new Error("Review again");
        setPreview(next);
      } else if (preview) {
        const setting = await send("decision", {
          preview,
          choice: step,
        });
        const confirmed = step === "confirm";
        if (
          !isSetting(setting) ||
          setting.format !==
            (confirmed ? preview.proposed : preview.previous) ||
          setting.revision !== preview.revision + Number(confirmed)
        )
          throw new Error("Check result");
        setSnapshot({ ...snapshot, setting });
        setPreview(undefined);
        setMessage(
          step === "confirm"
            ? "Saved on this device."
            : "Cancelled. Clock unchanged.",
        );
      }
    } catch {
      setFailed(true);
      setPreview(undefined);
      setMessage(
        "Could not verify this change. Reload to check the saved format before trying again.",
      );
    } finally {
      setBusy(false);
    }
  }

  const movie = snapshot?.movie;
  return (
    <main className={styles.demo}>
      <section className={styles.panel} aria-labelledby="demo-title">
        <p className={styles.eyebrow}>
          <ShieldCheck size={16} aria-hidden /> Local demo
        </p>
        <h1 id="demo-title">Your evening clock</h1>
        {snapshot && movie && (
          <>
            <div className={styles.showing}>
              <p className={styles.eyebrow}>
                <Film size={15} aria-hidden /> Fictional screening
              </p>
              <h2>{movie.result.title}</h2>
              <p className={styles.time}>{sample[snapshot.setting.format]}</p>
              <p>
                {movie.result.runtime_minutes} min ·{" "}
                {labels[snapshot.setting.format]} clock
              </p>
            </div>
            <p className={styles.source}>
              {movie.result.source.attribution} · {movie.freshness} at load (
              {movie.age_seconds}s old)
            </p>
            {preview ? (
              <section aria-labelledby="review-title" className={styles.review}>
                <h2 id="review-title">Change the demo clock?</h2>
                <div className={styles.change}>
                  <span>
                    {labels[preview.previous]} · {sample[preview.previous]}
                  </span>
                  <ArrowRight size={16} aria-label="to" />
                  <span>
                    {labels[preview.proposed]} · {sample[preview.proposed]}
                  </span>
                </div>
                <p>
                  Only the display format changes. No plan or notification will
                  be created.
                </p>
                <p>
                  Revision {preview.revision} · Expires at{" "}
                  {new Date(preview.expires_at * 1000).toLocaleTimeString()}
                </p>
                <div className={styles.actions}>
                  <button disabled={busy} onClick={() => void submit("cancel")}>
                    Cancel
                  </button>
                  <button
                    className={styles.primary}
                    disabled={busy}
                    onClick={() => void submit("confirm")}
                  >
                    Confirm change
                  </button>
                </div>
              </section>
            ) : (
              !failed && (
                <button
                  className={styles.primary}
                  disabled={busy}
                  onClick={() => void submit("preview")}
                >
                  <Clock3 size={17} aria-hidden /> Preview format change
                </button>
              )
            )}
          </>
        )}
        <p role="status">{busy ? "Checking…" : message}</p>
        {failed && (
          <button onClick={() => location.reload()}>Reload demo</button>
        )}
      </section>
    </main>
  );
}
