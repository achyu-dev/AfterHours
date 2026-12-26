"use client";

import { ArrowUp, CalendarDays, Compass, Timer, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { LocalError, send } from "../local-api";
import {
  isConversation,
  isSettings,
  isWorkspace,
  type Conversation,
  type Intent,
  type Reply,
  type Settings,
} from "./contracts";
import { Activity } from "./history";
import { Profile } from "./settings";
import styles from "./chat.module.css";

function Countdown({ until }: { until: number }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const tick = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(tick);
  }, []);
  const left = Math.max(0, Math.ceil(until - now / 1000));
  return (
    <span role="timer">
      {left
        ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")} left`
        : "Time’s up"}
    </span>
  );
}

type Exchange = { question: string; reply: Reply; id: number };

export default function Chat() {
  const [session, setSession] = useState<Conversation>();
  const [settings, setSettings] = useState<Settings>();
  const [model, setModel] = useState(false);
  const [demo, setDemo] = useState(false);
  const [history, setHistory] = useState<Exchange[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [timer, setTimer] = useState(false);
  const log = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const counter = useRef(0);
  const updates = useRef<BroadcastChannel | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    void send(
      "workspace",
      {},
      AbortSignal.any([controller.signal, AbortSignal.timeout(6000)]),
    )
      .then((data) => {
        if (controller.signal.aborted) return;
        if (!isWorkspace(data)) throw new Error("Invalid workspace");
        setSession(data.conversation);
        setSettings(data.settings);
        setDemo(data.demo);
        setModel(data.model_enabled);
      })
      .catch(() => {
        if (!controller.signal.aborted)
          setProblem(
            "Start the local assistant API from the setup guide, then reload.",
          );
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [history]);

  useEffect(() => {
    const channel = new BroadcastChannel("afterhours-history");
    updates.current = channel;
    channel.onmessage = ({ data }) => {
      if (data === (demo ? "demo" : "live")) location.reload();
    };
    return () => channel.close();
  }, [demo]);

  async function refreshAfterClear() {
    setHistory([]);
    updates.current?.postMessage(demo ? "demo" : "live");
    try {
      const data = await send("workspace", {});
      if (!isWorkspace(data)) throw new Error("Invalid workspace");
      setSession(data.conversation);
    } catch {
      setProblem("Reload to check the current session.");
    }
  }

  async function reload() {
    setBusy(true);
    try {
      const data = await send("reload", {});
      if (!isSettings(data)) throw new Error("Invalid profile");
      setSettings(data);
    } catch {
      setProblem("Reload failed. Reopen the session to check your settings.");
    } finally {
      setBusy(false);
    }
  }

  async function submit(intent: Intent, question: string) {
    if (!session || busy || problem) return;
    setBusy(true);
    setTimer(false);
    if (intent.kind === "text") setDraft("");
    try {
      const next = await send("turn", { revision: session.revision, intent });
      if (!isConversation(next) || !next.reply) throw new Error("Invalid turn");
      setSession(next);
      const entry = { question, reply: next.reply, id: ++counter.current };
      setHistory((old) => [...old.slice(-11), entry]);
    } catch (error) {
      const reason =
        error instanceof LocalError && error.status === 409
          ? "The preview or session changed. Reload to review the latest state."
          : "I couldn’t verify that request. Reload to check the saved state.";
      setProblem(reason);
    } finally {
      setBusy(false);
      input.current?.focus();
    }
  }

  const pending = session?.pending;
  const selected = session?.selected;
  return (
    <main className={styles.chat}>
      <section className={styles.panel} aria-label="Offline assistant">
        <div className={`${styles.line} ${styles.header}`}>
          <span className={styles.label}>
            <span className={styles.dot} />{" "}
            {model ? "Local model enabled" : "Limited offline parser"}
          </span>
          {session && <Activity busy={busy} refreshed={refreshAfterClear} />}
          {settings && (
            <Profile
              settings={settings}
              busy={busy}
              reload={() => void reload()}
              problem={problem}
            />
          )}
        </div>
        <div
          className={styles.log}
          role="log"
          aria-label="Conversation"
          ref={log}
        >
          {!history.length && (
            <div className={styles.intro}>
              <h1>
                What sounds <em>good?</em>
              </h1>
              <p>
                {session
                  ? model
                    ? "Try “What could I do this evening?” Unmatched phrases go to your local model. Keep secrets out of chat."
                    : "Explore fictional ideas, pick one and try a different day."
                  : problem
                    ? "Assistant offline"
                    : "Opening your local session…"}
              </p>
            </div>
          )}
          {history.map(({ question, reply, id }, index) => (
            <div className={styles.exchange} key={id}>
              <p className={styles.question}>{question}</p>
              <div className={styles.answer}>
                <div className={styles.meta}>
                  {reply.status === "pending"
                    ? "Pending approval"
                    : reply.status}{" "}
                  · {reply.intent}
                </div>
                <p>{reply.message}</p>
                {reply.items.length > 0 && (
                  <div className={styles.results}>
                    {reply.items.map((item, i) => (
                      <button
                        key={item.item_id}
                        disabled={
                          busy || index !== history.length - 1 || !!problem
                        }
                        onClick={() =>
                          void submit(
                            { kind: "select", item_id: item.item_id },
                            item.label,
                          )
                        }
                      >
                        <span>{i + 1}</span>
                        {item.label}
                        <small>{item.category}</small>
                      </button>
                    ))}
                  </div>
                )}
                <small>
                  Checked {reply.source} · {reply.change}
                </small>
              </div>
            </div>
          ))}
        </div>

        {problem ? (
          <div role="alert" className={styles.warning}>
            Failed · {problem}{" "}
            <button onClick={() => location.reload()}>Reload</button>
          </div>
        ) : (
          session && (
            <div className={styles.tools}>
              {session.timer_until && (
                <div className={styles.line}>
                  <Countdown until={session.timer_until} />
                  <button
                    disabled={busy}
                    onClick={() =>
                      void submit({ kind: "stop_timer" }, "Stop timer")
                    }
                  >
                    Stop timer
                  </button>
                </div>
              )}
              {pending ? (
                <div className={styles.approval}>
                  <p>
                    {pending.minutes
                      ? `Set session timer to ${pending.minutes} min?`
                      : "Stop the session timer?"}
                  </p>
                  <small>
                    Local countdown only · Expires{" "}
                    {new Date(pending.expires_at * 1000).toLocaleTimeString()}
                  </small>
                  <div className={styles.choices}>
                    <button
                      disabled={busy}
                      onClick={() => void submit({ kind: "cancel" }, "Cancel")}
                    >
                      Cancel
                    </button>
                    <button
                      disabled={busy}
                      className={styles.primary}
                      onClick={() =>
                        void submit(
                          { kind: "confirm", preview: pending },
                          "Confirm timer",
                        )
                      }
                    >
                      Confirm timer
                    </button>
                  </div>
                </div>
              ) : timer ? (
                <form
                  className={styles.choices}
                  onSubmit={(e) => {
                    e.preventDefault();
                    const minutes = Number(
                      new FormData(e.currentTarget).get("minutes"),
                    );
                    void submit(
                      { kind: "timer", minutes },
                      `Timer for ${minutes} minutes`,
                    );
                  }}
                >
                  <label>
                    Minutes{" "}
                    <input
                      name="minutes"
                      type="number"
                      min={1}
                      max={30}
                      defaultValue={5}
                      required
                    />
                  </label>
                  <button type="submit">Preview timer</button>
                  <button
                    type="button"
                    aria-label="Close timer"
                    onClick={() => setTimer(false)}
                  >
                    <X size={15} />
                  </button>
                </form>
              ) : selected ? (
                <>
                  <small>
                    Selected · {selected.label}
                    {session.day && ` · Draft ${session.day}`}
                  </small>
                  <div className={styles.choices}>
                    <button
                      disabled={busy}
                      onClick={() =>
                        void submit(
                          { kind: "date", day: "tomorrow" },
                          "Tomorrow",
                        )
                      }
                    >
                      Tomorrow
                    </button>
                    <button
                      disabled={busy}
                      onClick={() =>
                        void submit({ kind: "date", day: "friday" }, "Friday")
                      }
                    >
                      Friday
                    </button>
                    <button
                      disabled={busy}
                      onClick={() => void submit({ kind: "cancel" }, "Cancel")}
                    >
                      Cancel
                    </button>
                  </div>
                </>
              ) : (
                <div className={styles.choices}>
                  <button
                    disabled={busy}
                    onClick={() =>
                      void submit({ kind: "suggest" }, "Show ideas")
                    }
                  >
                    <Compass size={17} aria-hidden />
                    Show ideas
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => void submit({ kind: "plans" }, "Show plans")}
                  >
                    <CalendarDays size={17} aria-hidden />
                    Sample plan
                  </button>
                  {demo && (
                    <button disabled={busy} onClick={() => setTimer(true)}>
                      <Timer size={17} aria-hidden />
                      Timer
                    </button>
                  )}
                </div>
              )}
              <form
                className={styles.composer}
                onSubmit={(e) => {
                  e.preventDefault();
                  if (draft.trim())
                    void submit(
                      { kind: "text", text: draft.trim() },
                      draft.trim(),
                    );
                }}
              >
                <input
                  ref={input}
                  aria-label="Message"
                  maxLength={500}
                  autoComplete="off"
                  placeholder="Try “show ideas”"
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                />
                <button
                  className={styles.primary}
                  aria-label="Send message"
                  disabled={busy || !draft.trim()}
                >
                  <ArrowUp size={21} aria-hidden />
                </button>
              </form>
            </div>
          )
        )}
      </section>
    </main>
  );
}
