import { Component } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { ClientRecord, PurchaseRecord, QuoteRecord, VehicleRecord } from '../models/permit-api';
import { AlertService } from '../services/alert.service';
import { LogService } from '../services/log.service';
import { PermisoCirculacionService } from '../services/permiso-circulacion.service';

function isValidRut(value: string): boolean {
  const normalized = value.replace(/[.\s]/g, '').toUpperCase();
  const match = normalized.match(/^([0-9]+)-([0-9K])$/);
  if (!match) return false;
  const body = match[1];
  const expected = match[2];
  let factor = 2;
  let sum = 0;
  for (let index = body.length - 1; index >= 0; index -= 1) {
    sum += Number(body[index]) * factor;
    factor = factor === 7 ? 2 : factor + 1;
  }
  const digit = 11 - (sum % 11);
  const verifier = digit === 11 ? '0' : digit === 10 ? 'K' : String(digit);
  return verifier === expected;
}

@Component({
  selector: 'app-permiso-compra',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './permiso-compra.html',
  styleUrl: '../css/permiso-flow.css',
})
export class PermisoCompra {
  readonly searchForm = new FormGroup({
    query: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.minLength(2)] }),
  });
  get query(): FormControl<string> { return this.searchForm.controls.query; }
  readonly currentPeriod = '2026';
  clients: ClientRecord[] = [];
  selectedClient?: ClientRecord;
  vehicles: VehicleRecord[] = [];
  selectedVehicleIds = new Set<number>();
  quote?: QuoteRecord;
  purchases: PurchaseRecord[] = [];
  plan: 'full' | 'two_installments' = 'full';
  busy = false;
  searched = false;
  errorMessage = '';

  constructor(
    private readonly permits: PermisoCirculacionService,
    private readonly router: Router,
    private readonly alerts: AlertService,
    private readonly logs: LogService,
  ) {}

  searchClients(): void {
    this.errorMessage = '';
    this.searched = true;
    if (this.query.invalid) {
      this.query.markAsTouched();
      this.errorMessage = 'Escribe al menos dos caracteres para buscar por RUT, nombre o identificador.';
      return;
    }
    const raw = this.query.value.trim();
    if (/^[0-9.]+-[0-9kK]$/.test(raw) && !isValidRut(raw)) {
      this.errorMessage = 'El RUT ingresado no es válido. Revisa el dígito verificador.';
      return;
    }
    this.busy = true;
    this.permits.buscarClientes(raw).subscribe({
      next: (clients) => { this.clients = clients; this.busy = false; this.logs.info('client_search_completed', { count: clients.length }); },
      error: () => { this.busy = false; this.errorMessage = 'No fue posible buscar clientes. Verifica la conexión con la API.'; },
    });
  }

  selectClient(client: ClientRecord): void {
    this.selectedClient = client;
    this.clients = [];
    this.selectedVehicleIds.clear();
    this.quote = undefined;
    this.vehicles = [];
    this.purchases = [];
    this.busy = true;
    this.permits.consultarVehiculos(client.id, this.currentPeriod).subscribe({
      next: (vehicles) => { this.vehicles = vehicles; this.busy = false; },
      error: () => { this.busy = false; this.errorMessage = 'No fue posible consultar los vehículos del cliente.'; },
    });
    this.permits.historial(client.id).subscribe({ next: (items) => { this.purchases = items; } });
  }

  toggleVehicle(vehicle: VehicleRecord): void {
    if (!vehicle.complete || vehicle.permitStatus !== 'pending') return;
    this.quote = undefined;
    const next = new Set(this.selectedVehicleIds);
    if (next.has(vehicle.id)) next.delete(vehicle.id);
    else next.add(vehicle.id);
    this.selectedVehicleIds = next;
  }

  quoteSelection(): void {
    if (!this.selectedClient || this.selectedVehicleIds.size === 0) {
      this.errorMessage = 'Selecciona al menos un vehículo pendiente para cotizar.';
      return;
    }
    this.errorMessage = '';
    this.busy = true;
    this.permits.cotizar(this.selectedClient.id, [...this.selectedVehicleIds], this.currentPeriod).subscribe({
      next: (quote) => {
        this.quote = quote;
        this.busy = false;
        this.alerts.show('success', 'Cotización calculada con tarifas y cargos vigentes de la municipalidad.');
        this.logs.info('quote_completed', { quoteId: quote.id, vehicles: quote.lines.length, total: quote.total });
      },
      error: () => { this.busy = false; this.errorMessage = 'No se pudo calcular la cotización. Revisa la elegibilidad y las tarifas del período.'; },
    });
  }

  confirmPurchase(): void {
    if (!this.quote || this.busy) return;
    this.busy = true;
    this.permits.crearCompra(this.quote.id, this.plan).subscribe({
      next: (purchase) => {
        this.busy = false;
        this.logs.info('purchase_completed', { purchaseId: purchase.id, total: purchase.total, plan: purchase.paymentPlan });
        this.alerts.show('success', 'La compra y el primer pago quedaron registrados en la base de datos.');
        const payment = purchase.installments[0]?.payment;
        if (payment) void this.router.navigate(['/permiso-comprobante', payment.id]);
      },
      error: () => { this.busy = false; this.errorMessage = 'La compra no pudo confirmarse. La API rechazó la operación y no se informó como pagada.'; },
    });
  }

  payInstallment(purchase: PurchaseRecord, installmentId: number, amount: number): void {
    if (this.busy) return;
    this.busy = true;
    this.permits.pagarCuota(purchase.id, installmentId, amount).subscribe({
      next: (updated) => {
        this.busy = false;
        this.alerts.show('success', `Se registró el pago de la cuota. Saldo pendiente: ${this.formatMoney(updated.balance)}.`);
        const payment = updated.installments.find((item) => item.id === installmentId)?.payment;
        if (payment) void this.router.navigate(['/permiso-comprobante', payment.id]);
      },
      error: () => { this.busy = false; this.errorMessage = 'No se registró el pago. La cuota pudo estar pagada o el importe no coincide.'; },
    });
  }

  formatMoney(value: number): string {
    return new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP', maximumFractionDigits: 0 }).format(value);
  }

  formatDate(value: string): string {
    return new Intl.DateTimeFormat('es-CL', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(value));
  }

  firstInstallment(total: number): number { return Math.ceil(total / 2); }
  secondInstallment(total: number): number { return Math.floor(total / 2); }

  statusLabel(status: PurchaseRecord['status']): string {
    return status === 'paid' ? 'Pagado' : status === 'partially_paid' ? 'Parcialmente pagado' : 'Pendiente';
  }
}
