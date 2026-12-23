const healthUrl = "http://127.0.0.1:8000/health";

// Only relay liveness. Never forward browser headers or expose upstream errors.
export async function GET() {
  try {
    const response = await fetch(healthUrl, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(3000),
    });
    if (response.ok) {
      const data: unknown = await response.json();
      if (
        data &&
        typeof data === "object" &&
        "status" in data &&
        data.status === "ok"
      ) {
        return new Response(null, { status: 204 });
      }
    }
  } catch {
    // Refused, timed out and malformed responses share the same public state.
  }
  return new Response(null, { status: 503 });
}
