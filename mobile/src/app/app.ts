import { Component } from '@angular/core';
import { IonApp, IonRouterOutlet } from '@ionic/angular';

@Component({ selector: 'municipalidad-mobile', standalone: true, imports: [IonApp, IonRouterOutlet], template: '<ion-app><ion-router-outlet></ion-router-outlet></ion-app>' })
export class MobileApp {}
