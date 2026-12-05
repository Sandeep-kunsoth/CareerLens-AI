import { inject, Injectable } from '@angular/core';

import { ApiService } from '../../../core/services/api.service';
import { ResumeSummary, SavedResumeAnalysis } from '../models/resume.model';

@Injectable({ providedIn: 'root' })
export class ResumeService {
  private readonly api = inject(ApiService);

  analyze(file: File) {
    const body = new FormData();
    body.append('file', file);
    return this.api.postWithProgress<SavedResumeAnalysis>('/api/v1/resumes', body);
  }

  list(offset: number, limit: number) {
    return this.api.get<ResumeSummary[]>(`/api/v1/resumes?offset=${offset}&limit=${limit}`);
  }

  get(id: string) {
    return this.api.get<SavedResumeAnalysis>(`/api/v1/resumes/${encodeURIComponent(id)}`);
  }

  delete(id: string) {
    return this.api.delete<void>(`/api/v1/resumes/${encodeURIComponent(id)}`);
  }
}
