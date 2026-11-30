import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { IonBadge, IonButton, IonCard, IonCardContent, IonCardHeader, IonCardTitle, IonContent, IonHeader, IonItem, IonLabel, IonList, IonSearchbar, IonTitle, IonToolbar } from '@ionic/angular';

import { ClientRecord, PurchaseRecord, VehicleRecord } from '../../../../src/app/models/permit-api';
import { AlertService } from '../../../../src/app/services/alert.service';
import { LoadingService } from '../../../../src/app/services/loading.service';
import { LogService } from '../../../../src/app/services/log.service';
import { PermisoCirculacionService } from '../../../../src/app/services/permiso-circulacion.service';

@Component({
  selector: 'app-mobile-dashboard',
  standalone: true,
  imports: [FormsModule, IonBadge, IonButton, IonCard, IonCardContent, IonCardHeader, IonCardTitle, IonContent, IonHeader, IonItem, IonLabel, IonList, IonSearchbar, IonTitle, IonToolbar],
  templateUrl: './mobile-dashboard.html',
  styleUrl: './mobile-dashboard.css',
})
export class MobileDashboard {
  readonly loading = inject(LoadingService).isLoading;
  query = '';
  clients: ClientRecord[] = [];
  selectedClient?: ClientRecord;
  vehicles: VehicleRecord[] = [];
  purchases: PurchaseRecord[] = [];
  period = '2026';
  error = '';

  constructor(private readonly permits: PermisoCirculacionService, readonly alerts: AlertService, private readonly logs: LogService) {}

  dismissAlert(): void { this.alerts.dismiss(); }

  search(): void {
    this.error = '';
    this.permits.buscarClientes(this.query.trim()).subscribe({
      next: (rows) => { this.clients = rows; this.logs.info('mobile_client_search', { resultCount: rows.length }); },
      error: () => { this.error = 'No fue posible consultar la API municipal.'; },
    });
  }

  openClient(client: ClientRecord): void {
    this.selectedClient = client;
    this.clients = [];
    this.permits.consultarVehiculos(client.id, this.period).subscribe({
      next: (rows) => { this.vehicles = rows; this.alerts.show('success', `Se recuperaron ${rows.length} vehículos para ${client.name}.`); },
      error: () => { this.error = 'No fue posible consultar los vehículos del cliente.'; },
    });
    this.permits.historial(client.id).subscribe({ next: (rows) => { this.purchases = rows; } });
  }

  status(status: VehicleRecord['permitStatus']): string {
    return status === 'paid' ? 'Pagado' : status === 'partially_paid' ? 'Saldo pendiente' : 'Pendiente';
  }

  statusColor(status: VehicleRecord['permitStatus']): string {
    return status === 'paid' ? 'success' : status === 'partially_paid' ? 'warning' : 'medium';
  }

  formatMoney(value: number): string {
    return new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP', maximumFractionDigits: 0 }).format(value);
  }

  async shareReceipt(paymentId: number): Promise<void> {
    this.permits.descargarPdf(paymentId).subscribe({
      next: async (pdf) => {
        const url = URL.createObjectURL(pdf);
        const link = document.createElement('a');
        link.href = url;
        link.download = `comprobante-${paymentId}.pdf`;
        link.click();
        URL.revokeObjectURL(url);
        this.alerts.show('success', 'Comprobante descargado desde la API municipal.');
      },
      error: () => { this.error = 'No fue posible descargar el comprobante.'; },
    });
  }
}
