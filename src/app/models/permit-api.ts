export interface ClientRecord {
  id: number;
  rut: string;
  name: string;
  email: string;
  municipalityId: number;
  municipalityName: string;
}

export interface VehicleRecord {
  id: number;
  clientId: number;
  municipalityId: number;
  municipalityName: string;
  plate: string;
  vehicleType: string;
  brand: string;
  model: string;
  year: number;
  complete: boolean;
  permitStatus: 'pending' | 'partially_paid' | 'paid';
  purchaseId: number | null;
  period: string;
  clientName?: string;
  clientRut?: string;
}

export interface QuoteLine {
  vehicleId: number;
  plate: string;
  vehicleType: string;
  brand: string;
  model: string;
  year: number;
  baseAmount: number;
  surcharges: Array<{ description: string; amount: number; isPercentage: boolean }>;
  total: number;
}

export interface QuoteRecord {
  id: string;
  clientId: number;
  municipalityId: number;
  period: string;
  lines: QuoteLine[];
  total: number;
  createdAt: string;
  expiresAt: string;
  consumed: boolean;
}

export interface InstallmentRecord {
  id: number;
  number: number;
  amount: number;
  status: 'pending' | 'paid';
  paidAt: string | null;
  payment: { id: number; folio: string; amount: number; paidAt: string; installmentId: number } | null;
}

export interface PurchaseRecord {
  id: number;
  clientId: number;
  municipalityId: number;
  period: string;
  paymentPlan: 'full' | 'two_installments';
  total: number;
  amountPaid: number;
  balance: number;
  status: 'pending' | 'partially_paid' | 'paid';
  createdAt: string;
  details: QuoteLine[];
  installments: InstallmentRecord[];
}

export interface ReceiptRecord {
  id: number;
  folio: string;
  amount: number;
  paidAt: string;
  installmentNumber: number;
  installmentCount: number;
  purchaseId: number;
  total: number;
  amountPaid: number;
  balance: number;
  period: string;
  paymentPlan: string;
  clientName: string;
  clientRut: string;
  municipalityName: string;
  vehicles: Array<{ plate: string; brand: string; model: string; baseAmount: number; total: number; surcharges: Array<{ description: string; amount: number }> }>;
}

export interface TariffRecord {
  id: number;
  municipalityId: number;
  period: string;
  vehicleType: string;
  baseAmount: number;
  active: boolean;
}

export interface TariffHistoryRecord {
  id: number;
  tariffId: number;
  municipalityId: number;
  period: string;
  vehicleType: string;
  baseAmount: number;
  active: boolean;
  changedAt: string;
  changedBy: string;
}

export interface SurchargeRecord {
  id: number;
  municipalityId: number;
  period: string;
  description: string;
  amount: number;
  isPercentage: boolean;
  active: boolean;
  validFrom: string | null;
  validTo: string | null;
}

export interface MunicipalityRecord { id: number; name: string; address: string }
