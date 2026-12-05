'use client'
import AgentLayer from '@/agent/AgentLayer'
import { mvpDials } from '@/mvp/mvpDials'
import { useTrack } from '@/base/store'

/** The agent sidebar, Plux's pointer and Talk, once for every kept place (PlaceKeep): the places leave them to it. */
export default function SharedAgent() {
  useTrack(mvpDials)
  return <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} shared />
}
