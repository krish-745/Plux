/**
 * The Vue refs these screens shared became valtio proxies: mutate them like objects, and a component that
 * calls `useTrack(store)` re-renders on any change to that store. Coarse on purpose: the stores are small.
 */
import { useSyncExternalStore } from 'react'
import { getVersion, subscribe } from 'valtio/vanilla'

export function useTrack(...stores: object[]) {
  useSyncExternalStore(
    (cb) => {
      const offs = stores.map((s) => subscribe(s, cb, true))
      return () => offs.forEach((off) => off())
    },
    () => stores.map((s) => getVersion(s)).join(':'),
    () => '0'
  )
}
