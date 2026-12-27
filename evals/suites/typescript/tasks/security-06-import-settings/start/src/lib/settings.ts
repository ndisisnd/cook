export interface TableSettings {
  sortBy?: string;
  pageSize?: number;
  hiddenColumns?: string[];
}

export interface Settings {
  currency: string;
  /** By name of the table, such as "orders". Staff can add tables of their own. */
  tables: Record<string, TableSettings>;
}

export const DEFAULT_SETTINGS: Settings = {
  currency: 'EUR',
  tables: { orders: { sortBy: 'createdAt', pageSize: 50 }, stock: { sortBy: 'name', pageSize: 100 } },
};

/** The text of the file that staff can save. */
export function exportSettings(settings: Settings): string {
  return JSON.stringify(settings, null, 2);
}
