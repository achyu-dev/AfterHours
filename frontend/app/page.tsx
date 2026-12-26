"use client";

import { ArrowRight, RefreshCw } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

const dateFormat = new Intl.DateTimeFormat("en-US", {
  weekday: "long",
  month: "long",
  day: "numeric",
});
const timeFormat = new Intl.DateTimeFormat("en-US", {
  hour: "numeric",
  minute: "2-digit",
});

function Welcome() {
  const [today, setToday] = useState<Date | null>(null);

  useEffect(() => {
    // Use the browser's time zone even when the server runs elsewhere.
    const tick = () => setToday(new Date());
    const timeout = window.setTimeout(tick, 0);
    const timer = window.setInterval(tick, 10_000);
    return () => {
      window.clearTimeout(timeout);
      window.clearInterval(timer);
    };
  }, []);

  const hour = today?.getHours() ?? 0;
  const greeting =
    hour < 5 || hour >= 18 ? "evening" : hour < 12 ? "morning" : "afternoon";
  return (
    <div
      className="welcome"
      style={{ visibility: today ? "visible" : "hidden" }}
    >
      <p className="date-line">
        {today && dateFormat.format(today)}
        <span aria-hidden="true">·</span>
        {today && timeFormat.format(today)}
      </p>
      <h1>
        Good <em>{greeting}.</em>
      </h1>
    </div>
  );
}

const labels = {
  checking: "Checking local API",
  offline: "Local API offline",
  connected: "Local API connected",
};

function Connection() {
  const [status, setStatus] = useState<keyof typeof labels>("checking");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const signal = AbortSignal.any([
      controller.signal,
      AbortSignal.timeout(6000),
    ]);
    async function check() {
      let online = false;
      try {
        const result = await fetch("/api/health", {
          cache: "no-store",
          signal,
        });
        online = result.status === 204;
      } catch {
        // Both a disconnected browser and a timeout can be retried.
      }
      if (!controller.signal.aborted)
        setStatus(online ? "connected" : "offline");
    }
    void check();
    return () => controller.abort();
  }, [attempt]);

  const checking = status === "checking";
  const offline = status === "offline";
  return (
    <div className="flex flex-col items-center">
      <div className="connection" data-state={status}>
        <span role="status" className="flex items-center gap-3">
          <span className="indicator" aria-hidden="true" />
          {labels[status]}
        </span>
        <button
          type="button"
          aria-label={offline ? "Retry connection" : "Check connection again"}
          aria-disabled={checking}
          onClick={() => {
            if (checking) return;
            setStatus("checking");
            setAttempt((count) => count + 1);
          }}
        >
          <RefreshCw
            className={checking ? "motion-safe:animate-spin" : ""}
            size={16}
            aria-hidden="true"
          />
          {offline && "Retry"}
        </button>
      </div>
    </div>
  );
}

export default function Home() {
  return (
    <main>
      <Welcome />
      <Connection />
      <Link className="guide mx-auto mt-5 w-fit" href="/chat">
        Open assistant <ArrowRight size={16} aria-hidden />
      </Link>
    </main>
  );
}
