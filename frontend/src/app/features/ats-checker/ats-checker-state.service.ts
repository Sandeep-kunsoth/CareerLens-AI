import { Injectable, signal } from '@angular/core';

import { ATSCheckResult } from './ats-checker.model';

@Injectable({ providedIn: 'root' })
export class AtsCheckerState {
  readonly result = signal<ATSCheckResult | null>(null);

  setResult(result: ATSCheckResult): void {
    this.result.set(result);
  }

  clear(): void {
    this.result.set(null);
  }
}
