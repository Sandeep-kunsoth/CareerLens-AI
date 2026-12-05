import '@angular/compiler';

import { HttpErrorResponse } from '@angular/common/http';
import { DestroyRef, Injector, runInInjectionContext } from '@angular/core';
import { of, throwError } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';

import { ApiService } from '../../../../core/services/api.service';
import { ResumeSummary } from '../../models/resume.model';
import { ResumeService } from '../../services/resume.service';
import { ResumeHistory } from './resume-history';

const firstResume: ResumeSummary = {
  id: 'resume-first-id',
  original_filename: 'duplicate.pdf',
  predicted_job_category: 'Software Developer',
  created_at: '2026-01-01T00:00:00Z',
};
const secondResume: ResumeSummary = {
  ...firstResume,
  id: 'resume-second-id',
};

function createHistory(service: unknown): ResumeHistory {
  const injector = Injector.create({
    providers: [
      { provide: ResumeService, useValue: service },
      {
        provide: DestroyRef,
        useValue: { onDestroy: (_callback: () => void) => () => undefined },
      },
    ],
  });
  return runInInjectionContext(injector, () => new ResumeHistory());
}

describe('resume history deletion', () => {
  it('does not call the API when the confirmation is canceled', () => {
    const remove = vi.fn().mockReturnValue(of(undefined));
    const history = createHistory({ delete: remove });
    history.records.set([firstResume]);

    history.requestDelete(firstResume);
    history.cancelDelete();
    history.deleteConfirmed();

    expect(remove).not.toHaveBeenCalled();
    expect(history.records()).toEqual([firstResume]);
  });

  it('removes only the selected record after the API confirms deletion', () => {
    const remove = vi.fn().mockReturnValue(of(undefined));
    const history = createHistory({ delete: remove });
    history.records.set([firstResume, secondResume]);

    history.requestDelete(firstResume);
    history.deleteConfirmed();

    expect(remove).toHaveBeenCalledWith(firstResume.id);
    expect(history.records()).toEqual([secondResume]);
    expect(history.success()).toContain('duplicate.pdf');
    expect(history.deletingId()).toBeNull();
  });

  it('retains the record and surfaces an API error when deletion fails', () => {
    const remove = vi.fn().mockReturnValue(throwError(() => new HttpErrorResponse({
      status: 503,
      error: { detail: 'Resume history is temporarily unavailable.' },
    })));
    const history = createHistory({ delete: remove });
    history.records.set([firstResume]);

    history.requestDelete(firstResume);
    history.deleteConfirmed();

    expect(history.records()).toEqual([firstResume]);
    expect(history.deleteError()).toBe('Resume history is temporarily unavailable.');
  });
});

describe('resume API client', () => {
  it('deletes by unique record ID, not filename', () => {
    const remove = vi.fn().mockReturnValue(of(undefined));
    const injector = Injector.create({
      providers: [{ provide: ApiService, useValue: { delete: remove } }],
    });
    const service = runInInjectionContext(injector, () => new ResumeService());

    service.delete('resume/id');

    expect(remove).toHaveBeenCalledWith('/api/v1/resumes/resume%2Fid');
  });
});
