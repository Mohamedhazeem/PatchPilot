import { getToken } from "./auth-client";

export interface RunEvent {
  id: string;
  event: string;
  data: unknown;
}

export function openRunEvents(runId: string, onEvent: (e: RunEvent) => void, onStatus?: (live: boolean) => void): () => void {
  let stopped = false;
  let lastId = "";
  let failures = 0;

  async function connect() {
    const token = await getToken();
    const res = await fetch(`/backend/v1/runs/${runId}/events`, {
      headers: { ...(lastId ? { "Last-Event-ID": lastId } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    });
    if (!res.body) throw new Error("no stream");
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const parts = buf.split("\n\n");
      buf = parts.pop() || "";
      for (const p of parts) {
        let id = "", event = "message", data = "";
        for (const l of p.split("\n")) {
          if (l.startsWith("id:")) id = l.slice(3).trim();
          else if (l.startsWith("event:")) event = l.slice(6).trim();
          else if (l.startsWith("data:")) data += l.slice(5).trim();
        }
        if (id) lastId = id;
        if (data) {
          try {
            onEvent({ id: lastId, event, data: JSON.parse(data) });
          } catch {
            /* ignore malformed frame */
          }
        }
      }
    }
  }

  async function loop() {
    for (;;) {
      if (stopped) return;
      try {
        await connect();
        failures = 0;
        onStatus?.(true);
      } catch {
        failures += 1;
        onStatus?.(false);
      }
      if (stopped) return;
      await new Promise((r) => setTimeout(r, Math.min(2000 * failures, 5000)));
    }
  }
  loop();
  return () => {
    stopped = true;
  };
}