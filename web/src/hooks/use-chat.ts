import { useCallback, useRef, useState } from "react"
import { v4 as uuidv4 } from "uuid"
import type {
  Message,
  SSEMessageEvent,
  SSEStepCompleteEvent,
  SSEStepStartEvent,
} from "@/types/chat"

function stepStartText(node: string): string | null {
  switch (node) {
    case "router":
      return "Analisando sua pergunta..."
    case "faq_agent":
      return "Consultando a base de conhecimento..."
    case "search_agent":
      return "Buscando informações na web..."
    case "synthesizer":
      return "Preparando sua resposta..."
    case "out_of_scope":
      return "Verificando o que posso responder..."
    default:
      return null
  }
}

function stepCompleteText(node: string, route?: string): string | null {
  if (node === "router" && route) {
    switch (route) {
      case "faq":
        return "FAQ Agent selecionado para te ajudar"
      case "search":
        return "Search Agent está buscando a melhor resposta na web"
      case "both":
        return "FAQ Agent e Search Agent trabalhando juntos"
      case "out_of_scope":
        return "Pergunta fora do escopo de viagens"
      default:
        return null
    }
  }
  return null
}

export function useChat(sessionId: string) {
  const [messages, setMessages] = useState<Message[]>([])
  const [isStreaming, setIsStreaming] = useState(false)

  const assistantIdRef = useRef<string | null>(null)
  const agentRef = useRef<string | null>(null)
  const statusRef = useRef<string[]>([])

  const appendStatus = (text: string) => {
    statusRef.current = [...statusRef.current, text]
    const msgId = assistantIdRef.current
    if (msgId) {
      const history = [...statusRef.current]
      setMessages((prev) =>
        prev.map((m) =>
          m.id === msgId ? { ...m, statusHistory: history } : m,
        ),
      )
    }
  }

  const sendMessage = useCallback(
    async (content: string) => {
      if (isStreaming || !content.trim()) return

      const userMessage: Message = {
        id: uuidv4(),
        role: "user",
        content: content.trim(),
        timestamp: new Date(),
      }

      const assistantId = uuidv4()
      assistantIdRef.current = assistantId
      agentRef.current = null
      statusRef.current = []

      setMessages((prev) => [
        ...prev,
        userMessage,
        {
          id: assistantId,
          role: "assistant",
          content: "",
          statusHistory: [],
          timestamp: new Date(),
        },
      ])
      setIsStreaming(true)

      try {
        const response = await fetch("/api/chat/stream", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ session_id: sessionId, message: content.trim() }),
        })

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`)
        }

        const reader = response.body?.getReader()
        if (!reader) throw new Error("No response body")

        const decoder = new TextDecoder()
        let buffer = ""

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })

          const lines = buffer.split("\n")
          buffer = lines.pop() ?? ""

          let currentEvent = ""

          for (const line of lines) {
            const trimmed = line.trim()

            if (trimmed === "") {
              currentEvent = ""
              continue
            }

            if (trimmed.startsWith("event:")) {
              currentEvent = trimmed.slice(6).trim()
              continue
            }

            if (trimmed.startsWith("data:")) {
              const dataStr = trimmed.slice(5).trim()

              let data: Record<string, unknown>
              try {
                data = JSON.parse(dataStr)
              } catch {
                continue
              }

              switch (currentEvent) {
                case "step_start": {
                  const { node } = data as unknown as SSEStepStartEvent
                  const text = stepStartText(node)
                  if (text) appendStatus(text)
                  break
                }

                case "step_complete": {
                  const { node, route } = data as unknown as SSEStepCompleteEvent
                  const text = stepCompleteText(node, route)
                  if (text) appendStatus(text)
                  break
                }

                case "message": {
                  const { token, agent } = data as unknown as SSEMessageEvent
                  agentRef.current = agent
                  const msgId = assistantIdRef.current!
                  setMessages((prev) =>
                    prev.map((m) =>
                      m.id === msgId ? { ...m, content: m.content + token, agent } : m,
                    ),
                  )
                  break
                }

                case "done": {
                  const finalAgent = agentRef.current
                  const msgId = assistantIdRef.current
                  if (msgId) {
                    setMessages((prev) =>
                      prev.map((m) =>
                        m.id === msgId
                          ? { ...m, agent: finalAgent ?? m.agent }
                          : m,
                      ),
                    )
                  }
                  setIsStreaming(false)
                  break
                }

                case "error": {
                  const detail = (data as { detail?: string }).detail ?? "Unknown error"
                  const msgId = assistantIdRef.current!
                  setMessages((prev) =>
                    prev.map((m) =>
                      m.id === msgId
                        ? { ...m, content: `Erro: ${detail}` }
                        : m,
                    ),
                  )
                  setIsStreaming(false)
                  break
                }
              }
            }
          }
        }

        if (isStreaming) {
          setIsStreaming(false)
        }
      } catch (err) {
        const detail = err instanceof Error ? err.message : "Falha na conexão"
        const msgId = assistantIdRef.current
        if (msgId) {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === msgId ? { ...m, content: `Erro: ${detail}` } : m,
            ),
          )
        }
        setIsStreaming(false)
      }
    },
    [isStreaming, sessionId],
  )

  return { messages, isStreaming, sendMessage }
}
