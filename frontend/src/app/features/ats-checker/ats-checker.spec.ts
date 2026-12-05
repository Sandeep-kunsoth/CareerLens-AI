import '@angular/compiler';

import { HttpErrorResponse } from '@angular/common/http';
import { Injector, runInInjectionContext } from '@angular/core';
import { of, Subject, throwError } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';

import { ApiService } from '../../core/services/api.service';
import { AtsCheckerState } from './ats-checker-state.service';
import { AtsChecker } from './ats-checker';

function createChecker(api: unknown, state = new AtsCheckerState()): AtsChecker {
  const injector = Injector.create({
    providers: [
      { provide: ApiService, useValue: api },
      { provide: AtsCheckerState, useValue: state },
    ],
  });
  return runInInjectionContext(injector, () => new AtsChecker());
}

describe('ATS resume checker', () => {
  it('sends the selected PDF to the existing endpoint and stores its numeric score', () => {
    const result = {
      overall_score: 86.4,
      interpretation: 'Strong heuristic readiness.',
      score_type: 'heuristic_ats_readiness',
      available_weight: 90,
      configured_weight: 100,
      disclaimer: 'Heuristic only.',
      category_scores: [],
      issues: [],
      checks: [],
      recommendations: [],
    };
    let submittedBody: FormData | undefined;
    const post = vi.fn((_path: string, body: unknown) => {
      if (body instanceof FormData) submittedBody = body;
      return of(result);
    });
    const state = new AtsCheckerState();
    const checker = createChecker({ post }, state);
    const file = new File(['resume text'], 'resume.pdf', { type: 'application/pdf' });
    checker.selectedFile.set(file);

    checker.analyze();

    expect(post).toHaveBeenCalledWith(
      '/api/v1/resumes/ats-check',
      expect.any(FormData),
    );
    if (!submittedBody) throw new Error('Expected ATS FormData to be submitted.');
    expect(submittedBody.get('file')).toBe(file);
    expect(state.result()?.overall_score).toBe(86.4);
    expect(checker.loading()).toBe(false);
  });

  it('leaves the score empty and displays the backend detail on analysis failure', () => {
    const post = vi.fn().mockReturnValue(throwError(() => new HttpErrorResponse({
      status: 422,
      error: { detail: 'The PDF contains no extractable text; OCR is not performed.' },
    })));
    const state = new AtsCheckerState();
    const checker = createChecker({ post }, state);
    checker.selectedFile.set(new File(['resume'], 'scanned.pdf', { type: 'application/pdf' }));

    checker.analyze();

    expect(state.result()).toBeNull();
    expect(checker.error()).toBe('The PDF contains no extractable text; OCR is not performed.');
    expect(checker.loading()).toBe(false);
  });

  it('cancels a previous upload when a new PDF is selected and displays only the latest response', () => {
    const earlier = new Subject<ATSCheckResult>();
    const latest = new Subject<ATSCheckResult>();
    const post = vi.fn()
      .mockReturnValueOnce(earlier)
      .mockReturnValueOnce(latest);
    const state = new AtsCheckerState();
    const checker = createChecker({ post }, state);
    checker.selectedFile.set(new File(['first'], 'first.pdf', { type: 'application/pdf' }));

    checker.analyze();
    checker.onDrop({
      preventDefault: vi.fn(),
      dataTransfer: {
        files: {
          item: () => new File(['second'], 'second.pdf', { type: 'application/pdf' }),
        },
      },
    } as unknown as DragEvent);
    expect(state.result()).toBeNull();
    expect(checker.loading()).toBe(false);

    checker.analyze();
    const latestResult = {
      overall_score: 38.6,
      interpretation: 'Needs improvement.',
      score_type: 'heuristic_ats_readiness',
      available_weight: 90,
      configured_weight: 100,
      disclaimer: 'Heuristic only.',
      category_scores: [],
      issues: [],
      checks: [],
      recommendations: [],
    } satisfies ATSCheckResult;
    earlier.next({ ...latestResult, overall_score: 94.2 });
    expect(state.result()).toBeNull();
    latest.next(latestResult);
    latest.complete();

    expect(post).toHaveBeenCalledTimes(2);
    expect(state.result()?.overall_score).toBe(38.6);
    expect(checker.loading()).toBe(false);
  });
});
