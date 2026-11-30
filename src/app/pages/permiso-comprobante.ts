import { Component, OnInit } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { ReceiptRecord } from '../models/permit-api';
import { AlertService } from '../services/alert.service';
import { LogService } from '../services/log.service';
import { PermisoCirculacionService } from '../services/permiso-circulacion.service';

@Component({
  selector: 'app-permiso-comprobante',
  imports: [RouterLink],
  templateUrl: './permiso-comprobante.html',
  styleUrl: '../css/permiso-flow.css',
})
export class PermisoComprobante implements OnInit {
  receipt?: ReceiptRecord;
  error = '';
  downloading = false;

  constructor(
    private readonly route: ActivatedRoute,
    private readonly permits: PermisoCirculacionService,
    private readonly alerts: AlertService,
    private readonly logs: LogService,
  ) {}

  ngOnInit(): void {
    const paymentId = Number(this.route.snapshot.paramMap.get('id'));
    if (!Number.isInteger(paymentId) || paymentId < 1) {
      this.error = 'El identificador del comprobante no es válido.';
      return;
    }
    this.permits.consultarComprobante(paymentId).subscribe({
      next: (receipt) => { this.receipt = receipt; this.logs.info('receipt_loaded', { paymentId, folio: receipt.folio }); },
      error: () => { this.error = 'No existe un comprobante persistido para este pago.'; },
    });
  }

  formatMoney(value: number): string {
    return new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP', maximumFractionDigits: 0 }).format(value);
  }

  formatDate(value: string): string {
    return new Intl.DateTimeFormat('es-CL', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(value));
  }

  downloadPdf(): void {
    if (!this.receipt || this.downloading) return;
    this.downloading = true;
    this.permits.descargarPdf(this.receipt.id).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `${this.receipt!.folio}.pdf`;
        link.click();
        URL.revokeObjectURL(url);
        this.downloading = false;
        this.alerts.show('success', 'El PDF se generó desde el comprobante persistido.');
        this.logs.info('receipt_pdf_downloaded', { paymentId: this.receipt!.id });
      },
      error: () => { this.downloading = false; this.error = 'No fue posible generar el PDF del comprobante.'; },
    });
  }
}
