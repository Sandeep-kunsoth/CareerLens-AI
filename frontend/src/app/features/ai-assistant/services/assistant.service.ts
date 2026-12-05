import { inject, Injectable } from '@angular/core';

import { ApiService } from '../../../core/services/api.service';
import { ChatRequest, ChatResponse } from '../models/chat.model';

@Injectable({ providedIn: 'root' })
export class AssistantService {
  private readonly api = inject(ApiService);

  sendMessage(request: ChatRequest) {
    return this.api.post<ChatResponse>('/api/v1/assistant/chat', request);
  }
}
