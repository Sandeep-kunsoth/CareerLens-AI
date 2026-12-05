import { Component, inject } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';

import { AuthService } from '../../core/services/auth.service';
import { CareerWorkspaceService } from '../../core/services/career-workspace.service';
import { AtsCheckerState } from '../ats-checker/ats-checker-state.service';
import { AtsScoreGauge } from '../ats-checker/ats-score-gauge';

@Component({
  selector: 'app-dashboard',
  imports: [DecimalPipe, RouterLink, AtsScoreGauge],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.scss',
})
export class Dashboard {
  readonly workspace = inject(CareerWorkspaceService);
  readonly user = inject(AuthService).user;
  readonly atsChecker = inject(AtsCheckerState);
}
