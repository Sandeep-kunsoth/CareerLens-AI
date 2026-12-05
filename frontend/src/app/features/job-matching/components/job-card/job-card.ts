import { DecimalPipe } from '@angular/common';
import { Component, input } from '@angular/core';

import { JobMatchResult } from '../../models/match.model';

@Component({
  selector: 'app-job-card',
  imports: [DecimalPipe],
  templateUrl: './job-card.html',
})
export class JobCard {
  readonly result = input.required<JobMatchResult>();
}
