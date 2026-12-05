import { DecimalPipe } from '@angular/common';
import { Component, inject, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { CareerWorkspaceService } from '../../core/services/career-workspace.service';
import { apiErrorMessage } from '../../core/utils/api-error';
import { JobPosting } from '../job-matching/models/match.model';
import { MatchingService } from '../job-matching/services/matching.service';
import { SimulationResponse } from './simulator.model';
import { SimulatorService } from './simulator.service';

@Component({
  selector: 'app-simulator',
  imports: [DecimalPipe, RouterLink],
  styleUrl: './simulator.scss',
  templateUrl: './simulator.html',
})
export class Simulator implements OnInit {
  private readonly matching = inject(MatchingService);
  private readonly simulator = inject(SimulatorService);
  private readonly workspace = inject(CareerWorkspaceService);
  readonly analysis = this.workspace.resumeAnalysis;
  readonly jobs = signal<JobPosting[]>([]);
  readonly selectedJobId = signal('');
  readonly proposedSkillsText = signal('');
  readonly result = signal<SimulationResponse | null>(null);
  readonly loadingJobs = signal(false);
  readonly submitting = signal(false);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.loadingJobs.set(true);
    this.matching.listJobs().subscribe({
      next: (jobs) => {
        this.jobs.set(jobs);
        if (jobs.length) this.selectedJobId.set(jobs[0].job_id);
      },
      error: (error: unknown) => {
        this.error.set(apiErrorMessage(error));
        this.loadingJobs.set(false);
      },
      complete: () => this.loadingJobs.set(false),
    });
  }

  setJob(event: Event): void {
    const target = event.target;
    if (target instanceof HTMLSelectElement) this.selectedJobId.set(target.value);
  }

  setProposedSkills(event: Event): void {
    const target = event.target;
    if (target instanceof HTMLTextAreaElement) this.proposedSkillsText.set(target.value);
  }

  runSimulation(): void {
    const analysis = this.analysis();
    const jobId = this.selectedJobId();
    if (!analysis || !jobId || this.submitting()) return;

    const proposedAdditionalSkills = this.proposedSkillsText()
      .split(/[,\n]/)
      .map((skill) => skill.trim())
      .filter(Boolean);
    this.error.set(null);
    this.result.set(null);
    this.submitting.set(true);
    this.simulator.simulate({
      job_id: jobId,
      current_resume_skills: analysis.normalized_skills,
      proposed_additional_skills: proposedAdditionalSkills,
    }).subscribe({
      next: (result) => this.result.set(result),
      error: (error: unknown) => {
        this.error.set(apiErrorMessage(error));
        this.submitting.set(false);
      },
      complete: () => this.submitting.set(false),
    });
  }
}
