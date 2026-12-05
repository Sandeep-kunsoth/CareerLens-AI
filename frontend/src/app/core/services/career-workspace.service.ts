import { computed, Injectable, signal } from '@angular/core';

import type { SavedJobMatch } from '../../features/job-matching/models/match.model';
import type { SavedResumeAnalysis } from '../../features/resume/models/resume.model';
import type { CareerRoadmap } from '../../features/career-roadmap/career-roadmap.model';
import type { ProgressResponse, RoadmapStatus } from '../../features/skill-tracking/skill-progress.model';

@Injectable({ providedIn: 'root' })
export class CareerWorkspaceService {
  readonly resumeAnalysis = signal<SavedResumeAnalysis | null>(null);
  readonly jobMatches = signal<SavedJobMatch | null>(null);
  readonly roadmap = signal<CareerRoadmap | null>(null);
  readonly progress = signal<ProgressResponse | null>(null);
  readonly roadmapStatus = signal<RoadmapStatus | null>(null);
  readonly roadmapId = computed(() => this.roadmap()?.roadmap_id ?? null);

  setResumeAnalysis(analysis: SavedResumeAnalysis | null): void {
    this.resumeAnalysis.set(analysis);
    this.jobMatches.set(null);
  }

  setJobMatches(matches: SavedJobMatch | null): void {
    this.jobMatches.set(matches);
  }

  setRoadmap(roadmap: CareerRoadmap | null): void {
    if (this.roadmapId() !== (roadmap?.roadmap_id ?? null)) {
      this.clearProgress();
    }
    this.roadmap.set(roadmap);
  }

  setProgress(progress: ProgressResponse): void {
    this.progress.set(progress);
  }

  clearProgress(): void {
    this.progress.set(null);
    this.roadmapStatus.set(null);
  }

  setRoadmapStatus(status: RoadmapStatus | null): void {
    this.roadmapStatus.set(status);
  }

  clear(): void {
    this.resumeAnalysis.set(null);
    this.jobMatches.set(null);
    this.roadmap.set(null);
    this.progress.set(null);
    this.roadmapStatus.set(null);
  }
}
