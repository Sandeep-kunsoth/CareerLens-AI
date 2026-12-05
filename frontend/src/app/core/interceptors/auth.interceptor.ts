import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';

import { environment } from '../../../environments/environment';
import { AuthState } from '../../state/auth.state';

export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const token = inject(AuthState).token();
  const isApiRequest = request.url.startsWith('/api/')
    || (environment.apiBaseUrl.length > 0 && request.url.startsWith(environment.apiBaseUrl));

  return token && isApiRequest
    ? next(request.clone({ setHeaders: { Authorization: `Bearer ${token}` } }))
    : next(request);
};
