import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, finalize, throwError } from 'rxjs';

import { AlertService } from './alert.service';
import { LoadingService } from './loading.service';
import { LogService } from './log.service';

export const apiFeedbackInterceptor: HttpInterceptorFn = (request, next) => {
  const loading = inject(LoadingService);
  const alerts = inject(AlertService);
  const logs = inject(LogService);
  loading.begin();
  logs.info('api_request', { method: request.method, path: request.urlWithParams });
  return next(request).pipe(
    catchError((error: unknown) => {
      const response = error instanceof HttpErrorResponse ? error : null;
      const detail = response?.error?.detail;
      const message = typeof detail === 'string' ? detail : response?.status === 0
        ? 'No se pudo conectar con la API. Comprueba que el backend esté iniciado.'
        : 'La solicitud no pudo completarse. Revisa los datos e inténtalo nuevamente.';
      logs.error('api_request_failed', { method: request.method, path: request.urlWithParams, status: response?.status });
      alerts.show('error', message);
      return throwError(() => error);
    }),
    finalize(() => loading.end()),
  );
};
