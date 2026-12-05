// Runtime validation coverage for authentication form and API behavior.
import '@angular/compiler';

import { HttpErrorResponse } from '@angular/common/http';
import { Injector, runInInjectionContext } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { of, throwError } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';

import { ApiService } from '../../core/services/api.service';
import { AuthService } from '../../core/services/auth.service';
import { Login } from './pages/login/login';
import { Register } from './pages/register/register';
import { AuthApiService } from './services/auth-api.service';

function createInInjectionContext<T>(
  providers: Parameters<typeof Injector.create>[0]['providers'],
  factory: () => T,
): T {
  const injector = Injector.create({ providers });
  return runInInjectionContext(injector, factory);
}

describe('authentication forms', () => {
  it('reveals and hides the login password without changing its value', () => {
    const component = createInInjectionContext(
      [
        { provide: AuthService, useValue: { login: vi.fn() } },
        { provide: Router, useValue: { navigateByUrl: vi.fn() } },
        {
          provide: ActivatedRoute,
          useValue: { snapshot: { queryParamMap: { get: () => null } } },
        },
      ],
      () => new Login(),
    );
    component.form.controls.password.setValue('SecureFlow!1234');

    expect(component.passwordVisible()).toBe(false);
    component.togglePasswordVisibility();
    expect(component.passwordVisible()).toBe(true);
    expect(component.form.controls.password.value).toBe('SecureFlow!1234');
    component.togglePasswordVisibility();
    expect(component.passwordVisible()).toBe(false);
  });

  it('toggles registration and confirmation password visibility independently', () => {
    const component = createInInjectionContext(
      [
        { provide: AuthService, useValue: { register: vi.fn() } },
        { provide: Router, useValue: { navigate: vi.fn() } },
      ],
      () => new Register(),
    );

    expect(component.passwordVisible()).toBe(false);
    expect(component.confirmationVisible()).toBe(false);
    component.togglePasswordVisibility();
    expect(component.passwordVisible()).toBe(true);
    expect(component.confirmationVisible()).toBe(false);
    component.toggleConfirmationVisibility();
    expect(component.passwordVisible()).toBe(true);
    expect(component.confirmationVisible()).toBe(true);
    component.togglePasswordVisibility();
    expect(component.passwordVisible()).toBe(false);
    expect(component.confirmationVisible()).toBe(true);
  });

  it('rejects whitespace-only names before sending a registration request', () => {
    const register = vi.fn();
    const component = createInInjectionContext(
      [
        { provide: AuthService, useValue: { register } },
        { provide: Router, useValue: { navigate: vi.fn() } },
      ],
      () => new Register(),
    );

    component.form.controls.fullName.setValue('   ');
    component.submit();

    expect(component.form.controls.fullName.hasError('pattern')).toBe(true);
    expect(register).not.toHaveBeenCalled();
  });

  it('normalizes registration values and navigates to the authenticated dashboard', () => {
    const register = vi.fn().mockReturnValue(of({ id: 'user-id' }));
    const navigate = vi.fn();
    const component = createInInjectionContext(
      [
        { provide: AuthService, useValue: { register } },
        { provide: Router, useValue: { navigate } },
      ],
      () => new Register(),
    );

    component.form.setValue({
      fullName: ' CareerLens User ',
      email: 'USER@example.com',
      password: 'SecureFlow!1234',
      confirmation: 'SecureFlow!1234',
    });
    component.submit();

    expect(register).toHaveBeenCalledWith(
      'CareerLens User',
      'user@example.com',
      'SecureFlow!1234',
    );
    expect(navigate).toHaveBeenCalledWith(['/dashboard']);
  });

  it('shows duplicate-email errors and re-enables registration after failure', () => {
    const register = vi.fn().mockReturnValue(throwError(() => new HttpErrorResponse({
      status: 409,
      error: { detail: 'An account with this email already exists.' },
    })));
    const component = createInInjectionContext(
      [
        { provide: AuthService, useValue: { register } },
        { provide: Router, useValue: { navigate: vi.fn() } },
      ],
      () => new Register(),
    );

    component.form.setValue({
      fullName: 'CareerLens User',
      email: 'user@example.com',
      password: 'SecureFlow!1234',
      confirmation: 'SecureFlow!1234',
    });
    component.submit();

    expect(component.error()).toBe('An account with this email already exists.');
    expect(component.submitting()).toBe(false);
  });

  it('shows login failures and re-enables the login form', () => {
    const login = vi.fn().mockReturnValue(throwError(() => new HttpErrorResponse({
      status: 401,
      error: { detail: 'Invalid email or password.' },
    })));
    const component = createInInjectionContext(
      [
        { provide: AuthService, useValue: { login } },
        { provide: Router, useValue: { navigateByUrl: vi.fn() } },
        {
          provide: ActivatedRoute,
          useValue: { snapshot: { queryParamMap: { get: () => null } } },
        },
      ],
      () => new Login(),
    );

    component.form.setValue({ email: 'USER@example.com', password: 'SecureFlow!1234' });
    component.submit();

    expect(login).toHaveBeenCalledWith('user@example.com', 'SecureFlow!1234');
    expect(component.error()).toBe('Invalid email or password.');
    expect(component.submitting()).toBe(false);
  });
});

describe('auth API contract', () => {
  it('sends backend field names and auth paths', () => {
    const post = vi.fn().mockReturnValue(of({}));
    const get = vi.fn().mockReturnValue(of({}));
    const service = createInInjectionContext(
      [{ provide: ApiService, useValue: { post, get } }],
      () => new AuthApiService(),
    );

    service.register('CareerLens User', 'user@example.com', 'SecureFlow!1234');
    service.login('user@example.com', 'SecureFlow!1234');
    service.me();

    expect(post).toHaveBeenNthCalledWith(
      1,
      '/api/v1/auth/register',
      {
        full_name: 'CareerLens User',
        email: 'user@example.com',
        password: 'SecureFlow!1234',
      },
    );
    expect(post).toHaveBeenNthCalledWith(
      2,
      '/api/v1/auth/login',
      { email: 'user@example.com', password: 'SecureFlow!1234' },
    );
    expect(get).toHaveBeenCalledWith('/api/v1/auth/me');
  });
});
