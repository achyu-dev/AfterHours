import type { Metadata } from "next";
import type { ReactNode } from "react";
import SetupGuide from "./setup-guide";
import "@fontsource-variable/dm-sans";
import "@fontsource/instrument-serif/latin-400.css";
import "@fontsource/instrument-serif/latin-400-italic.css";
import "./globals.css";

const productName = "AfterHours";

export const metadata: Metadata = { title: productName };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="flex items-center justify-between gap-4">
          <div className="flex min-w-0 items-center gap-2.5">
            <span className="mark shrink-0" aria-hidden="true" />
            <span className="truncate text-xl font-semibold tracking-tight">
              {productName}
            </span>
          </div>
          <SetupGuide />
        </header>
        {children}
      </body>
    </html>
  );
}
