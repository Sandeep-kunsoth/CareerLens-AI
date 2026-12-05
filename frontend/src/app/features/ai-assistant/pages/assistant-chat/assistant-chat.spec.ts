import '@angular/compiler';

import { HttpErrorResponse } from '@angular/common/http';
import { Injector, runInInjectionContext, signal } from '@angular/core';
import { of, throwError } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';

import { CareerWorkspaceService } from '../../../../core/services/career-workspace.service';
import { AssistantChat } from './assistant-chat';
import { AssistantService } from '../../services/assistant.service';

describe('assistant chat provider errors', () => {
  it('surfaces the Groq provider detail for the conversation error alert', () => {
    const detail = 'The Groq API key was rejected. Verify GROQ_API_KEY in the backend environment.';
    const assistant = {
      sendMessage: vi.fn().mockReturnValue(throwError(() => new HttpErrorResponse({
        status: 503,
        error: { detail },
      }))),
    };
    const workspace = { roadmapId: signal<string | null>(null) };
    const injector = Injector.create({
      providers: [
        { provide: AssistantService, useValue: assistant },
        { provide: CareerWorkspaceService, useValue: workspace },
      ],
    });
    const component = runInInjectionContext(injector, () => new AssistantChat());

    component.send('How can I progress my career?');

    expect(component.error()).toBe(detail);
    expect(component.sending()).toBe(false);
    expect(component.messages().at(-1)?.role).toBe('user');
  });

  it('adds the real API response and its context sources to the conversation', () => {
    const answer = 'Build a small, tested API project that demonstrates the missing skill.';
    const assistant = {
      sendMessage: vi.fn().mockReturnValue(of({
        answer,
        model: 'openai/gpt-oss-20b',
        context_used: true,
        context_sources: ['saved_roadmap', 'self_reported_progress'],
      })),
    };
    const workspace = { roadmapId: signal<string | null>('roadmap-test') };
    const injector = Injector.create({
      providers: [
        { provide: AssistantService, useValue: assistant },
        { provide: CareerWorkspaceService, useValue: workspace },
      ],
    });
    const component = runInInjectionContext(injector, () => new AssistantChat());

    component.send('What should I learn next?');

    expect(assistant.sendMessage).toHaveBeenCalledWith({
      message: 'What should I learn next?',
      roadmap_id: 'roadmap-test',
    });
    expect(component.messages().at(-1)).toEqual({
      role: 'assistant',
      text: answer,
      contextSources: ['saved_roadmap', 'self_reported_progress'],
    });
    expect(component.sending()).toBe(false);
  });
});
