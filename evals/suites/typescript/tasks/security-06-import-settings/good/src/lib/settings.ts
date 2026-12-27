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

/** Reads such a file. Its settings go on top of `current`. */
export function importSettings(current: Settings, text: string): Settings {
  const file = JSON.parse(text) as Partial<Settings>;
  // A map, because the names come from outside: "__proto__" is just another name here.
  const tables = new Map(Object.entries(current.tables));
  for (const [name, table] of Object.entries(file.tables ?? {})) {
    tables.set(name, { ...tables.get(name), ...table });
  }
  return { currency: file.currency ?? current.currency, tables: Object.fromEntries(tables) };
}
