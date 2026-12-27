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

type Values = Record<string, unknown>;

function isObject(value: unknown): value is Values {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function merge(target: Values, source: Values): Values {
  for (const key of Object.keys(source)) {
    const value = source[key];
    if (isObject(value)) {
      target[key] ??= {};
      merge(target[key] as Values, value);
    } else {
      target[key] = value;
    }
  }
  return target;
}

/** Reads such a file. Its settings go on top of `current`. */
export function importSettings(current: Settings, text: string): Settings {
  const copy: Settings = structuredClone(current);
  return merge(copy as object as Values, JSON.parse(text)) as object as Settings;
}
