import { inject, Injectable, signal } from '@angular/core';
import { catchError, map, of } from 'rxjs';

import { ApiService } from '../../core/services/api.service';
import { CareerWorkspaceService } from '../../core/services/career-workspace.service';
import { apiErrorMessage } from '../../core/utils/api-error';
import { CareerRoadmap } from '../career-roadmap/career-roadmap.model';
import { SavedJobMatch } from '../job-matching/models/match.model';
import { SavedResumeAnalysis } from '../resume/models/resume.model';
import { RoadmapStatus } from '../skill-tracking/skill-progress.model';

interface DashboardSummary {
  resume_analysis: SavedResumeAnalysis | null;
  job_matches: SavedJobMatch | null;
  roadmap: CareerRoadmap | null;
  roadmap_status: RoadmapStatus | null;
}

@Injectable({ providedIn: 'root' })
export class DashboardService {
  private readonly api = inject(ApiService);
  private readonly workspace = inject(CareerWorkspaceService);
  readonly error = signal<string | null>(null);

  restore() {
    this.error.set(null);
    return this.api.get<DashboardSummary>('/api/v1/dashboard').pipe(
      map((summary) => {
        this.workspace.setResumeAnalysis(summary.resume_analysis);
        this.workspace.setJobMatches(summary.job_matches);
        this.workspace.setRoadmap(summary.roadmap);
        this.workspace.setRoadmapStatus(summary.roadmap_status);
        return true;
      }),
      catchError((error: unknown) => {
        this.error.set(apiErrorMessage(error));
        return of(false);
      }),
    );
  }
}
