import { Component, DestroyRef, inject, OnInit, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';

import { CareerWorkspaceService } from '../../core/services/career-workspace.service';
import { apiErrorMessage } from '../../core/utils/api-error';
import { SkillTrackingService } from './skill-tracking.service';

@Component({
  selector: 'app-skill-tracking',
  imports: [DecimalPipe, RouterLink],
  styleUrl: './skill-tracking.scss',
  templateUrl: './skill-tracking.html',
})
export class SkillTracking implements OnInit {
  private readonly tracking = inject(SkillTrackingService);
  private readonly destroyRef = inject(DestroyRef);
  readonly workspace = inject(CareerWorkspaceService);
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    const roadmapId = this.workspace.roadmapId();
    if (!roadmapId) return;

    this.loading.set(true);
    this.tracking.getProgress(roadmapId).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (progress) => this.workspace.setProgress(progress),
      error: (error: unknown) => {
        this.error.set(apiErrorMessage(error));
        this.loading.set(false);
      },
      complete: () => this.loading.set(false),
    });
    this.tracking.getStatus(roadmapId).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (status) => this.workspace.setRoadmapStatus(status),
      error: (error: unknown) => this.error.set(apiErrorMessage(error)),
    });
  }
}
