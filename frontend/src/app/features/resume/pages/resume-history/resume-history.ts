import { DatePipe } from '@angular/common';
import {
  Component,
  DestroyRef,
  ElementRef,
  inject,
  OnInit,
  signal,
  ViewChild,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { apiErrorMessage } from '../../../../core/utils/api-error';
import { ResumeSummary } from '../../models/resume.model';
import { ResumeService } from '../../services/resume.service';

@Component({
  selector: 'app-resume-history',
  imports: [DatePipe, RouterLink],
  styleUrl: './resume-history.scss',
  templateUrl: './resume-history.html',
})
export class ResumeHistory implements OnInit {
  private readonly resumes = inject(ResumeService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly pageSize = 20;
  readonly records = signal<ResumeSummary[]>([]);
  readonly loading = signal(false);
  readonly hasMore = signal(false);
  readonly error = signal<string | null>(null);
  readonly deleteError = signal<string | null>(null);
  readonly success = signal<string | null>(null);
  readonly pendingDelete = signal<ResumeSummary | null>(null);
  readonly deletingId = signal<string | null>(null);

  @ViewChild('deleteDialog') private deleteDialog?: ElementRef<HTMLDialogElement>;

  ngOnInit(): void {
    this.loadMore();
  }

  loadMore(): void {
    if (this.loading()) return;
    this.loading.set(true);
    this.error.set(null);
    this.resumes.list(this.records().length, this.pageSize + 1).pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.loading.set(false)),
    ).subscribe({
      next: (records) => {
        this.records.update((current) => [...current, ...records.slice(0, this.pageSize)]);
        this.hasMore.set(records.length > this.pageSize);
      },
      error: (error: unknown) => this.error.set(apiErrorMessage(error)),
    });
  }

  requestDelete(record: ResumeSummary): void {
    if (this.deletingId()) return;
    this.error.set(null);
    this.deleteError.set(null);
    this.success.set(null);
    this.pendingDelete.set(record);
    this.deleteDialog?.nativeElement.showModal();
  }

  cancelDelete(): void {
    if (this.deletingId()) return;
    this.closeDeleteDialog();
  }

  onDeleteDialogCancel(event: Event): void {
    event.preventDefault();
    this.cancelDelete();
  }

  deleteConfirmed(): void {
    const record = this.pendingDelete();
    if (!record || this.deletingId()) return;

    this.deleteError.set(null);
    this.success.set(null);
    this.deletingId.set(record.id);
    this.resumes.delete(record.id).pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.deletingId.set(null)),
    ).subscribe({
      next: () => {
        this.records.update((records) => records.filter((item) => item.id !== record.id));
        this.success.set(
          `${record.original_filename || 'Resume PDF'} was deleted from your history.`,
        );
        this.closeDeleteDialog();
      },
      error: (error: unknown) => {
        this.deleteError.set(apiErrorMessage(error));
        this.closeDeleteDialog();
      },
    });
  }

  private closeDeleteDialog(): void {
    const dialog = this.deleteDialog?.nativeElement;
    if (dialog?.open) dialog.close();
    this.pendingDelete.set(null);
  }
}
