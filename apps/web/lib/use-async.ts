"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiClientError } from "./api/client";

export interface AsyncState<T> {
  data: T | null;
  loading: boolean;
  error: ApiClientError | null;
  requestId: string | null;
}

export function useAsync<T>(fn: () => Promise<T>, deps: unknown[] = []): AsyncState<T> & { reload: () => void } {
  const [state, setState] = useState<AsyncState<T>>({ data: null, loading: true, error: null, requestId: null });
  const mounted = useRef(true);
  const fnRef = useRef(fn);

  useEffect(() => {
    fnRef.current = fn;
  }, [fn]);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const run = useCallback(() => {
    fnRef
      .current()
      .then((data) => {
        if (mounted.current) setState({ data, loading: false, error: null, requestId: null });
      })
      .catch((e: unknown) => {
        if (!mounted.current) return;
        const err =
          e instanceof ApiClientError
            ? e
            : new ApiClientError(0, { code: "network", message: (e as Error).message ?? "error", request_id: "", retryable: true });
        setState({ data: null, loading: false, error: err, requestId: err.requestId || null });
      });
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setState((s) => ({ ...s, loading: true, error: null }));
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return { ...state, reload: run };
}