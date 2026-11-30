import { ApplicationConfig } from '@angular/core';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { IonicRouteStrategy, provideIonicAngular } from '@ionic/angular';
import { RouteReuseStrategy } from '@angular/router';

import { mobileRoutes } from './app.routes';
import { apiFeedbackInterceptor } from '../../../src/app/services/api-feedback.interceptor';

export const mobileAppConfig: ApplicationConfig = {
  providers: [provideIonicAngular(), { provide: RouteReuseStrategy, useClass: IonicRouteStrategy }, provideRouter(mobileRoutes), provideHttpClient(withInterceptors([apiFeedbackInterceptor]))],
};
