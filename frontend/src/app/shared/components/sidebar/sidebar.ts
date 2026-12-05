import { Component } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

@Component({
  selector: 'app-sidebar',
  imports: [RouterLink, RouterLinkActive],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.scss',
})
export class Sidebar {
  readonly links = [
    { path: '/dashboard', label: 'Overview' },
    { path: '/dashboard/resumes', label: 'Resumes' },
    { path: '/dashboard/ats-checker', label: 'ATS Resume Checker' },
    { path: '/dashboard/matching', label: 'Job matching' },
    { path: '/dashboard/simulator', label: 'Skill simulator' },
    { path: '/dashboard/skills', label: 'Skill tracking' },
    { path: '/dashboard/roadmap', label: 'Career roadmap' },
    { path: '/dashboard/assistant', label: 'AI assistant' },
    { path: '/dashboard/profile', label: 'Profile' },
  ];
}
