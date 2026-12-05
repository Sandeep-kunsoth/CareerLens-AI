import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { CareerWorkspaceService } from '../../../../core/services/career-workspace.service';
import { apiErrorMessage } from '../../../../core/utils/api-error';
import { JobCard } from '../../components/job-card/job-card';
import { MatchingService } from '../../services/matching.service';

@Component({
  selector: 'app-job-matching',
  imports: [JobCard, RouterLink],
  styleUrl: './job-matching.scss',
  templateUrl: './job-matching.html',
})
export class JobMatching {
  private readonly matching = inject(MatchingService);
  private readonly destroyRef = inject(DestroyRef);
  readonly workspace = inject(CareerWorkspaceService);
  readonly analysis = this.workspace.resumeAnalysis;
  readonly results = this.workspace.jobMatches;
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  runMatching(): void {
    const resumeAnalysis = this.analysis();
    if (!resumeAnalysis || this.loading()) return;

    this.error.set(null);
    this.loading.set(true);
    this.matching.match({ resume_id: resumeAnalysis.id, top_k: 5 }).pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.loading.set(false)),
    ).subscribe({
      next: (results) => this.workspace.setJobMatches(results),
      error: (error: unknown) => this.error.set(apiErrorMessage(error)),
    });
  }
}
