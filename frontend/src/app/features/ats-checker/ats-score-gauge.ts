import { Component, computed, input } from '@angular/core';

@Component({
  selector: 'app-ats-score-gauge',
  templateUrl: './ats-score-gauge.html',
  styleUrl: './ats-score-gauge.scss',
})
export class AtsScoreGauge {
  readonly score = input.required<number>();
  readonly compact = input(false);
  readonly dashArray = computed(() => `${this.score()} 100`);
}
