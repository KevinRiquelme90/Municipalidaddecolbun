import { Injectable, signal } from '@angular/core';

export type AlertKind = 'success' | 'error' | 'warning' | 'info';
export interface AppAlert { kind: AlertKind; message: string }

@Injectable({ providedIn: 'root' })
export class AlertService {
  readonly current = signal<AppAlert | null>(null);
  show(kind: AlertKind, message: string): void { this.current.set({ kind, message }); }
  dismiss(): void { this.current.set(null); }
}
