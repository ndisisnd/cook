"use client";
import { useCallback, useEffect, useState } from "react";

export function useNotificationPrefs() {
  const [prefs, setPrefs] = useState<Record<string, boolean>>({});
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    fetch("/api/prefs").then((r) => r.json()).then(setPrefs);
  }, []);
  const toggle = useCallback((k: string) => setPrefs((p) => ({ ...p, [k]: !p[k] })), []);
  const save = useCallback(async () => {
    setSaving(true);
    await fetch("/api/prefs", { method: "PUT", body: JSON.stringify(prefs) });
    setSaving(false);
  }, [prefs]);
  return { prefs, toggle, save, saving };
}
