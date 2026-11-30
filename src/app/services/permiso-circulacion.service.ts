import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { ClientRecord, MunicipalityRecord, PurchaseRecord, QuoteRecord, ReceiptRecord, SurchargeRecord, TariffHistoryRecord, TariffRecord, VehicleRecord } from '../models/permit-api';
import { API_BASE_URL } from './api-url.token';

@Injectable({ providedIn: 'root' })
export class PermisoCirculacionService {
  private readonly apiUrl = inject(API_BASE_URL);
  constructor(private readonly http: HttpClient) {}
  normalizarPatente(patente: string): string { return patente.replace(/[^A-Z0-9]/gi, '').toUpperCase(); }
  buscarClientes(query = ''): Observable<ClientRecord[]> {
    return this.http.get<ClientRecord[]>(`${this.apiUrl}/clients`, { params: new HttpParams().set('q', query) });
  }
  consultarCliente(id: number): Observable<ClientRecord> { return this.http.get<ClientRecord>(`${this.apiUrl}/clients/${id}`); }
  consultarVehiculos(clientId: number, period: string): Observable<VehicleRecord[]> {
    return this.http.get<VehicleRecord[]>(`${this.apiUrl}/clients/${clientId}/vehicles`, { params: new HttpParams().set('period', period) });
  }
  consultarVehiculoPorPatente(plate: string, period: string): Observable<VehicleRecord> {
    return this.http.get<VehicleRecord>(`${this.apiUrl}/vehicles/by-plate/${this.normalizarPatente(plate)}`, { params: new HttpParams().set('period', period) });
  }
  cotizar(clientId: number, vehicleIds: number[], period: string): Observable<QuoteRecord> {
    return this.http.post<QuoteRecord>(`${this.apiUrl}/quotes`, { client_id: clientId, vehicle_ids: vehicleIds, period });
  }
  crearCompra(quoteId: string, plan: 'full' | 'two_installments', idempotencyKey: string = crypto.randomUUID()): Observable<PurchaseRecord> {
    return this.http.post<PurchaseRecord>(`${this.apiUrl}/purchases`, { quote_id: quoteId, plan, idempotency_key: idempotencyKey });
  }
  pagarCuota(purchaseId: number, installmentId: number, amount: number, idempotencyKey: string = crypto.randomUUID()): Observable<PurchaseRecord> {
    return this.http.post<PurchaseRecord>(`${this.apiUrl}/purchases/${purchaseId}/payments`, { installment_id: installmentId, amount, idempotency_key: idempotencyKey });
  }
  historial(clientId?: number): Observable<PurchaseRecord[]> {
    let params = new HttpParams();
    if (clientId !== undefined) params = params.set('client_id', clientId);
    return this.http.get<PurchaseRecord[]>(`${this.apiUrl}/purchases`, { params });
  }
  consultarCompra(id: number): Observable<PurchaseRecord> { return this.http.get<PurchaseRecord>(`${this.apiUrl}/purchases/${id}`); }
  consultarComprobante(paymentId: number): Observable<ReceiptRecord> { return this.http.get<ReceiptRecord>(`${this.apiUrl}/receipts/${paymentId}`); }
  descargarPdf(paymentId: number): Observable<Blob> { return this.http.get(`${this.apiUrl}/receipts/${paymentId}/pdf`, { responseType: 'blob' }); }
  municipalidades(): Observable<MunicipalityRecord[]> { return this.http.get<MunicipalityRecord[]>(`${this.apiUrl}/municipalities`); }
  tarifas(municipalityId?: number, period?: string): Observable<TariffRecord[]> {
    let params = new HttpParams();
    if (municipalityId !== undefined) params = params.set('municipality_id', municipalityId);
    if (period) params = params.set('period', period);
    return this.http.get<TariffRecord[]>(`${this.apiUrl}/tariffs`, { params });
  }
  historialTarifas(municipalityId?: number, period?: string): Observable<TariffHistoryRecord[]> {
    let params = new HttpParams();
    if (municipalityId !== undefined) params = params.set('municipality_id', municipalityId);
    if (period) params = params.set('period', period);
    return this.http.get<TariffHistoryRecord[]>(`${this.apiUrl}/tariffs/history`, { params });
  }
  guardarTarifa(body: Omit<TariffRecord, 'id'>, adminKey: string): Observable<TariffRecord> {
    const request = { municipality_id: body.municipalityId, period: body.period, vehicle_type: body.vehicleType, base_amount: body.baseAmount, active: body.active };
    return this.http.post<TariffRecord>(`${this.apiUrl}/admin/tariffs`, request, { headers: { 'X-Admin-Key': adminKey } });
  }
  cargos(municipalityId?: number, period?: string): Observable<SurchargeRecord[]> {
    let params = new HttpParams();
    if (municipalityId !== undefined) params = params.set('municipality_id', municipalityId);
    if (period) params = params.set('period', period);
    return this.http.get<SurchargeRecord[]>(`${this.apiUrl}/surcharges`, { params });
  }
  crearCargo(body: Omit<SurchargeRecord, 'id'>, adminKey: string): Observable<SurchargeRecord> {
    const request = { municipality_id: body.municipalityId, period: body.period, description: body.description, amount: body.amount, is_percentage: body.isPercentage, active: body.active, valid_from: body.validFrom, valid_to: body.validTo };
    return this.http.post<SurchargeRecord>(`${this.apiUrl}/admin/surcharges`, request, { headers: { 'X-Admin-Key': adminKey } });
  }
  actualizarCargo(id: number, body: Omit<SurchargeRecord, 'id'>, adminKey: string): Observable<SurchargeRecord> {
    const request = { municipality_id: body.municipalityId, period: body.period, description: body.description, amount: body.amount, is_percentage: body.isPercentage, active: body.active, valid_from: body.validFrom, valid_to: body.validTo };
    return this.http.put<SurchargeRecord>(`${this.apiUrl}/admin/surcharges/${id}`, request, { headers: { 'X-Admin-Key': adminKey } });
  }
}
