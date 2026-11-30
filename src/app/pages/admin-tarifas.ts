import { Component, OnInit } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { MunicipalityRecord, SurchargeRecord, TariffHistoryRecord, TariffRecord } from '../models/permit-api';
import { AlertService } from '../services/alert.service';
import { PermisoCirculacionService } from '../services/permiso-circulacion.service';

@Component({
  selector: 'app-admin-tarifas',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './admin-tarifas.html',
  styleUrl: '../css/permiso-flow.css',
})
export class AdminTarifas implements OnInit {
  municipalities: MunicipalityRecord[] = [];
  tariffs: TariffRecord[] = [];
  tariffHistory: TariffHistoryRecord[] = [];
  surcharges: SurchargeRecord[] = [];
  adminKey = new FormControl('', { nonNullable: true, validators: [Validators.required] });
  tariffForm = new FormGroup({
    municipalityId: new FormControl(0, { nonNullable: true, validators: [Validators.required, Validators.min(1)] }),
    period: new FormControl('2026', { nonNullable: true, validators: [Validators.required, Validators.pattern(/^\d{4}$/)] }),
    vehicleType: new FormControl('Sedan', { nonNullable: true, validators: [Validators.required] }),
    baseAmount: new FormControl(0, { nonNullable: true, validators: [Validators.required, Validators.min(1)] }),
    active: new FormControl(true, { nonNullable: true }),
  });
  surchargeForm = new FormGroup({
    municipalityId: new FormControl(0, { nonNullable: true, validators: [Validators.required, Validators.min(1)] }),
    period: new FormControl('2026', { nonNullable: true, validators: [Validators.required, Validators.pattern(/^\d{4}$/)] }),
    description: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.minLength(3)] }),
    amount: new FormControl(0, { nonNullable: true, validators: [Validators.required, Validators.min(1)] }),
    isPercentage: new FormControl(false, { nonNullable: true }),
    active: new FormControl(true, { nonNullable: true }),
    validFrom: new FormControl('', { nonNullable: true }),
    validTo: new FormControl('', { nonNullable: true }),
  });
  busy = false;

  constructor(private readonly permits: PermisoCirculacionService, private readonly alerts: AlertService) {}

  ngOnInit(): void {
    this.permits.municipalidades().subscribe({ next: (rows) => {
      this.municipalities = rows;
      const id = rows[0]?.id ?? 0;
      this.tariffForm.controls.municipalityId.setValue(id);
      this.surchargeForm.controls.municipalityId.setValue(id);
      this.refresh();
    } });
  }

  refresh(): void {
    const municipalityId = Number(this.tariffForm.controls.municipalityId.value || this.surchargeForm.controls.municipalityId.value);
    const period = this.tariffForm.controls.period.value;
    this.permits.tarifas(municipalityId || undefined, period).subscribe({ next: (rows) => { this.tariffs = rows; } });
    this.permits.historialTarifas(municipalityId || undefined, period).subscribe({ next: (rows) => { this.tariffHistory = rows; } });
    this.permits.cargos(municipalityId || undefined, period).subscribe({ next: (rows) => { this.surcharges = rows; } });
  }

  selectMunicipality(event: Event): void {
    const id = Number((event.target as HTMLSelectElement).value);
    this.tariffForm.controls.municipalityId.setValue(id);
    this.surchargeForm.controls.municipalityId.setValue(id);
    this.refresh();
  }

  editTariff(item: TariffRecord): void {
    this.tariffForm.setValue({ municipalityId: item.municipalityId, period: item.period, vehicleType: item.vehicleType, baseAmount: item.baseAmount, active: item.active });
  }

  saveTariff(): void {
    if (this.adminKey.invalid || this.tariffForm.invalid) {
      this.adminKey.markAsTouched();
      this.tariffForm.markAllAsTouched();
      return;
    }
    const value = this.tariffForm.getRawValue();
    this.busy = true;
    this.permits.guardarTarifa({ ...value, municipalityId: Number(value.municipalityId), baseAmount: Number(value.baseAmount) }, this.adminKey.value).subscribe({
      next: () => { this.busy = false; this.alerts.show('success', 'La tarifa municipal se guardó correctamente.'); this.refresh(); },
      error: () => { this.busy = false; },
    });
  }

  saveSurcharge(): void {
    if (this.adminKey.invalid || this.surchargeForm.invalid) {
      this.adminKey.markAsTouched();
      this.surchargeForm.markAllAsTouched();
      return;
    }
    const value = this.surchargeForm.getRawValue();
    this.busy = true;
    const validFrom = value.validFrom ? `${value.validFrom}T00:00:00Z` : null;
    const validTo = value.validTo ? `${value.validTo}T23:59:59Z` : null;
    this.permits.crearCargo({ ...value, municipalityId: Number(value.municipalityId), amount: Number(value.amount), validFrom, validTo }, this.adminKey.value).subscribe({
      next: () => { this.busy = false; this.alerts.show('success', 'El cargo adicional quedó registrado.'); this.surchargeForm.controls.description.setValue(''); this.refresh(); },
      error: () => { this.busy = false; },
    });
  }

  toggleSurcharge(item: SurchargeRecord): void {
    if (this.adminKey.invalid) { this.adminKey.markAsTouched(); return; }
    const { id, ...payload } = item;
    this.busy = true;
    this.permits.actualizarCargo(id, { ...payload, active: !item.active }, this.adminKey.value).subscribe({
      next: () => { this.busy = false; this.alerts.show('success', `El cargo quedó ${item.active ? 'inactivo' : 'activo'}.`); this.refresh(); },
      error: () => { this.busy = false; },
    });
  }
}
