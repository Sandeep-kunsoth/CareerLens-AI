import { KeyValuePipe } from '@angular/common';
import { HttpEventType, HttpResponse } from '@angular/common/http';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';

import { CareerWorkspaceService } from '../../../../core/services/career-workspace.service';
import { apiErrorMessage } from '../../../../core/utils/api-error';
import { ResumeService } from '../../services/resume.service';

@Component({
  selector: 'app-resume-upload',
  imports: [KeyValuePipe, RouterLink],
  styleUrl: './resume-upload.scss',
  templateUrl: './resume-upload.html',
})
export class ResumeUpload {
  private readonly resumeService = inject(ResumeService);
  private readonly workspace = inject(CareerWorkspaceService);
  private readonly destroyRef = inject(DestroyRef);
  readonly analysis = this.workspace.resumeAnalysis;
  readonly selectedFile = signal<File | null>(null);
  readonly uploading = signal(false);
  readonly uploadPercent = signal(0);
  readonly error = signal<string | null>(null);

  selectFile(event: Event): void {
    const input = event.target;
    if (!(input instanceof HTMLInputElement)) return;
    const file = input.files?.[0] ?? null;
    this.error.set(null);

    if (!file) {
      this.selectedFile.set(null);
      return;
    }
    if (!file.name.toLowerCase().endsWith('.pdf') || (file.type && file.type !== 'application/pdf')) {
      this.selectedFile.set(null);
      this.error.set('Select a PDF file.');
      input.value = '';
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      this.selectedFile.set(null);
      this.error.set('The PDF must be 5 MB or smaller.');
      input.value = '';
      return;
    }
    this.selectedFile.set(file);
  }

  analyze(): void {
    const file = this.selectedFile();
    if (!file || this.uploading()) return;

    this.error.set(null);
    this.uploading.set(true);
    this.uploadPercent.set(0);
    this.resumeService.analyze(file).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (event) => {
        if (event.type === HttpEventType.UploadProgress && event.total) {
          this.uploadPercent.set(Math.round((event.loaded / event.total) * 100));
        }
        if (event instanceof HttpResponse) {
          const result = event.body;
          if (result) {
            this.workspace.setResumeAnalysis(result);
            this.uploadPercent.set(100);
          }
        }
      },
      error: (error: unknown) => {
        this.error.set(apiErrorMessage(error));
        this.uploading.set(false);
      },
      complete: () => this.uploading.set(false),
    });
  }
}
