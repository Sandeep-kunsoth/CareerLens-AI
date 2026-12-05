import { ValidatorFn } from '@angular/forms';

export function maxFileSize(maxBytes: number): ValidatorFn {
  return (control) => {
    const value: unknown = control.value;
    return value instanceof File && value.size > maxBytes ? { maxFileSize: { maxBytes } } : null;
  };
}
