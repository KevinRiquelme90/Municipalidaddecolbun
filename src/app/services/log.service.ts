import { Injectable } from '@angular/core';

@Injectable({ providedIn: 'root' })
export class LogService {
  info(operation: string, context?: Record<string, unknown>): void {
    console.info('[Municipalidad]', { operation, at: new Date().toISOString(), ...context });
  }
  warn(operation: string, context?: Record<string, unknown>): void {
    console.warn('[Municipalidad]', { operation, at: new Date().toISOString(), ...context });
  }
  error(operation: string, context?: Record<string, unknown>): void {
    console.error('[Municipalidad]', { operation, at: new Date().toISOString(), ...context });
  }
}
