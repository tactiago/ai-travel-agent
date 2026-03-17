import { CheckCircle2, ChevronRight, Circle, Loader2 } from "lucide-react"
import type { PipelineStep } from "@/types/chat"
import { cn } from "@/lib/utils"

interface PipelineTrackerProps {
  steps: PipelineStep[]
  visible: boolean
}

function StepIcon({ status }: { status: PipelineStep["status"] }) {
  switch (status) {
    case "complete":
      return <CheckCircle2 className="size-4 text-primary" />
    case "running":
      return <Loader2 className="size-4 animate-spin text-primary" />
    case "pending":
      return <Circle className="size-4 text-muted-foreground" />
  }
}

export function PipelineTracker({ steps, visible }: PipelineTrackerProps) {
  if (!visible) return null

  return (
    <div className="bg-muted/50 rounded-lg p-3">
      <div className="flex items-center gap-2">
        {steps.map((step, i) => (
          <div key={step.node} className="flex items-center gap-2">
            <div
              className={cn(
                "flex items-center gap-1.5 transition-all duration-300",
                step.status === "pending" && "text-muted-foreground",
                step.status === "running" && "text-primary",
                step.status === "complete" && "text-primary",
              )}
            >
              <StepIcon status={step.status} />
              <span className="text-xs font-medium whitespace-nowrap">{step.label}</span>
            </div>
            {i < steps.length - 1 && (
              <ChevronRight
                className={cn(
                  "size-3.5 shrink-0 transition-colors duration-300",
                  step.status === "complete" ? "text-primary" : "text-muted-foreground/40",
                )}
              />
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
