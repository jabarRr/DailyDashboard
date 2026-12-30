"use client";

import { useState } from "react";
import { ScheduleRow } from "@/components/schedule-row";
import { ErrorText, Title } from "@/components/ui";
import { WeekForm } from "@/components/week-form";
import { WeeklyShiftForm } from "@/components/weekly-shift-form";
import { api } from "@/lib/api";
import { clock, dayLabel, today, WEEKDAYS } from "@/lib/dates";
import { useLoad } from "@/lib/use-load";

const loadRules = () => api.GET("/api/activity-rules");
const loadSchedule = () =>
  api.GET("/api/schedule", { params: { query: { start: today(), days: 28 } } });

export default function ShiftsPage() {
  const rules = useLoad(loadRules);
  const schedule = useLoad(loadSchedule);
  // Which form is open: extra shifts, a new weekly shift, or a weekly shift's id.
  const [open, setOpen] = useState<"extra" | "weekly" | number | null>(null);

  const weekly = rules.data?.filter((rule) => rule.kind === "work") ?? [];
  const upcoming = schedule.data?.filter((item) => item.kind === "work") ?? [];
  const toggle = (form: typeof open) => setOpen(open === form ? null : form);

  function saved() {
    setOpen(null);
    rules.reload();
    schedule.reload();
  }

  return (
    <>
      <Title>Shifts</Title>
      <ErrorText>{rules.error ?? schedule.error}</ErrorText>

      <button type="button" className="button w-full" onClick={() => toggle("extra")}>
        {open === "extra" ? "Close" : "Add shifts"}
      </button>
      {open === "extra" && (
        <div className="mt-4">
          <WeekForm onSaved={saved} />
        </div>
      )}

      <section className="mt-8">
        <h2 className="mb-2 font-medium">Every week</h2>
        <ul className="card">
          {weekly.map((rule) => (
            <li key={rule.id} className="border-b border-line px-4">
              <div className="flex min-h-14 items-center gap-3">
                <span className="min-w-0 flex-1 font-medium">
                  {rule.weekdays.map((day) => WEEKDAYS[day]).join(", ")}
                </span>
                <span className="tabular-nums">
                  {clock(rule.start)}-{clock(rule.end)}
                </span>
                <button
                  type="button"
                  className="button-plain -mr-3"
                  aria-label={`${open === rule.id ? "Close" : "Edit"} weekly shift`}
                  onClick={() => toggle(rule.id)}
                >
                  {open === rule.id ? "Close" : "Edit"}
                </button>
              </div>
              {open === rule.id && (
                <div className="pb-4">
                  <WeeklyShiftForm rule={rule} onSaved={saved} />
                </div>
              )}
            </li>
          ))}
          <li className="px-4">
            <button
              type="button"
              className="button-plain -ml-3"
              onClick={() => toggle("weekly")}
            >
              {open === "weekly" ? "Close" : "Add a weekly shift"}
            </button>
            {open === "weekly" && (
              <div className="pb-4">
                <WeeklyShiftForm onSaved={saved} />
              </div>
            )}
          </li>
        </ul>
      </section>

      <section className="mt-8">
        <h2 className="mb-2 font-medium">Next four weeks</h2>
        {upcoming.length > 0 ? (
          <ul className="card">
            {upcoming.map((item) => (
              <ScheduleRow
                key={item.event_id ? `event-${item.event_id}` : `${item.rule_id}-${item.date}`}
                item={item}
                title={dayLabel(item.date)}
                places={[]}
                onChanged={schedule.reload}
              />
            ))}
          </ul>
        ) : (
          schedule.data && <p className="text-muted">No shifts yet.</p>
        )}
      </section>
    </>
  );
}
