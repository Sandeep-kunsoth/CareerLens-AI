import { inject, Injectable } from '@angular/core';

import { ApiService } from '../../core/services/api.service';
import { CareerRoadmap, RoadmapGenerationRequest } from './career-roadmap.model';
import { ProgressResponse, ProgressUpdateRequest, RoadmapStatus } from '../skill-tracking/skill-progress.model';

@Injectable({ providedIn: 'root' })
export class CareerRoadmapService {
  private readonly api = inject(ApiService);

  generate(request: RoadmapGenerationRequest) {
    return this.api.post<CareerRoadmap>('/api/v1/roadmaps', request);
  }

  getProgress(roadmapId: string) {
    return this.api.get<ProgressResponse>(`/api/v1/progress/${encodeURIComponent(roadmapId)}`);
  }

  getStatus(roadmapId: string) {
    return this.api.get<RoadmapStatus>(`/api/v1/roadmaps/${encodeURIComponent(roadmapId)}/status`);
  }

  updateProgress(roadmapId: string, request: ProgressUpdateRequest) {
    return this.api.patch<ProgressResponse>(
      `/api/v1/progress/${encodeURIComponent(roadmapId)}`,
      request,
    );
  }
}
