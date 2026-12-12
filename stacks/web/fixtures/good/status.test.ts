import { describe, expect, it } from 'vitest';
import { Status, parseStatus, statusLabel } from './status.ts';

describe('statusLabel', () => {
  it('returns a label for each status', () => {
    expect(statusLabel(Status.Active)).toBe('Active');
    expect(statusLabel(Status.Disabled)).toBe('Disabled');
  });
});

describe('parseStatus', () => {
  it('returns null for an unknown value', () => {
    expect(parseStatus('deleted')).toBeNull();
  });

  it('returns the status for a known value', () => {
    expect(parseStatus('active')).toBe(Status.Active);
  });
});
