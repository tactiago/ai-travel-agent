import { Plane } from "lucide-react"
import { useChat } from "@/hooks/use-chat"
import { useSession } from "@/hooks/use-session"
import { MessageList } from "@/components/chat/message-list"
import { ChatInput } from "@/components/chat/chat-input"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardAction,
  CardContent,
  CardFooter,
} from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"

export function ChatContainer() {
  const { sessionId, resetSession } = useSession()
  const { messages, isStreaming, sendMessage } = useChat(sessionId)

  return (
    <div className="mx-auto flex h-screen max-w-3xl flex-col p-4">
      <Card className="flex flex-1 flex-col gap-0 overflow-hidden py-0">
        <CardHeader className="border-b px-6 py-4">
          <div className="flex items-center gap-2">
            <Plane className="size-5 text-primary" />
            <CardTitle className="text-lg">Blis</CardTitle>
          </div>
          <CardDescription>Sua assistente de viagem multi-agente</CardDescription>
          <CardAction>
            <Button variant="outline" size="sm" onClick={resetSession}>
              Nova sessão
            </Button>
          </CardAction>
        </CardHeader>

        <CardContent className="flex flex-1 flex-col overflow-hidden p-0">
          <MessageList messages={messages} isStreaming={isStreaming} />
        </CardContent>

        <Separator />

        <CardFooter className="p-0 w-full">
          <ChatInput onSend={sendMessage} disabled={isStreaming} />
        </CardFooter>
      </Card>
    </div>
  )
}
