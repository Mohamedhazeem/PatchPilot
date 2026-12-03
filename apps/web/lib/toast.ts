"use client";
import { toast } from "sonner";
import { ApiClientError } from "./api/client";

export function toastError(e: unknown, fallback = "Something went wrong") {
  if (e instanceof ApiClientError) {
    const rid = e.requestId ? ` · ref ${e.requestId.slice(0, 8)}` : "";
    toast.error(e.message || fallback, { description: `${e.code}${rid}` });
    return;
  }
  toast.error(fallback, { description: (e as Error)?.message });
}

export { toast };