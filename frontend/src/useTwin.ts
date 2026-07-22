import { useEffect, useRef, useState } from "react";
import { api, type Tanker, type CorridorRisk, type PricePoint } from "./api";

export interface TwinState {
  corridors: CorridorRisk[];
  tankers: Tanker[];
  prices: PricePoint[];
  connected: boolean;
}

/**
 * Live twin feed. Prefers the WebSocket (/ws/twin); if it drops or never opens,
 * falls back to polling /api/twin + /api/corridors so the UI is never blank.
 */
export function useTwin(): TwinState {
  const [state, setState] = useState<TwinState>({ corridors: [], tankers: [], prices: [], connected: false });
  const wsRef = useRef<WebSocket | null>(null);
  const pollRef = useRef<number | null>(null);

  useEffect(() => {
    let closed = false;

    async function poll() {
      try {
        const [twin, corridors, prices] = await Promise.all([api.twin(), api.corridors(), api.prices()]);
        if (!closed)
          setState((s) => ({ ...s, corridors, tankers: twin.tankers, prices, connected: s.connected }));
      } catch {
        /* keep last */
      }
    }

    function startPolling() {
      if (pollRef.current == null) {
        poll();
        pollRef.current = window.setInterval(poll, 15000);
      }
    }

    function connect() {
      try {
        const proto = location.protocol === "https:" ? "wss" : "ws";
        const ws = new WebSocket(`${proto}://${location.host}/ws/twin`);
        wsRef.current = ws;
        ws.onopen = () => setState((s) => ({ ...s, connected: true }));
        ws.onmessage = (ev) => {
          const d = JSON.parse(ev.data);
          if (d.type === "twin")
            setState({ corridors: d.corridors, tankers: d.tankers, prices: d.prices, connected: true });
        };
        ws.onclose = () => {
          setState((s) => ({ ...s, connected: false }));
          if (!closed) startPolling();
        };
        ws.onerror = () => ws.close();
      } catch {
        startPolling();
      }
    }

    connect();
    const guard = window.setTimeout(() => { if (!wsRef.current || wsRef.current.readyState !== 1) startPolling(); }, 3000);

    return () => {
      closed = true;
      window.clearTimeout(guard);
      if (pollRef.current) window.clearInterval(pollRef.current);
      wsRef.current?.close();
    };
  }, []);

  return state;
}
