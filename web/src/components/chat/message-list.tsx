import { useEffect, useRef } from "react"
import { Plane } from "lucide-react"
import { ScrollArea } from "@/components/ui/scroll-area"
import { MessageBubble } from "@/components/chat/message-bubble"
import type { Message } from "@/types/chat"

interface MessageListProps {
  messages: Message[]
  isStreaming: boolean
}

function EmptyState() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-4 p-8 text-center">
      <div className="rounded-full bg-muted p-4">
        <Plane className="size-8 text-muted-foreground" />
      </div>
      <div className="space-y-2">
        <h3 className="text-lg font-semibold">Olá! Eu sou a Blis</h3>
        <p className="max-w-sm text-sm text-muted-foreground">
          Sua assistente de viagem. Pergunte sobre políticas de bagagem, preços
          de passagens, status de voos ou qualquer dúvida de viagem.
        </p>
      </div>
      <div className="flex flex-wrap justify-center gap-2 pt-2">
        {[
          "Qual o limite de bagagem de mão na LATAM?",
          "Quanto custa uma passagem para Lisboa?",
          "Regras de bagagem da Gol",
        ].map((suggestion) => (
          <span
            key={suggestion}
            className="rounded-full border border-border px-3 py-1.5 text-xs text-muted-foreground"
          >
            {suggestion}
          </span>
        ))}
      </div>
    </div>
  )
}

export function MessageList({ messages, isStreaming }: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  if (messages.length === 0) {
    return <EmptyState />
  }

  return (
    <ScrollArea className="flex-1 overflow-hidden">
      <div className="space-y-3 p-4">
        {messages.map((message, index) => {
          const isLastAssistant =
            message.role === "assistant" && index === messages.length - 1

          return (
            <MessageBubble
              key={message.id}
              message={message}
              isStreaming={isStreaming && isLastAssistant}
            />
          )
        })}
        <div ref={bottomRef} />
      </div>
    </ScrollArea>
  )
}
