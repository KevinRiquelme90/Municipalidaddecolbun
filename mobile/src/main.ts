import { bootstrapApplication } from '@angular/platform-browser';
import { MobileApp } from './app/app';
import { mobileAppConfig } from './app/app.config';

bootstrapApplication(MobileApp, mobileAppConfig).catch((error: unknown) => console.error(error));
