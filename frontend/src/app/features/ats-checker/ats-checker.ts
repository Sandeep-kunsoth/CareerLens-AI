import { Component, inject, input, OnDestroy, signal } from '@angular/core';
import { finalize, Subscription } from 'rxjs';

import { ApiService } from '../../core/services/api.service';
import { apiErrorMessage } from '../../core/utils/api-error';
import { AtsCheckerState } from './ats-checker-state.service';
import { AtsScoreGauge } from './ats-score-gauge';
import { ATSCheckResult } from './ats-checker.model';

@Component({
  selector: 'app-ats-checker',
  imports: [AtsScoreGauge],
  templateUrl: './ats-checker.html',
  styleUrl: './ats-checker.scss',
})
export class AtsChecker implements OnDestroy {
  private readonly api = inject(ApiService);
  private readonly state = inject(AtsCheckerState);
  private requestVersion = 0;
  private requestSubscription: Subscription | null = null;
  readonly pageTitle = input(true);
  readonly selectedFile = signal<File | null>(null);
  readonly result = this.state.result;
  readonly error = signal<string | null>(null);
  readonly loading = signal(false);
  readonly dragging = signal(false);

  ngOnDestroy(): void {
    this.requestVersion += 1;
    this.requestSubscription?.unsubscribe();
    this.requestSubscription = null;
  }

  onFileSelected(event: Event): void {
    const input = event.target;
    if (!(input instanceof HTMLInputElement)) return;
    this.selectFile(input.files?.item(0) ?? null);
    input.value = '';
  }

  onDragOver(event: DragEvent): void {
    event.preventDefault();
    this.dragging.set(true);
  }

  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    this.dragging.set(false);
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    this.dragging.set(false);
    this.selectFile(event.dataTransfer?.files.item(0) ?? null);
  }

  chooseFile(input: HTMLInputElement): void {
    input.click();
  }

  analyze(): void {
    const file = this.selectedFile();
    if (!file || this.loading()) return;

    const requestVersion = ++this.requestVersion;
    const body = new FormData();
    body.append('file', file);
    this.error.set(null);
    this.state.clear();
    this.loading.set(true);
    this.requestSubscription = this.api.post<ATSCheckResult>('/api/v1/resumes/ats-check', body)
      .pipe(finalize(() => {
        if (requestVersion === this.requestVersion) this.loading.set(false);
      }))
      .subscribe({
        next: (result) => {
          if (requestVersion === this.requestVersion) this.state.setResult(result);
        },
        error: (error: unknown) => {
          if (requestVersion === this.requestVersion) this.error.set(apiErrorMessage(error));
        },
      });
  }

  private selectFile(file: File | null): void {
    this.requestVersion += 1;
    this.requestSubscription?.unsubscribe();
    this.requestSubscription = null;
    this.loading.set(false);
    this.error.set(null);
    this.state.clear();
    if (!file) {
      this.selectedFile.set(null);
      return;
    }
    if (!file.name.toLowerCase().endsWith('.pdf') || (file.type && file.type.toLowerCase() !== 'application/pdf')) {
      this.selectedFile.set(null);
      this.error.set('Choose a PDF file to check your resume.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      this.selectedFile.set(null);
      this.error.set('The PDF must be 5 MB or smaller.');
      return;
    }
    this.selectedFile.set(file);
  }
}
