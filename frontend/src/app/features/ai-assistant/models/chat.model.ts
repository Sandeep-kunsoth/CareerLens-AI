export interface ChatRequest {
  message: string;
  roadmap_id?: string;
}

export type ChatContextSource = 'saved_roadmap' | 'self_reported_progress';

export interface ChatResponse {
  answer: string;
  model: string;
  context_used: boolean;
  context_sources: ChatContextSource[];
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  text: string;
  contextSources?: ChatContextSource[];
}
