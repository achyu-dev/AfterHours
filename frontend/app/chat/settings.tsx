import { RotateCw, SlidersHorizontal, X } from "lucide-react";
import { useRef } from "react";
import type { Settings } from "./contracts";
import styles from "./chat.module.css";

export function Profile({
  settings,
  busy,
  reload,
  problem,
}: {
  settings: Settings;
  busy: boolean;
  reload: () => void;
  problem: string;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const p = settings.values;
  const rows = [
    ["Location", p.city],
    ["Time zone", p.timezone],
    ["Interests", p.interests.join(", ")],
    ["Entertainment", p.modes.join(" · ")],
    ["Days", p.days.join(" · ")],
    ["Hours", `${p.start} to ${p.end}${p.end < p.start ? " next day" : ""}`],
    ["Gap", `${p.gap_minutes} minutes`],
    [
      "Events",
      p.event_topics.join(", ") +
        (p.free_events_only ? " · Free only" : " · Any price"),
    ],
    ["Spoilers", p.avoid_spoilers ? "Avoid" : "Allowed"],
    ["Prefer local", p.prefer_local ? "Yes" : "No"],
    ["Prefer unwatched", p.prefer_unwatched ? "Yes" : "No"],
    ["Permissions", "Ask before changes. Only application grants apply."],
  ];
  return (
    <>
      <button
        className={styles.settingsButton}
        onClick={() => dialog.current?.showModal()}
      >
        <SlidersHorizontal size={16} aria-hidden /> Settings
        {settings.warnings.length > 0 && " · Check profile"}
      </button>
      <dialog
        className={styles.settings}
        ref={dialog}
        aria-labelledby="settings-title"
      >
        <div className={styles.line}>
          <h2 id="settings-title">Your preferences</h2>
          <button
            aria-label="Close settings"
            onClick={() => dialog.current?.close()}
          >
            <X size={20} />
          </button>
        </div>
        <p>
          {settings.source} · {settings.status}
        </p>
        <div role="status">
          {problem && <p>{problem}</p>}
          {settings.warnings.map((w) => (
            <p className={styles.warning} key={w}>
              {w}
            </p>
          ))}
        </div>
        <dl>
          {rows.map(([name, value]) => (
            <div key={name}>
              <dt>{name}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
        <button className={styles.primary} disabled={busy} onClick={reload}>
          <RotateCw size={15} aria-hidden />{" "}
          {busy ? "Checking…" : "Reload profile"}
        </button>
      </dialog>
    </>
  );
}
