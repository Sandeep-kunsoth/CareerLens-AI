import { inject, Injectable } from '@angular/core';

import { ApiService } from '../../core/services/api.service';
import { SimulationRequest, SimulationResponse } from './simulator.model';

@Injectable({ providedIn: 'root' })
export class SimulatorService {
  private readonly api = inject(ApiService);

  simulate(request: SimulationRequest) {
    return this.api.post<SimulationResponse>('/api/career/simulate', request);
  }
}
