import { getToken } from "../auth-client";
import type { ApiError } from "./types";

const BASE = "/backend";
const TIMEOUT_MS = 15000;

export class ApiClientError extends Error {
  readonly code: string;
  readonly requestId: string;
  readonly retryable: boolean;
  readonly status: number;
  constructor(status: number, err: ApiError) {
    super(err.message || "request failed");
    this.name = "ApiClientError";
    this.status = status;
    this.code = err.code || "unknown";
    this.requestId = err.request_id || "";
    this.retryable = Boolean(err.retryable);
  }
}

function sleep(ms: number) {
  return new Promise((r) => setTimeout(r, ms));
}

async function rawFetch(path: string, init: RequestInit): Promise<Response> {
  const token = await getToken();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  return fetch(`${BASE}${path}`, { ...init, headers, signal: AbortSignal.timeout(TIMEOUT_MS) });
}

async function request<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  let attempt = 0;
  for (;;) {
    try {
      const res = await rawFetch(path, init);
      if (!res.ok) {
        let err: ApiError = { code: "unknown", message: res.statusText, request_id: "", retryable: false };
        try {
          const j = await res.json();
          err = (j?.error as ApiError) ?? err;
        } catch {
          /* keep default */
        }
        throw new ApiClientError(res.status, err);
      }
      if (res.status === 204) return undefined as T;
      return (await res.json()) as T;
    } catch (e) {
      const retriable =
        retry &&
        (e instanceof ApiClientError
          ? e.retryable && e.status >= 500
          : e instanceof Error && (e.name === "TimeoutError" || e.name === "AbortError"));
      if (!retriable || attempt >= 2) {
        if (e instanceof ApiClientError) throw e;
        throw new ApiClientError(0, { code: "network", message: (e as Error).message, request_id: "", retryable: true });
      }
      await sleep(300 * 2 ** attempt + Math.random() * 200);
      attempt += 1;
    }
  }
}

export function newIdempotencyKey(): string {
  return crypto.randomUUID();
}

export const api = {
  get: <T>(p: string) => request<T>(p),
  post: <T>(p: string, body?: unknown, idempotencyKey?: string) =>
    request<T>(p, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(idempotencyKey ? { "Idempotency-Key": idempotencyKey } : {}),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    }),
};