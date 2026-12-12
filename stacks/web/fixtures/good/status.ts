export const Status = { Active: 'active', Disabled: 'disabled' } as const;
export type Status = (typeof Status)[keyof typeof Status];

export function statusLabel(status: Status): string {
  switch (status) {
    case Status.Active:
      return 'Active';
    case Status.Disabled:
      return 'Disabled';
  }
}

export function parseStatus(raw: unknown): Status | null {
  return raw === Status.Active || raw === Status.Disabled ? raw : null;
}
