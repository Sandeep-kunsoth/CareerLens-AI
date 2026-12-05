import { Component, inject, signal } from '@angular/core';
import { CareerWorkspaceService } from '../../../../core/services/career-workspace.service';
import { apiErrorMessage } from '../../../../core/utils/api-error';
import { ChatMessage } from '../../components/chat-message/chat-message';
import { ChatMessage as ChatEntry } from '../../models/chat.model';
import { AssistantService } from '../../services/assistant.service';

@Component({
  selector: 'app-assistant-chat',
  imports: [ChatMessage],
  styleUrl: './assistant-chat.scss',
  templateUrl: './assistant-chat.html',
})
export class AssistantChat {
  private readonly assistant = inject(AssistantService);
  private readonly workspace = inject(CareerWorkspaceService);
  readonly roadmapId = this.workspace.roadmapId;
  readonly draft = signal('');
  readonly messages = signal<ChatEntry[]>([
    {
      role: 'assistant',
      text: 'Ask about career direction, your saved roadmap, skill gaps, or how to prepare for a role.',
    },
  ]);
  readonly sending = signal(false);
  readonly error = signal<string | null>(null);
  readonly suggestions = [
    'Which career role suits my skills?',
    'What skills am I missing?',
    'What should I learn next?',
    'How can I prepare for a Python developer role?',
  ];

  setDraft(event: Event): void {
    const target = event.target;
    if (target instanceof HTMLTextAreaElement) this.draft.set(target.value);
  }

  onComposerKeydown(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.send();
    }
  }

  sendSuggestion(question: string): void {
    this.send(question);
  }

  send(message = this.draft()): void {
    const question = message.trim();
    if (!question || this.sending()) return;

    this.messages.update((messages) => [...messages, { role: 'user', text: question }]);
    this.draft.set('');
    this.error.set(null);
    this.sending.set(true);

    const roadmapId = this.roadmapId();
    this.assistant.sendMessage({
      message: question,
      ...(roadmapId ? { roadmap_id: roadmapId } : {}),
    }).subscribe({
      next: (response) => {
        this.messages.update((messages) => [
          ...messages,
          {
            role: 'assistant',
            text: response.answer,
            contextSources: response.context_sources,
          },
        ]);
      },
      error: (error: unknown) => {
        this.error.set(apiErrorMessage(error));
        this.sending.set(false);
      },
      complete: () => this.sending.set(false),
    });
  }
}
