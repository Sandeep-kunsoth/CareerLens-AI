import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { RouterOutlet } from '@angular/router';

import { DashboardService } from '../../features/dashboard/dashboard.service';
import { Footer } from '../../shared/components/footer/footer';
import { Navbar } from '../../shared/components/navbar/navbar';
import { Sidebar } from '../../shared/components/sidebar/sidebar';

@Component({
  selector: 'app-dashboard-layout',
  imports: [RouterOutlet, Navbar, Footer, Sidebar],
  templateUrl: './dashboard-layout.html',
  styleUrl: './dashboard-layout.scss',
})
export class DashboardLayout {
  private readonly dashboard = inject(DashboardService);
  private readonly destroyRef = inject(DestroyRef);
  readonly workspaceError = this.dashboard.error;
  readonly retrying = signal(false);

  retry(): void {
    this.retrying.set(true);
    this.dashboard.restore().pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      complete: () => this.retrying.set(false),
    });
  }
}
