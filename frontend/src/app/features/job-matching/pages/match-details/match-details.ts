import { AsyncPipe } from '@angular/common';
import { Component, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { catchError, map, of, startWith, switchMap } from 'rxjs';

import { apiErrorMessage } from '../../../../core/utils/api-error';
import { JobCard } from '../../components/job-card/job-card';
import { MatchingService } from '../../services/matching.service';

@Component({
  selector: 'app-match-details',
  imports: [AsyncPipe, JobCard, RouterLink],
  styleUrl: './match-details.scss',
  templateUrl: './match-details.html',
})
export class MatchDetails {
  private readonly matching = inject(MatchingService);
  readonly result = inject(ActivatedRoute).paramMap.pipe(
    switchMap((params) => this.matching.getMatch(params.get('id')!).pipe(
      map((results) => ({ results, error: null })),
      catchError((error: unknown) => of({ results: null, error: apiErrorMessage(error) })),
      startWith(null),
    )),
  );
}
