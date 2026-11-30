import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

import { PurchaseRecord } from '../models/permit-api';
import { PermisoCirculacionService } from '../services/permiso-circulacion.service';

@Component({
  selector: 'app-permiso-historial',
  imports: [RouterLink],
  templateUrl: './permiso-historial.html',
  styleUrl: '../css/permiso-flow.css',
})
export class PermisoHistorial {
  purchases: PurchaseRecord[] = [];
  error = '';
  busy = true;

  constructor(private readonly permits: PermisoCirculacionService) {
    this.permits.historial().subscribe({
      next: (rows) => { this.purchases = rows; this.busy = false; },
      error: () => { this.error = 'No fue posible recuperar el historial desde la API.'; this.busy = false; },
    });
  }

  formatMoney(amount: number): string {
    return new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP', maximumFractionDigits: 0 }).format(amount);
  }

  formatDate(value: string): string {
    return new Intl.DateTimeFormat('es-CL', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(value));
  }

  statusLabel(status: PurchaseRecord['status']): string {
    return status === 'paid' ? 'Pagado' : status === 'partially_paid' ? 'Parcialmente pagado' : 'Pendiente';
  }
}
