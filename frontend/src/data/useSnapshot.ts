import { useEffect, useState } from 'react';
import type { Dashboard, ZoneBoundaries } from './types';

export const snapshotPath = `${import.meta.env.BASE_URL}data/dashboard.json`;
const boundariesPath = `${import.meta.env.BASE_URL}data/taxi-zones.geojson`;

async function fetchJson<T>(url: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json() as Promise<T>;
}

export function useSnapshot() {
  const [snapshot, setSnapshot] = useState<Dashboard>();
  const [boundaries, setBoundaries] = useState<ZoneBoundaries>();
  const [state, setState] = useState<'loading' | 'ready' | 'unavailable'>('loading');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      setState('loading');
      try {
        const data = await fetchJson<Dashboard>(snapshotPath, controller.signal);
        if (!data.summary || !Array.isArray(data.cube) || !Array.isArray(data.batches)) throw new Error('Invalid snapshot');
        if (!controller.signal.aborted) {
          setSnapshot(data);
          setState('ready');
        }
      } catch {
        if (!controller.signal.aborted) setState('unavailable');
      }
    }
    void load();
    fetchJson<ZoneBoundaries>(boundariesPath, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted && data.type === 'FeatureCollection' && Array.isArray(data.features)) setBoundaries(data);
      })
      .catch(() => undefined);
    return () => controller.abort();
  }, [attempt]);
  return { snapshot, boundaries, state, retry: () => setAttempt((current) => current + 1) };
}
