import { HttpErrorResponse } from '@angular/common/http';

export function apiErrorMessage(error: unknown): string {
  if (!(error instanceof HttpErrorResponse)) {
    return 'Something went wrong. Please try again.';
  }

  const detail: unknown = error.error?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item: unknown) => {
        if (typeof item !== 'object' || item === null || !('msg' in item)) return null;
        return typeof item.msg === 'string' ? item.msg : null;
      })
      .filter((message): message is string => message !== null);
    if (messages.length) return messages.join(' ');
  }

  if (error.status === 0) return 'Cannot reach the CareerLens API. Check that the backend is running.';
  if (error.status >= 500) return 'The service is temporarily unavailable. Please try again.';
  return 'The request could not be completed. Check the form and try again.';
}
