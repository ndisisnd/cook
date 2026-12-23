"use client";
import { useNotificationPrefs } from "@/hooks/useNotificationPrefs";

export function NotificationPanel() {
  const { prefs, toggle, save, saving } = useNotificationPrefs();
  return (
    <form onSubmit={(e) => { e.preventDefault(); save(); }}>
      {Object.entries(prefs).map(([key, on]) => (
        <label key={key}>
          <input type="checkbox" checked={on} onChange={() => toggle(key)} />
          {key}
        </label>
      ))}
      <button disabled={saving}>Save</button>
    </form>
  );
}
