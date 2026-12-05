import { inject, Injectable } from '@angular/core';

import { ApiService } from '../../../core/services/api.service';
import { JobMatchRequest, JobPosting, SavedJobMatch } from '../models/match.model';

@Injectable({ providedIn: 'root' })
export class MatchingService {
  private readonly api = inject(ApiService);

  listJobs() {
    return this.api.get<JobPosting[]>('/api/v1/jobs');
  }

  match(request: JobMatchRequest) {
    return this.api.post<SavedJobMatch>('/api/v1/matches', request);
  }

  getMatch(id: string) {
    return this.api.get<SavedJobMatch>(`/api/v1/matches/${encodeURIComponent(id)}`);
  }
}
