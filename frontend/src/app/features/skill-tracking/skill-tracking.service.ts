import { inject, Injectable } from '@angular/core';

import { CareerRoadmapService } from '../career-roadmap/career-roadmap.service';

@Injectable({ providedIn: 'root' })
export class SkillTrackingService {
  private readonly roadmap = inject(CareerRoadmapService);

  getProgress(roadmapId: string) {
    return this.roadmap.getProgress(roadmapId);
  }

  getStatus(roadmapId: string) {
    return this.roadmap.getStatus(roadmapId);
  }
}
