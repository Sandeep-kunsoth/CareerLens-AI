import { inject, Injectable } from '@angular/core';
import { Observable, map, switchMap, tap } from 'rxjs';

import { User } from '../models/user.model';
import { CareerWorkspaceService } from './career-workspace.service';
import { AuthApiService } from '../../features/auth/services/auth-api.service';
import { AuthState } from '../../state/auth.state';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly state = inject(AuthState);
  private readonly api = inject(AuthApiService);
  private readonly workspace = inject(CareerWorkspaceService);
  readonly user = this.state.user;
  readonly token = this.state.token;

  login(email: string, password: string): Observable<User> {
    return this.api.login(email, password).pipe(
      tap((session) => {
        this.workspace.clear();
        this.state.setSession(session);
      }),
      map((session) => session.user),
    );
  }

  register(fullName: string, email: string, password: string): Observable<User> {
    return this.api.register(fullName, email, password).pipe(
      switchMap(() => this.login(email, password)),
    );
  }

  refreshProfile(): Observable<User> {
    return this.api.me().pipe(tap((user) => this.state.setUser(user)));
  }

  logout(): void {
    this.state.clearSession();
    this.workspace.clear();
  }
}
