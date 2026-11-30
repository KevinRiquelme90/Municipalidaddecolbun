import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { AlertService } from './services/alert.service';
import { LoadingService } from './services/loading.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet],
  templateUrl: './app.html',
})
export class App {
  constructor(private readonly loadingService: LoadingService, private readonly alertService: AlertService) {}

  get loading() { return this.loadingService.isLoading; }
  get currentAlert() { return this.alertService.current; }
  dismissAlert(): void { this.alertService.dismiss(); }
}
