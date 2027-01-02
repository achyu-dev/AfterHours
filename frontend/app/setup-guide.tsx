"use client";

import { BookOpen, X } from "lucide-react";
import { usePathname } from "next/navigation";
import { useRef } from "react";

export default function SetupGuide() {
  const guide = useRef<HTMLDialogElement>(null);
  const pathname = usePathname();
  const chat = pathname === "/chat";
  const demo = pathname === "/demo" || chat;

  return (
    <>
      <button
        type="button"
        className="guide"
        onClick={() => guide.current?.showModal()}
      >
        <BookOpen size={17} aria-hidden="true" /> Setup guide
      </button>
      <dialog ref={guide} aria-labelledby="guide-title">
        <form
          method="dialog"
          className="flex items-center justify-between gap-2"
        >
          <h2
            id="guide-title"
            className="text-2xl font-semibold tracking-tight"
          >
            Connect the local API
          </h2>
          <button type="submit" aria-label="Close setup guide" className="p-2">
            <X size={20} aria-hidden="true" />
          </button>
        </form>
        <ol className="mt-5 list-decimal space-y-5 pl-5">
          <li>
            In a separate terminal, open the project folder and install the
            locked Python dependencies.
            <code>uv sync --locked</code>
          </li>
          <li>
            {demo
              ? "Stop any other API on port 8000 and start the demo."
              : "Start the API and keep this terminal running."}
            <code>
              uv run --frozen uvicorn backend.{demo ? "demo" : "main"}:app
              --host 127.0.0.1 --port 8000 --no-server-header
              {demo && " --no-proxy-headers --no-access-log"}
            </code>
          </li>
          <li>
            {demo
              ? `Reload http://127.0.0.1:3000${pathname} to open the local session.`
              : "Close this guide and use the refresh button to check the connection again."}
          </li>
        </ol>
        <p className="mt-6 border-t border-white/15 pt-4 text-sm">
          {chat
            ? "The demo uses fictional preferences. Open History to review activity. The README covers optional local models and private profiles."
            : demo
              ? "Only the demo clock format can change. The screening is fictional."
              : "This check only confirms that the local API is running. No account or AI model is required."}
        </p>
        <section aria-label="Credits" className="mt-5 text-sm">
          <h3 className="mb-2 font-semibold">Movie credits</h3>
          <a
            href="https://www.themoviedb.org/"
            rel="noreferrer"
            target="_blank"
          >
            <span
              role="img"
              aria-label="TMDB"
              className="block h-4 w-20 bg-contain bg-left bg-no-repeat"
              style={{ backgroundImage: "url(/tmdb.svg)" }}
            />
          </a>
          <p>
            This product uses the TMDB API but is not endorsed or certified by
            TMDB.
          </p>
        </section>
      </dialog>
    </>
  );
}
