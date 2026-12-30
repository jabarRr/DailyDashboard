"use client";

import { useState } from "react";
import { api, send, type Calendar } from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { ErrorText, Field } from "./ui";

const loadCalendar = () => api.GET("/api/calendar");

export function CalendarSettings() {
  const calendar = useLoad(loadCalendar);
  const [replacing, setReplacing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function act(call: Promise<{ error: string | null }>) {
    setBusy(true);
    const result = await call;
    setBusy(false);
    setError(result.error);
    if (result.error) return;
    setReplacing(false);
    calendar.reload();
  }

  const connected = calendar.data?.connected;

  return (
    <section>
      <h2 className="mb-2 font-medium">QMUL timetable</h2>
      <div className="card space-y-3 p-4">
        {!calendar.data && !calendar.error && <p className="text-muted">Loading...</p>}
        {connected && <Status calendar={calendar.data!} />}
        {calendar.data && (!connected || replacing) && (
          <form
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              const url = String(new FormData(e.currentTarget).get("url"));
              act(send(api.PUT("/api/calendar", { body: { url } })));
            }}
          >
            <Field label="Paste your iCal link">
              {/* Not a password box: password managers put their own menus over those. */}
              <input
                name="url"
                type="text"
                inputMode="url"
                required
                autoComplete="off"
                autoCapitalize="none"
                spellCheck={false}
                data-1p-ignore
                data-lpignore="true"
                placeholder="https:// or webcal://"
                className="field"
              />
            </Field>
            <p className="text-sm text-muted">
              Treat this link like a password. It&apos;s stored encrypted and never shown again.
            </p>
            <button className="button w-full" disabled={busy}>
              {busy ? "Importing..." : "Import timetable"}
            </button>
          </form>
        )}
        <ErrorText>{error ?? calendar.error}</ErrorText>
        {!calendar.data && calendar.error && (
          <button type="button" className="button" onClick={calendar.reload}>
            Try again
          </button>
        )}
        {connected && (
          <div className="flex flex-wrap items-center">
            {!replacing && (
              <button
                type="button"
                className="button mr-2"
                disabled={busy}
                onClick={() =>
                  act(send(api.POST("/api/calendar/sync", { body: { only_if_stale: false } })))
                }
              >
                {busy ? "Syncing..." : "Sync now"}
              </button>
            )}
            <button
              type="button"
              className="button-plain"
              onClick={() => setReplacing(!replacing)}
            >
              {replacing ? "Cancel" : "Change link"}
            </button>
            <button
              type="button"
              className="button-plain text-danger"
              disabled={busy}
              onClick={() => {
                if (window.confirm("Remove the link and every class it imported?")) {
                  act(send(api.DELETE("/api/calendar")));
                }
              }}
            >
              Remove
            </button>
          </div>
        )}
      </div>
    </section>
  );
}

function Status({ calendar }: { calendar: Calendar }) {
  const when = calendar.last_synced_at
    ? new Date(calendar.last_synced_at).toLocaleString("en-GB", {
        timeZone: "Europe/London",
        weekday: "short",
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "never";
  return (
    <div>
      <p>Last synced {when}</p>
      <p className="text-sm text-muted">
        {calendar.added} added, {calendar.changed} changed, {calendar.removed} cancelled
      </p>
      <ErrorText>{calendar.last_error ?? null}</ErrorText>
    </div>
  );
}
