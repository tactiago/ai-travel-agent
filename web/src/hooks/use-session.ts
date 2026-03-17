import { useState } from "react"
import { v4 as uuidv4 } from "uuid"

const STORAGE_KEY = "blis-chat-session-id"

export function useSession() {
  const [sessionId] = useState<string>(() => {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) return stored
    const id = uuidv4()
    localStorage.setItem(STORAGE_KEY, id)
    return id
  })

  const resetSession = () => {
    const id = uuidv4()
    localStorage.setItem(STORAGE_KEY, id)
    window.location.reload()
  }

  return { sessionId, resetSession }
}
