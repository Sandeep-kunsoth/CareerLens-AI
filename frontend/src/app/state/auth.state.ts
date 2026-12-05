import { Injectable, signal } from '@angular/core';

import { TokenResponse, User } from '../core/models/user.model';

@Injectable({ providedIn: 'root' })
export class AuthState {
  private readonly sessionKey = 'careerlens.session';
  private readonly initialSession = this.readSession();
  private readonly currentUser = signal<User | null>(this.initialSession?.user ?? null);
  private readonly accessToken = signal<string | null>(this.initialSession?.access_token ?? null);
  readonly user = this.currentUser.asReadonly();
  readonly token = this.accessToken.asReadonly();

  setSession(session: TokenResponse): void {
    this.currentUser.set(session.user);
    this.accessToken.set(session.access_token);
    if (typeof sessionStorage !== 'undefined') {
      sessionStorage.setItem(this.sessionKey, JSON.stringify(session));
    }
  }

  setUser(user: User | null): void {
    this.currentUser.set(user);
  }

  clearSession(): void {
    this.currentUser.set(null);
    this.accessToken.set(null);
    if (typeof sessionStorage !== 'undefined') {
      sessionStorage.removeItem(this.sessionKey);
    }
  }

  private readSession(): TokenResponse | null {
    if (typeof sessionStorage === 'undefined') return null;
    const serialized = sessionStorage.getItem(this.sessionKey);
    if (!serialized) return null;

    try {
      const session = JSON.parse(serialized) as TokenResponse;
      return typeof session.access_token === 'string' && session.user?.id
        ? session
        : null;
    } catch {
      sessionStorage.removeItem(this.sessionKey);
      return null;
    }
  }
}
