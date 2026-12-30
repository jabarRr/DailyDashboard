"use client";

import { useEffect, useState } from "react";
import { api, send } from "@/lib/api";
import { addDays, dayLabel, mondayOf, today } from "@/lib/dates";
import { ErrorText, TimeFields } from "./ui";

type Times = { start: string; end: string };

export function WeekForm({ onSaved }: { onSaved: () => void }) {
  // Set after loading, because the server can't know what "today" is when it prebuilds the page.
  const [monday, setMonday] = useState<string | null>(null);
  const [shifts, setShifts] = useState<Record<string, Times>>({});
  // A newly picked day starts with the times used last, since shifts are often alike.
  const [lastTimes, setLastTimes] = useState<Times>({ start: "16:00", end: "22:00" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setMonday((old) => old ?? mondayOf(today())));
    return () => clearTimeout(timer);
  }, []);

  if (!monday) return null;

  const count = Object.keys(shifts).length;

  function changeWeek(days: number) {
    if (count > 0 && !window.confirm("Leave this week without saving its shifts?")) return;
    setMonday(addDays(monday!, days));
    setShifts({});
    setError(null);
  }

  function toggle(day: string) {
    setShifts((old) => {
      const { [day]: existing, ...others } = old;
      return existing ? others : { ...old, [day]: lastTimes };
    });
  }

  function changeTimes(day: string, times: Times) {
    setShifts((old) => ({ ...old, [day]: times }));
    setLastTimes(times);
  }

  async function submit() {
    setBusy(true);
    const body = { shifts: Object.entries(shifts).map(([date, times]) => ({ date, ...times })) };
    const result = await send(api.POST("/api/shifts", { body }));
    setBusy(false);
    setError(result.error);
    if (!result.error) onSaved();
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <div className="mb-3 flex items-center justify-between">
        <button type="button" className="button-plain -ml-3" onClick={() => changeWeek(-7)}>
          Previous
        </button>
        <span className="font-medium">
          {dayLabel(monday)} to {dayLabel(addDays(monday, 6))}
        </span>
        <button type="button" className="button-plain -mr-3" onClick={() => changeWeek(7)}>
          Next
        </button>
      </div>

      <ul className="card mb-4">
        {Array.from({ length: 7 }, (_, n) => addDays(monday, n)).map((day) => (
          <li key={day} className="border-t border-line px-4 first:border-t-0">
            <label className="flex min-h-12 items-center gap-3">
              <input
                type="checkbox"
                className="size-5 accent-accent"
                checked={day in shifts}
                onChange={() => toggle(day)}
              />
              {dayLabel(day)}
            </label>
            {shifts[day] && (
              <div className="pb-4">
                <TimeFields {...shifts[day]} onChange={(times) => changeTimes(day, times)} />
              </div>
            )}
          </li>
        ))}
      </ul>

      <div className="space-y-3">
        <ErrorText>{error}</ErrorText>
        <button className="button w-full" disabled={count === 0 || busy}>
          {busy
            ? "Saving..."
            : count === 0
              ? "Tick the days you're working"
              : `Save ${count} ${count === 1 ? "shift" : "shifts"}`}
        </button>
      </div>
    </form>
  );
}
