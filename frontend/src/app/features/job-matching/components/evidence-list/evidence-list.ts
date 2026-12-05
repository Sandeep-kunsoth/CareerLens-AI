import { Component, input } from '@angular/core';

@Component({
  selector: 'app-evidence-list',
  templateUrl: './evidence-list.html',
})
export class EvidenceList {
  readonly items = input.required<readonly string[]>();
}
