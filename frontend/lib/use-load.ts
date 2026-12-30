"use client";

import { useCallback, useEffect, useState } from "react";
import { send } from "./api";

/** Loads data when the page opens. `load` must keep the same identity between renders. */
export function useLoad<T>(load: () => Promise<{ data?: T; error?: unknown }>) {
  const [state, setState] = useState<{ data?: T; error: string | null }>({ error: null });

  const reload = useCallback(async () => {
    const result = await send(load());
    setState((old) => (result.error ? { data: old.data, error: result.error } : result));
  }, [load]);

  useEffect(() => {
    let current = true;
    send(load()).then((result) => {
      if (current) setState(result);
    });
    return () => {
      current = false;
    };
  }, [load]);

  return { ...state, reload };
}
