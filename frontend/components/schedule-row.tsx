"use client";

import { useState } from "react";
import { api, send, type Place, type ScheduleItem } from "@/lib/api";
import { clock, dayLabel } from "@/lib/dates";
import { ActivityForm } from "./activity-form";
import { ErrorText, Field, TimeFields } from "./ui";

const colours = { uni: "bg-uni", work: "bg-work", activity: "bg-activity" };

export function ScheduleRow({
  item,
  places,
  onChanged,
}: {
  item: ScheduleItem;
  places: Place[];
  onChanged: () => void;
}) {
  const [open, setOpen] = useState(false);
  const details = [
    item.place,
    item.travel_minutes > 0 && `${item.travel_minutes} min each way`,
    item.rule_id && "weekly",
  ].filter(Boolean);

  function finished() {
    setOpen(false);
    onChanged();
  }

  return (
    <li className="border-t border-line first:border-t-0">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="flex min-h-14 w-full items-center gap-3 px-4 py-2 text-left"
      >
        <span aria-hidden className={`h-8 w-1 shrink-0 rounded-full ${colours[item.kind]}`} />
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{item.title}</span>
          {details.length > 0 && (
            <span className="block truncate text-sm text-muted">{details.join(", ")}</span>
          )}
        </span>
        <span className="shrink-0 text-right tabular-nums">
          {clock(item.start)}-{clock(item.end)}
          {item.ends_next_day && <span className="block text-sm text-muted">next day</span>}
        </span>
      </button>
      {open && (
        <div className="px-4 pb-4">
          <Editor item={item} places={places} onDone={finished} />
        </div>
      )}
    </li>
  );
}

function Editor({
  item,
  places,
  onDone,
}: {
  item: ScheduleItem;
  places: Place[];
  onDone: () => void;
}) {
  const [error, setError] = useState<string | null>(null);

  async function finish(call: ReturnType<typeof send<unknown>>) {
    const result = await call;
    setError(result.error);
    if (!result.error) onDone();
  }

  if (item.rule_id != null) {
    const path = { rule_id: item.rule_id };
    return (
      <div className="space-y-2">
        <p className="text-sm text-muted">To change every week, use the Activities tab.</p>
        <ErrorText>{error}</ErrorText>
        <button
          type="button"
          className="button-plain -ml-3 text-danger"
          onClick={() =>
            finish(
              send(
                api.POST("/api/activity-rules/{rule_id}/skip", {
                  params: { path },
                  body: { date: item.date },
                }),
              ),
            )
          }
        >
          Skip {dayLabel(item.date)} only
        </button>
      </div>
    );
  }
  if (item.event_id == null) return null;

  const params = { path: { event_id: item.event_id } };
  const isShift = item.kind === "work";
  return (
    <div className="space-y-2">
      {isShift ? (
        <ShiftForm item={item} eventId={item.event_id} onSaved={onDone} />
      ) : (
        <ActivityForm
          eventId={item.event_id}
          places={places}
          onSaved={onDone}
          initial={{
            title: item.title,
            weekly: false,
            date: item.date,
            weekdays: [],
            until: "",
            start: clock(item.start),
            end: clock(item.end),
            placeId: item.place_id,
            travel: item.travel_override,
          }}
        />
      )}
      <ErrorText>{error}</ErrorText>
      <button
        type="button"
        className="button-plain w-full text-danger"
        onClick={() => {
          if (!window.confirm(`Delete ${item.title} on ${dayLabel(item.date)}?`)) return;
          finish(
            send(
              isShift
                ? api.DELETE("/api/shifts/{event_id}", { params })
                : api.DELETE("/api/activities/{event_id}", { params }),
            ),
          );
        }}
      >
        Delete
      </button>
    </div>
  );
}

function ShiftForm({
  item,
  eventId,
  onSaved,
}: {
  item: ScheduleItem;
  eventId: number;
  onSaved: () => void;
}) {
  const [date, setDate] = useState(item.date);
  const [times, setTimes] = useState({ start: clock(item.start), end: clock(item.end) });
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    const result = await send(
      api.PUT("/api/shifts/{event_id}", {
        params: { path: { event_id: eventId } },
        body: { date, ...times },
      }),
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
      <Field label="Date">
        <input
          type="date"
          required
          className="field"
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
      </Field>
      <TimeFields {...times} onChange={setTimes} />
      <ErrorText>{error}</ErrorText>
      <button className="button w-full">Save changes</button>
    </form>
  );
}
