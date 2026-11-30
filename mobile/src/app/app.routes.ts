import { Routes } from '@angular/router';
import { MobileDashboard } from './pages/mobile-dashboard';

export const mobileRoutes: Routes = [{ path: '', component: MobileDashboard }, { path: '**', redirectTo: '' }];
