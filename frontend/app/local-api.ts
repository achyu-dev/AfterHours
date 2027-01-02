export async function send(
  path:
    | "session"
    | "preview"
    | "decision"
    | "workspace"
    | "reload"
    | "turn"
    | "history"
    | "history/preview"
    | "history/decision",
  data: object,
  signal?: AbortSignal,
): Promise<unknown> {
  const response = await fetch(`http://127.0.0.1:8000/local/${path}`, {
    method: "POST",
    credentials: "include",
    redirect: "error",
    headers: { "Content-Type": "application/json", "X-AfterHours": "demo" },
    body: JSON.stringify(data),
    signal: signal ?? AbortSignal.timeout(path === "turn" ? 15000 : 5000),
  });
  if (!response.ok) throw new LocalError(response.status);
  return response.json();
}

export class LocalError extends Error {
  constructor(readonly status: number) {
    super("Check the local session");
  }
}
