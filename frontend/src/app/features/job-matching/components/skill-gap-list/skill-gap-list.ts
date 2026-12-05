import { Component, input } from '@angular/core';

@Component({
  selector: 'app-skill-gap-list',
  templateUrl: './skill-gap-list.html',
})
export class SkillGapList {
  readonly items = input.required<readonly string[]>();
}
