import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';

import { AuthState } from '../../state/auth.state';
import { CareerWorkspaceService } from '../services/career-workspace.service';

export const errorInterceptor: HttpInterceptorFn = (request, next) => {
  const auth = inject(AuthState);
  const workspace = inject(CareerWorkspaceService);
  const router = inject(Router);
  const authorization = request.headers.get('Authorization');

  return next(request).pipe(
    catchError((error: unknown) => {
      const isAuthSubmission = request.url.includes('/auth/login')
        || request.url.includes('/auth/register');
      if (
        error instanceof HttpErrorResponse && error.status === 401 && !isAuthSubmission
        && authorization && authorization === `Bearer ${auth.token()}`
      ) {
        auth.clearSession();
        workspace.clear();
        void router.navigate(['/login'], { queryParams: { returnUrl: router.url } });
      }
      return throwError(() => error);
    }),
  );
};
