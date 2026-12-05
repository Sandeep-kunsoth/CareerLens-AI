import { inject } from '@angular/core';
import { Routes } from '@angular/router';

import { DashboardLayout } from './layouts/dashboard-layout/dashboard-layout';
import { PublicLayout } from './layouts/public-layout/public-layout';
import { authGuard } from './core/guards/auth.guard';
import { guestGuard } from './core/guards/guest.guard';
import { DashboardService } from './features/dashboard/dashboard.service';

export const routes: Routes = [
  {
    path: '',
    component: PublicLayout,
    children: [
      { path: '', pathMatch: 'full', title: 'CareerLens AI', loadComponent: () => import('./features/home/home').then((m) => m.Home) },
      { path: 'login', canActivate: [guestGuard], title: 'Sign in', loadComponent: () => import('./features/auth/pages/login/login').then((m) => m.Login) },
      { path: 'register', canActivate: [guestGuard], title: 'Create an account', loadComponent: () => import('./features/auth/pages/register/register').then((m) => m.Register) },
    ],
  },
  {
    path: 'dashboard',
    canActivate: [authGuard],
    canActivateChild: [authGuard],
    resolve: { workspace: () => inject(DashboardService).restore() },
    component: DashboardLayout,
    children: [
      { path: '', pathMatch: 'full', title: 'Dashboard', loadComponent: () => import('./features/dashboard/dashboard').then((m) => m.Dashboard) },
      { path: 'resumes', pathMatch: 'full', title: 'Resumes', loadComponent: () => import('./features/resume/pages/resume-history/resume-history').then((m) => m.ResumeHistory) },
      { path: 'resumes/upload', title: 'Upload a resume', loadComponent: () => import('./features/resume/pages/resume-upload/resume-upload').then((m) => m.ResumeUpload) },
      { path: 'resumes/:id', title: 'Resume details', loadComponent: () => import('./features/resume/pages/resume-details/resume-details').then((m) => m.ResumeDetails) },
      { path: 'ats-checker', title: 'ATS Resume Checker', loadComponent: () => import('./features/ats-checker/ats-checker').then((m) => m.AtsChecker) },
      { path: 'matching', pathMatch: 'full', title: 'Job matching', loadComponent: () => import('./features/job-matching/pages/job-matching/job-matching').then((m) => m.JobMatching) },
      { path: 'matching/:id', title: 'Match details', loadComponent: () => import('./features/job-matching/pages/match-details/match-details').then((m) => m.MatchDetails) },
      { path: 'simulator', title: 'Skill simulator', loadComponent: () => import('./features/simulator/simulator').then((m) => m.Simulator) },
      { path: 'skills', title: 'Skill tracking', loadComponent: () => import('./features/skill-tracking/skill-tracking').then((m) => m.SkillTracking) },
      { path: 'roadmap', title: 'Career roadmap', loadComponent: () => import('./features/career-roadmap/career-roadmap').then((m) => m.CareerRoadmap) },
      { path: 'assistant', title: 'AI assistant', loadComponent: () => import('./features/ai-assistant/pages/assistant-chat/assistant-chat').then((m) => m.AssistantChat) },
      { path: 'profile', title: 'Profile', loadComponent: () => import('./features/profile/profile').then((m) => m.Profile) },
    ],
  },
  { path: '**', redirectTo: '' },
];
