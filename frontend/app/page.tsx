"use client";

import Link from "next/link";
import { useEffect } from "react";
import { ScheduleRow } from "@/components/schedule-row";
import { ErrorText, Title } from "@/components/ui";
import { api, send, type ScheduleItem } from "@/lib/api";
import { addDays, dayLabel, today } from "@/lib/dates";
import { useLoad } from "@/lib/use-load";

const loadSchedule = () =>
  api.GET("/api/schedule", { params: { query: { start: today(), days: 28 } } });
const loadPlaces = () => api.GET("/api/places");

export default function SchedulePage() {
  const schedule = useLoad(loadSchedule);
  const places = useLoad(loadPlaces);
  const { reload } = schedule;

  // Opening the app refreshes the timetable if it hasn't synced for a few hours.
  useEffect(() => {
    send(api.POST("/api/calendar/sync", { body: { only_if_stale: true } })).then(({ data }) => {
      if (data?.connected) reload();
    });
  }, [reload]);

  return (
    <>
      <Title>Next four weeks</Title>
      <ErrorText>{schedule.error ?? places.error}</ErrorText>
      {schedule.data ? (
        <Days items={schedule.data} places={places.data ?? []} onChanged={schedule.reload} />
      ) : (
        !schedule.error && <p className="text-muted">Loading...</p>
      )}
    </>
  );
}

function Days({
  items,
  ...rest
}: { items: ScheduleItem[] } & Omit<Parameters<typeof ScheduleRow>[0], "item">) {
  if (items.length === 0) {
    return (
      <div className="space-y-4">
        <p className="text-muted">Nothing planned yet.</p>
        <Link href="/shifts" className="button">
          Add shifts
        </Link>
      </div>
    );
  }
  const days = Map.groupBy(items, (item) => item.date);
  return (
    <div className="space-y-6">
      {[...days].map(([day, dayItems]) => (
        <section key={day}>
          <h2 className="mb-2 font-medium">{heading(day)}</h2>
          <ul className="card">
            {dayItems.map((item) => (
              <ScheduleRow
                key={item.event_id ? `event-${item.event_id}` : `rule-${item.rule_id}`}
                item={item}
                {...rest}
              />
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}

function heading(day: string): string {
  if (day === today()) return `Today, ${dayLabel(day)}`;
  if (day === addDays(today(), 1)) return `Tomorrow, ${dayLabel(day)}`;
  return dayLabel(day);
}
