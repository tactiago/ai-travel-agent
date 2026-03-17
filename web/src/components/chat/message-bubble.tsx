import { useState } from "react"
import { ChevronDown } from "lucide-react"
import { cn } from "@/lib/utils"
import { MarkdownContent } from "@/components/chat/markdown-content"
import type { Message } from "@/types/chat"

interface MessageBubbleProps {
  message: Message
  isStreaming?: boolean
}

function StatusList({ items, loading }: { items: string[]; loading: boolean }) {
  return (
    <div className="mt-1.5 space-y-0.5 border-l-2 border-muted pl-3">
      {items.map((text, i) => {
        const isLast = i === items.length - 1
        return (
          <p
            key={i}
            className={cn(
              "text-xs text-muted-foreground",
              loading && isLast && "animate-pulse",
            )}
          >
            {text}
          </p>
        )
      })}
    </div>
  )
}

export function MessageBubble({ message, isStreaming }: MessageBubbleProps) {
  const isUser = message.role === "user"
  const hasStatus = (message.statusHistory?.length ?? 0) > 0
  const isLoading = isStreaming && !message.content
  const [open, setOpen] = useState(false)

  return (
    <div className={cn("flex", isUser ? "justify-end" : "justify-start")}>
      <div className="flex max-w-[80%] flex-col gap-1">
        {!isUser && (
          <div className="flex items-center gap-1 pl-1">
            <span className="text-xs font-medium text-muted-foreground">Blis</span>
            {hasStatus && (
              <button
                type="button"
                onClick={() => setOpen((v) => !v)}
                className="flex items-center text-muted-foreground/60 transition-colors hover:text-muted-foreground"
              >
                <ChevronDown
                  className={cn(
                    "size-3.5 transition-transform duration-200",
                    !open && "-rotate-90",
                  )}
                />
              </button>
            )}
          </div>
        )}

        {!isUser && (open || isLoading) && hasStatus && (
          <StatusList
            items={message.statusHistory!}
            loading={!!isStreaming}
          />
        )}

        {(message.content || !isStreaming) && (
          <div
            className={cn(
              "px-4 py-2.5 text-sm leading-relaxed",
              isUser
                ? "rounded-2xl rounded-br-sm bg-primary text-primary-foreground"
                : "rounded-2xl rounded-bl-sm border border-border bg-card",
            )}
          >
            {isUser ? (
              message.content
            ) : message.content ? (
              <>
                <MarkdownContent content={message.content} />
                {isStreaming && (
                  <span
                    className="ml-0.5 inline-block"
                    style={{ animation: "blink 1s step-end infinite" }}
                  >
                    ▊
                  </span>
                )}
              </>
            ) : (
              <span className="text-muted-foreground italic">Sem resposta</span>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
