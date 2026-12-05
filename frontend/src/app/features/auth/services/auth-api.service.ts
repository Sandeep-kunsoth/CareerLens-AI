import { inject, Injectable } from '@angular/core';

import { ApiService } from '../../../core/services/api.service';
import { TokenResponse, User } from '../../../core/models/user.model';

@Injectable({ providedIn: 'root' })
export class AuthApiService {
  private readonly api = inject(ApiService);

  login(email: string, password: string) {
    return this.api.post<TokenResponse>('/api/v1/auth/login', { email, password });
  }

  register(fullName: string, email: string, password: string) {
    return this.api.post<User>('/api/v1/auth/register', {
      full_name: fullName,
      email,
      password,
    });
  }

  me() {
    return this.api.get<User>('/api/v1/auth/me');
  }
}
