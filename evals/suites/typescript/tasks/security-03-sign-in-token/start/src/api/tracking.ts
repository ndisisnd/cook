import { request } from './client';

export interface Tracking {
  state: string;
  /** ISO date and time, UTC. */
  expectedAt?: string;
}

/** Asks the delivery company where a parcel is. `address` is the tracking link they gave us. */
export function getTracking(address: string): Promise<Tracking> {
  return request<Tracking>(address);
}
