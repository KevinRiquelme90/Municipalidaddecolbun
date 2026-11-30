import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', loadComponent: () => import('./home').then((m) => m.Home) },
  {
    path: 'municipalidad',
    loadComponent: () => import('./municipalidad').then((m) => m.Municipalidad),
  },
  { path: 'tramites', loadComponent: () => import('./tramites').then((m) => m.Tramites) },
  { path: 'servicios', redirectTo: 'tramites', pathMatch: 'full' },
  { path: 'noticias', loadComponent: () => import('./noticias').then((m) => m.Noticias) },
  { path: 'turismo', loadComponent: () => import('./turismo').then((m) => m.Turismo) },
  { path: 'contacto', loadComponent: () => import('./contact').then((m) => m.Contact) },
  {
    path: 'permiso-circulacion',
    loadComponent: () => import('./pages/permiso-compra').then((m) => m.PermisoCompra),
  },
  {
    path: 'admin/tarifas',
    loadComponent: () => import('./pages/admin-tarifas').then((m) => m.AdminTarifas),
  },
  { path: 'permiso-detalle/:patente', redirectTo: 'permiso-circulacion' },
  { path: 'permiso-pago/:patente', redirectTo: 'permiso-circulacion' },
  {
    path: 'permiso-comprobante/:id',
    loadComponent: () => import('./pages/permiso-comprobante').then((m) => m.PermisoComprobante),
  },
  {
    path: 'permiso-historial',
    loadComponent: () => import('./pages/permiso-historial').then((m) => m.PermisoHistorial),
  },
  { path: '**', redirectTo: '' },
];
