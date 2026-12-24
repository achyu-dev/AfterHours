import { expect, test, vi } from "vitest";
import { GET } from "../../frontend/app/api/health/route";

test.each([
  ["invalid JSON", "diagnostic text"],
  ["a non-healthy status", '{"status":"starting","detail":"internal"}'],
])(
  "a successful HTTP response with %s stays unavailable and private",
  async (_, body) => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(body));

    const response = await GET();

    expect(response.status).toBe(503);
    expect(await response.text()).toBe("");
  },
);
