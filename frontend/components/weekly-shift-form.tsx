"use client";

import { useState } from "react";
import { api, send, type Rule } from "@/lib/api";
import { clock, today } from "@/lib/dates";
import { ErrorText, Field, TimeFields, WeekdayPicker } from "./ui";

/** Adds a weekly shift, or edits one if `rule` is given. */
export function WeeklyShiftForm({ rule, onSaved }: { rule?: Rule; onSaved: () => void }) {
  const [weekdays, setWeekdays] = useState(rule?.weekdays ?? [5, 6]);
  const [times, setTimes] = useState({
    start: clock(rule?.start ?? "09:00"),
    end: clock(rule?.end ?? "16:30"),
  });
  const [from, setFrom] = useState(rule?.starts_on ?? today());
  const [until, setUntil] = useState(rule?.ends_on ?? "");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit() {
    if (weekdays.length === 0) {
      setError("Choose at least one day");
      return;
    }
    const body = {
      kind: "work" as const,
      title: "Shift",
      weekdays,
      ...times,
      starts_on: from,
      ends_on: until || null,
    };
    setBusy(true);
    const result = await send(
      rule
        ? api.PUT("/api/activity-rules/{rule_id}", { params: { path: { rule_id: rule.id } }, body })
        : api.POST("/api/activity-rules", { body }),
    );
    setBusy(false);
    setError(result.error);
    if (!result.error) onSaved();
  }

  async function remove(id: number) {
    if (!window.confirm("Delete this shift from every week, past weeks included?")) return;
    const result = await send(
      api.DELETE("/api/activity-rules/{rule_id}", { params: { path: { rule_id: id } } }),
    );
    setError(result.error);
    if (!result.error) onSaved();
  }

  return (
    <form
      className="space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <WeekdayPicker chosen={weekdays} onChange={setWeekdays} />
      <TimeFields {...times} onChange={setTimes} />
      <div className="flex gap-3">
        <Field label="From">
          <input
            type="date"
            required
            className="field"
            value={from}
            onChange={(e) => setFrom(e.target.value)}
          />
        </Field>
        <Field label="Until (optional)">
          <input
            type="date"
            className="field"
            value={until}
            onChange={(e) => setUntil(e.target.value)}
          />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <button className="button w-full" disabled={busy}>
        {busy ? "Saving..." : rule ? "Save every week" : "Add weekly shift"}
      </button>
      {rule && (
        <button
          type="button"
          className="button-plain w-full text-danger"
          onClick={() => remove(rule.id)}
        >
          Delete
        </button>
      )}
    </form>
  );
}
