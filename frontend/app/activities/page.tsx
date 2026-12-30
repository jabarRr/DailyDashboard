"use client";

import { useState } from "react";
import { ActivityForm, type ActivityValues } from "@/components/activity-form";
import { ErrorText, Title } from "@/components/ui";
import { api, send, type Place, type Rule } from "@/lib/api";
import { clock, today, WEEKDAYS } from "@/lib/dates";
import { useLoad } from "@/lib/use-load";

const loadPlaces = () => api.GET("/api/places");
const loadRules = () => api.GET("/api/activity-rules");

const blank = (): ActivityValues => ({
  title: "",
  weekly: false,
  date: today(),
  weekdays: [],
  until: "",
  start: "18:00",
  end: "19:00",
  placeId: null,
  travel: null,
});

export default function ActivitiesPage() {
  const places = useLoad(loadPlaces);
  const rules = useLoad(loadRules);
  // Changing the key after saving gives a fresh, empty form.
  const [added, setAdded] = useState(0);

  const weekly = rules.data?.filter((rule) => rule.kind === "activity") ?? [];

  return (
    <>
      <Title>Add an activity</Title>
      <ErrorText>{places.error ?? rules.error}</ErrorText>
      {places.data && (
        <ActivityForm
          key={added}
          initial={blank()}
          places={places.data}
          onSaved={() => {
            setAdded(added + 1);
            rules.reload();
          }}
        />
      )}
      {added > 0 && (
        <p role="status" className="mt-3">
          Added to your schedule.
        </p>
      )}

      {weekly.length > 0 && (
        <section className="mt-10">
          <h2 className="mb-2 font-medium">Every week</h2>
          <ul className="card">
            {weekly.map((rule) => (
              <RuleRow
                key={rule.id}
                rule={rule}
                places={places.data ?? []}
                onChanged={rules.reload}
              />
            ))}
          </ul>
        </section>
      )}
    </>
  );
}

function RuleRow({
  rule,
  places,
  onChanged,
}: {
  rule: Rule;
  places: Place[];
  onChanged: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function remove() {
    if (!window.confirm(`Delete ${rule.title} from every week, past weeks included?`)) return;
    const result = await send(
      api.DELETE("/api/activity-rules/{rule_id}", { params: { path: { rule_id: rule.id } } }),
    );
    setError(result.error);
    if (!result.error) onChanged();
  }

  return (
    <li className="border-t border-line first:border-t-0">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="flex min-h-14 w-full items-center gap-3 px-4 py-2 text-left"
      >
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{rule.title}</span>
          <span className="block text-sm text-muted">
            {rule.weekdays.map((day) => WEEKDAYS[day]).join(", ")}
          </span>
        </span>
        <span className="tabular-nums">
          {clock(rule.start)}-{clock(rule.end)}
        </span>
      </button>
      {open && (
        <div className="space-y-2 px-4 pb-4">
          <ActivityForm
            ruleId={rule.id}
            places={places}
            initial={{
              title: rule.title,
              weekly: true,
              date: rule.starts_on,
              weekdays: rule.weekdays,
              until: rule.ends_on ?? "",
              start: clock(rule.start),
              end: clock(rule.end),
              placeId: rule.place_id,
              travel: rule.travel_minutes,
            }}
            onSaved={() => {
              setOpen(false);
              onChanged();
            }}
          />
          <ErrorText>{error}</ErrorText>
          <button type="button" className="button-plain w-full text-danger" onClick={remove}>
            Delete
          </button>
        </div>
      )}
    </li>
  );
}
