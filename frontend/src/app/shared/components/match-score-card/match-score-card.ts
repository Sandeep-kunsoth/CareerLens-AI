import { Component, input } from '@angular/core';
import { PercentagePipe } from '../../pipes/percentage.pipe';

@Component({
  selector: 'app-match-score-card',
  imports: [PercentagePipe],
  templateUrl: './match-score-card.html',
})
export class MatchScoreCard {
  readonly score = input.required<number>();
}
