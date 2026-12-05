import { ValidatorFn } from '@angular/forms';

export const strongPassword: ValidatorFn = (control) => {
  const password = String(control.value ?? '');
  const groups = [
    /[a-z]/.test(password),
    /[A-Z]/.test(password),
    /\d/.test(password),
    /[^a-zA-Z0-9]/.test(password),
  ].filter(Boolean).length;
  return password.length >= 12 && groups >= 3 ? null : { weakPassword: true };
};

export function matchingPasswords(password: string, confirmation: string): ValidatorFn {
  return (group) =>
    group.get(password)?.value === group.get(confirmation)?.value ? null : { passwordMismatch: true };
}
