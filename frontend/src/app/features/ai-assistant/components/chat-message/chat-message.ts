import { Component, input } from '@angular/core';
import { ChatContextSource } from '../../models/chat.model';

@Component({
  selector: 'app-chat-message',
  styleUrl: './chat-message.scss',
  templateUrl: './chat-message.html',
})
export class ChatMessage {
  readonly role = input.required<'user' | 'assistant'>();
  readonly text = input.required<string>();
  readonly contextSources = input<ChatContextSource[]>([]);

  contextLabel(source: ChatContextSource): string {
    return source === 'saved_roadmap'
      ? 'saved roadmap'
      : 'self-reported skill progress';
  }
}
