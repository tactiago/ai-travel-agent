export interface Message {
  id: string
  role: "user" | "assistant"
  content: string
  agent?: string
  statusHistory?: string[]
  timestamp: Date
}

export type StepStatus = "pending" | "running" | "complete"

export interface PipelineStep {
  node: string
  label: string
  status: StepStatus
}

export interface SSEStepStartEvent {
  node: string
}

export interface SSEStepCompleteEvent {
  node: string
  route?: string
}

export interface SSEMessageEvent {
  token: string
  agent: string
}
