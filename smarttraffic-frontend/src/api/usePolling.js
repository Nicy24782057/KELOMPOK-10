import { useEffect, useState } from 'react';
import { request } from './client.js';

export function usePolling(path, interval, onDenied) {
  const [result, setResult] = useState(null);
  useEffect(() => {
    if (!path) return;
    let stopped = false;
    let denied = false;
    let timer;
    let controller;
    let failures = 0;
    async function poll() {
      if (stopped || denied || document.hidden || controller) return;
      const active = new AbortController();
      controller = active;
      const started = performance.now();
      try {
        const data = await request(path, { signal: active.signal });
        if (active.signal.aborted) return;
        failures = 0;
        setResult({ path, data, started, error: null });
      } catch (error) {
        if (active.signal.aborted) return;
        failures += 1;
        setResult({ path, data: null, started, error });
        if (onDenied && [401, 403].includes(error.status)) {
          denied = true;
          onDenied();
        }
      } finally {
        controller = null;
        if (!stopped && !denied && !document.hidden) {
          timer = setTimeout(poll, Math.min(60000, interval * 2 ** Math.min(failures, 4)));
        }
      }
    }
    function onVisibility() {
      clearTimeout(timer);
      if (!document.hidden) void poll();
    }
    document.addEventListener('visibilitychange', onVisibility);
    void poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
      controller?.abort();
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, [path, interval, onDenied]);
  return result?.path === path ? result : null;
}
