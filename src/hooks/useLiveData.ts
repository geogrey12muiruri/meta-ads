"use client";

import { useEffect, useState } from "react";
import type { WithSource } from "@/lib/data/live";

/**
 * Render `initial` (demo data) immediately, then swap in the backend result
 * once it resolves. `fetcher` must be referentially stable (module function
 * or useCallback) to avoid refetch loops.
 */
export function useLiveData<T>(fetcher: () => Promise<WithSource<T>>, initial: T): WithSource<T> {
  const [state, setState] = useState<WithSource<T>>({ data: initial, live: false });

  useEffect(() => {
    let cancelled = false;
    fetcher().then((result) => {
      if (!cancelled) setState(result);
    });
    return () => {
      cancelled = true;
    };
  }, [fetcher]);

  return state;
}
