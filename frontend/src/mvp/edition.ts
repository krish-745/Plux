/** `/` is the frozen prototype and `/mvp` is the PRD's MVP. Screens read this to add what only the MVP has. */
import { createContext, useContext } from 'react'

export const Mvp = createContext(false)
export const useMvp = () => useContext(Mvp)
