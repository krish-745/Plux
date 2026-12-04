/* The one way the frontend talks to our backend. `/api/*` is proxied to it by next.config.ts (same origin, no other
 * outbound call, PS section 5). Every call returns null when the backend is off or says no, so a screen can fall back
 * to its sample data instead of breaking. */
import { useCallback, useEffect, useState } from 'react'

export async function api<T>(path: string, init?: RequestInit): Promise<T | null> {
  try {
    const r = await fetch(path, { ...init, headers: { 'content-type': 'application/json', ...init?.headers } })
    return r.ok ? ((await r.json()) as T) : null
  } catch {
    return null
  }
}

/** GET `path` on mount and on `reload()`. `data` is undefined while loading, null when the backend is off. */
export function useApi<T>(path: string) {
  const [data, setData] = useState<T | null | undefined>(undefined)
  const reload = useCallback(() => api<T>(path).then(setData), [path])
  useEffect(() => {
    void reload()
  }, [reload])
  return { data, reload }
}
