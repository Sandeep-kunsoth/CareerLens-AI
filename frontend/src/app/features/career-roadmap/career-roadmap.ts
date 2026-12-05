import { Component, DestroyRef, inject, OnInit, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';

import { CareerWorkspaceService } from '../../core/services/career-workspace.service';
import { apiErrorMessage } from '../../core/utils/api-error';
import { JobPosting } from '../job-matching/models/match.model';
import { MatchingService } from '../job-matching/services/matching.service';
import { SkillProgress } from '../skill-tracking/skill-progress.model';
import { CareerRoadmapService } from './career-roadmap.service';

@Component({
  selector: 'app-career-roadmap',
  imports: [DecimalPipe, RouterLink],
  styleUrl: './career-roadmap.scss',
  templateUrl: './career-roadmap.html',
})
export class CareerRoadmap implements OnInit {
  private readonly matching = inject(MatchingService);
  private readonly roadmapApi = inject(CareerRoadmapService);
  private readonly destroyRef = inject(DestroyRef);
  readonly workspace = inject(CareerWorkspaceService);
  readonly analysis = this.workspace.resumeAnalysis;
  readonly jobs = signal<JobPosting[]>([]);
  readonly selectedJobId = signal('');
  readonly loading = signal(false);
  readonly savingSkill = signal<string | null>(null);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.matching.listJobs().subscribe({
      next: (jobs) => {
        this.jobs.set(jobs);
        if (jobs.length) this.selectedJobId.set(jobs[0].job_id);
      },
      error: (error: unknown) => this.error.set(apiErrorMessage(error)),
    });

    const savedId = this.workspace.roadmapId();
    if (savedId && !this.workspace.progress()) this.loadProgress(savedId);
  }

  setJob(event: Event): void {
    const target = event.target;
    if (target instanceof HTMLSelectElement) this.selectedJobId.set(target.value);
  }

  generate(): void {
    const analysis = this.analysis();
    const targetJobId = this.selectedJobId();
    if (!analysis || !targetJobId || this.loading()) return;

    this.loading.set(true);
    this.error.set(null);
    this.roadmapApi.generate({
      target_job_id: targetJobId,
      current_resume_skills: analysis.normalized_skills,
    }).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (roadmap) => {
        this.workspace.setRoadmap(roadmap);
        this.loadProgress(roadmap.roadmap_id);
      },
      error: (error: unknown) => {
        this.error.set(apiErrorMessage(error));
        this.loading.set(false);
      },
      complete: () => this.loading.set(false),
    });
  }

  progressFor(skillName: string): SkillProgress | undefined {
    return this.workspace.progress()?.skills.find((entry) => entry.skill_name === skillName);
  }

  saveProgress(skillName: string, status: string, milestoneCompleted: boolean): void {
    const roadmapId = this.workspace.roadmapId();
    if (!roadmapId || !this.isProgressStatus(status)) return;
    this.savingSkill.set(skillName);
    this.error.set(null);
    this.roadmapApi.updateProgress(roadmapId, {
      skill_name: skillName,
      status,
      milestone_completed: status === 'planned' ? false : milestoneCompleted,
    }).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (progress) => {
        if (this.workspace.roadmapId() === roadmapId) {
          this.workspace.setProgress(progress);
          this.loadStatus(roadmapId);
        }
      },
      error: (error: unknown) => {
        this.error.set(apiErrorMessage(error));
        this.savingSkill.set(null);
      },
      complete: () => this.savingSkill.set(null),
    });
  }

  private loadProgress(id: string): void {
    this.roadmapApi.getProgress(id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (progress) => {
        if (this.workspace.roadmapId() === id) this.workspace.setProgress(progress);
      },
      error: (error: unknown) => this.error.set(apiErrorMessage(error)),
    });
    this.loadStatus(id);
  }

  private loadStatus(id: string): void {
    this.roadmapApi.getStatus(id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (status) => {
        if (this.workspace.roadmapId() === id) this.workspace.setRoadmapStatus(status);
      },
      error: (error: unknown) => this.error.set(apiErrorMessage(error)),
    });
  }

  private isProgressStatus(status: string): status is SkillProgress['status'] {
    return status === 'planned' || status === 'learning' || status === 'completed';
  }
}
