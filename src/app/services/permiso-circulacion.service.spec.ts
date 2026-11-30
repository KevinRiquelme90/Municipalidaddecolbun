import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { PermisoCirculacionService } from './permiso-circulacion.service';

describe('PermisoCirculacionService', () => {
  let service: PermisoCirculacionService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    service = TestBed.inject(PermisoCirculacionService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('searches clients through the API and returns database records', () => {
    let names: string[] = [];
    service.buscarClientes('María').subscribe((clients) => { names = clients.map((client) => client.name); });
    const request = http.expectOne((item) => item.url.endsWith('/clients') && item.params.get('q') === 'María');
    expect(request.request.method).toBe('GET');
    request.flush([{ id: 1, rut: '11.111.111-1', name: 'María Ruiz', email: 'maria@example.test', municipalityId: 1, municipalityName: 'Colbún' }]);
    expect(names).toEqual(['María Ruiz']);
  });

  it('sends selected vehicle ids and period for backend quotation', () => {
    service.cotizar(3, [8, 9], '2026').subscribe();
    const request = http.expectOne('http://localhost:8000/quotes');
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({ client_id: 3, vehicle_ids: [8, 9], period: '2026' });
    request.flush({ id: 'quote-1', clientId: 3, municipalityId: 1, period: '2026', lines: [], total: 0, createdAt: '', expiresAt: '', consumed: false });
  });

  it('uses unique request keys for purchase and installment payment writes', () => {
    service.crearCompra('quote-1', 'two_installments', 'purchase-key-0001').subscribe();
    const purchase = http.expectOne('http://localhost:8000/purchases');
    expect(purchase.request.body).toEqual({ quote_id: 'quote-1', plan: 'two_installments', idempotency_key: 'purchase-key-0001' });
    purchase.flush({ id: 2 });

    service.pagarCuota(2, 5, 10000, 'payment-key-0001').subscribe();
    const payment = http.expectOne('http://localhost:8000/purchases/2/payments');
    expect(payment.request.body).toEqual({ installment_id: 5, amount: 10000, idempotency_key: 'payment-key-0001' });
    payment.flush({ id: 2 });
  });

  it('normalizes plates before using a plate lookup', () => {
    expect(service.normalizarPatente(' ab-cd 12 ')).toBe('ABCD12');
  });
});
