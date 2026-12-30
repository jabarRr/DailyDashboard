"use client";

import { useState } from "react";
import { api, send, type Place } from "@/lib/api";
import { WEEKDAYS } from "@/lib/dates";
import { ErrorText, Field, TimeFields } from "./ui";

export type ActivityValues = {
  title: string;
  weekly: boolean;
  date: string; // the first date, for a weekly activity
  weekdays: number[];
  until: string;
  start: string;
  end: string;
  placeId: number | null;
  travel: number | null;
};

export function ActivityForm({
  initial,
  places,
  eventId,
  ruleId,
  onSaved,
  onCancel,
}: {
  initial: ActivityValues;
  places: Place[];
  eventId?: number;
  ruleId?: number;
  onSaved: () => void;
  onCancel?: () => void;
}) {
  const [values, setValues] = useState(initial);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const editing = eventId !== undefined || ruleId !== undefined;
  const place = places.find((p) => p.id === values.placeId);
  const set = (changes: Partial<ActivityValues>) => setValues((old) => ({ ...old, ...changes }));

  function save() {
    const shared = {
      title: values.title,
      start: values.start,
      end: values.end,
      place_id: values.placeId,
      travel_minutes: values.travel,
    };
    if (values.weekly) {
      const body = {
        ...shared,
        weekdays: values.weekdays,
        starts_on: values.date,
        ends_on: values.until || null,
      };
      return ruleId === undefined
        ? send(api.POST("/api/activity-rules", { body }))
        : send(
            api.PUT("/api/activity-rules/{rule_id}", { params: { path: { rule_id: ruleId } }, body }),
          );
    }
    const body = { ...shared, date: values.date };
    return eventId === undefined
      ? send(api.POST("/api/activities", { body }))
      : send(
          api.PUT("/api/activities/{event_id}", { params: { path: { event_id: eventId } }, body }),
        );
  }

  async function submit() {
    if (values.weekly && values.weekdays.length === 0) {
      setError("Choose at least one day");
      return;
    }
    setBusy(true);
    const result = await save();
    setBusy(false);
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
      <Field label="What">
        <input
          required
          maxLength={100}
          className="field"
          value={values.title}
          onChange={(e) => set({ title: e.target.value })}
        />
      </Field>

      {!editing && (
        <label className="flex min-h-11 items-center gap-3">
          <input
            type="checkbox"
            className="size-5 accent-accent"
            checked={values.weekly}
            onChange={(e) => set({ weekly: e.target.checked })}
          />
          Repeats every week
        </label>
      )}

      {values.weekly && (
        <fieldset>
          <legend className="mb-1 text-sm text-muted">On</legend>
          <div className="grid grid-cols-7 gap-1">
            {WEEKDAYS.map((name, day) => {
              const chosen = values.weekdays.includes(day);
              return (
                <button
                  key={name}
                  type="button"
                  aria-pressed={chosen}
                  onClick={() =>
                    set({
                      weekdays: chosen
                        ? values.weekdays.filter((d) => d !== day)
                        : [...values.weekdays, day],
                    })
                  }
                  className="h-11 rounded-lg border border-line text-sm aria-pressed:border-accent aria-pressed:bg-accent aria-pressed:text-on-accent"
                >
                  {name}
                </button>
              );
            })}
          </div>
        </fieldset>
      )}

      <div className="flex gap-3">
        <Field label={values.weekly ? "From" : "Date"}>
          <input
            type="date"
            required
            className="field"
            value={values.date}
            onChange={(e) => set({ date: e.target.value })}
          />
        </Field>
        {values.weekly && (
          <Field label="Until (optional)">
            <input
              type="date"
              className="field"
              value={values.until}
              onChange={(e) => set({ until: e.target.value })}
            />
          </Field>
        )}
      </div>

      <TimeFields start={values.start} end={values.end} onChange={set} />

      <div className="flex gap-3">
        <Field label="Place">
          <select
            className="field"
            value={values.placeId ?? ""}
            onChange={(e) => set({ placeId: e.target.value ? Number(e.target.value) : null })}
          >
            <option value="">At home</option>
            {places.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Travel each way (min)">
          <input
            type="number"
            inputMode="numeric"
            min={0}
            max={600}
            className="field"
            placeholder={String(place?.travel_minutes ?? 0)}
            value={values.travel ?? ""}
            onChange={(e) => set({ travel: e.target.value ? Number(e.target.value) : null })}
          />
        </Field>
      </div>

      <ErrorText>{error}</ErrorText>
      <div className="flex gap-2">
        <button className="button flex-1" disabled={busy}>
          {busy ? "Saving..." : editing ? "Save changes" : "Add activity"}
        </button>
        {onCancel && (
          <button type="button" className="button-plain" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
