import type { NextConfig } from "next";

const config: NextConfig = {
  devIndicators: false,
  poweredByHeader: false,
  headers() {
    return Promise.resolve([
      {
        source: "/:page(demo|chat)",
        headers: [
          { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
        ],
      },
    ]);
  },
  // Keep project instructions in the root AGENTS.md. Do not rewrite them on startup.
  agentRules: false,
  experimental: { agentUpgrade: false },
};

export default config;
