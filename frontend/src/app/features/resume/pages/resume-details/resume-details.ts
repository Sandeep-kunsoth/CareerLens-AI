import { AsyncPipe } from '@angular/common';
import { Component, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { catchError, map, of, startWith, switchMap } from 'rxjs';

import { apiErrorMessage } from '../../../../core/utils/api-error';
import { ResumeService } from '../../services/resume.service';

@Component({
  selector: 'app-resume-details',
  imports: [AsyncPipe, RouterLink],
  templateUrl: './resume-details.html',
})
export class ResumeDetails {
  private readonly resumes = inject(ResumeService);
  readonly result = inject(ActivatedRoute).paramMap.pipe(
    switchMap((params) => this.resumes.get(params.get('id')!).pipe(
      map((analysis) => ({ analysis, error: null })),
      catchError((error: unknown) => of({ analysis: null, error: apiErrorMessage(error) })),
      startWith(null),
    )),
  );
}
