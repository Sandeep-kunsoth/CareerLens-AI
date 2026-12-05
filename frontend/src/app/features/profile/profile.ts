import { Component, inject, OnInit, signal } from '@angular/core';
import { DatePipe } from '@angular/common';

import { AuthService } from '../../core/services/auth.service';
import { apiErrorMessage } from '../../core/utils/api-error';
import { User } from '../../core/models/user.model';
import { ProfileService } from './profile.service';

@Component({
  selector: 'app-profile',
  imports: [DatePipe],
  styleUrl: './profile.scss',
  templateUrl: './profile.html',
})
export class Profile implements OnInit {
  private readonly profileService = inject(ProfileService);
  readonly auth = inject(AuthService);
  readonly profile = signal<User | null>(this.auth.user());
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.loading.set(true);
    this.profileService.getProfile().subscribe({
      next: (profile) => this.profile.set(profile),
      error: (error: unknown) => {
        this.error.set(apiErrorMessage(error));
        this.loading.set(false);
      },
      complete: () => this.loading.set(false),
    });
  }
}
