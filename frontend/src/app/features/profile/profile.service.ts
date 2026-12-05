import { inject, Injectable } from '@angular/core';

import { AuthApiService } from '../auth/services/auth-api.service';

@Injectable({ providedIn: 'root' })
export class ProfileService {
  private readonly api = inject(AuthApiService);

  getProfile() {
    return this.api.me();
  }
}
