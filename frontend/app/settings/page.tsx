"use client";

import { useState } from "react";
import { CalendarSettings } from "@/components/calendar-settings";
import { ErrorText, Field, Title } from "@/components/ui";
import { api, send, type Place } from "@/lib/api";
import { useLoad } from "@/lib/use-load";

const loadPlaces = () => api.GET("/api/places");
const loadDevices = () => api.GET("/api/devices");

export default function SettingsPage() {
  const places = useLoad(loadPlaces);
  const devices = useLoad(loadDevices);
  const [error, setError] = useState<string | null>(null);
  const [added, setAdded] = useState(0);

  async function signOut(id: number, current: boolean) {
    const result = current
      ? await send(api.POST("/api/logout"))
      : await send(api.DELETE("/api/devices/{device_id}", { params: { path: { device_id: id } } }));
    setError(result.error);
    if (result.error) return;
    if (current) window.location.assign("/login");
    else devices.reload();
  }

  return (
    <>
      <Title>Settings</Title>
      <ErrorText>{places.error ?? devices.error ?? error}</ErrorText>

      <CalendarSettings />

      <section className="mt-10">
        <h2 className="font-medium">Places and travel</h2>
        <p className="mb-3 text-sm text-muted">
          Minutes each way. Usable is how much of the journey you can do light work in.
        </p>
        <ul className="card">
          {places.data?.map((place) => (
            <li key={place.id} className="border-t border-line p-4 first:border-t-0">
              <PlaceForm place={place} onChanged={places.reload} />
            </li>
          ))}
          <li className="border-t border-line p-4 first:border-t-0">
            <PlaceForm
              key={added}
              onChanged={() => {
                setAdded(added + 1);
                places.reload();
              }}
            />
          </li>
        </ul>
      </section>

      <section className="mt-10">
        <h2 className="mb-2 font-medium">Signed-in devices</h2>
        <ul className="card">
          {devices.data?.map((device) => (
            <li
              key={device.id}
              className="flex min-h-14 items-center gap-3 border-t border-line px-4 first:border-t-0"
            >
              <span className="min-w-0 flex-1 truncate">
                {device.device_name}
                {device.current && <span className="text-muted"> (this one)</span>}
              </span>
              <button
                type="button"
                className="button-plain -mr-3"
                onClick={() => signOut(device.id, device.current)}
              >
                Sign out
              </button>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

function PlaceForm({ place, onChanged }: { place?: Place; onChanged: () => void }) {
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  async function save(form: FormData) {
    const body = {
      name: String(form.get("name")),
      travel_minutes: Number(form.get("travel")),
      usable_minutes: Number(form.get("usable")),
    };
    const result = place
      ? await send(
          api.PUT("/api/places/{place_id}", { params: { path: { place_id: place.id } }, body }),
        )
      : await send(api.POST("/api/places", { body }));
    setError(result.error);
    setSaved(!result.error);
    if (!result.error) onChanged();
  }

  async function remove(id: number) {
    const result = await send(
      api.DELETE("/api/places/{place_id}", { params: { path: { place_id: id } } }),
    );
    setError(result.error);
    if (!result.error) onChanged();
  }

  return (
    <form
      className="space-y-3"
      onChange={() => setSaved(false)}
      onSubmit={(e) => {
        e.preventDefault();
        save(new FormData(e.currentTarget));
      }}
    >
      <Field label={place ? "Name" : "New place"}>
        <input
          name="name"
          required
          maxLength={100}
          className="field"
          defaultValue={place?.name}
        />
      </Field>
      <div className="flex gap-3">
        <Field label="Travel">
          <NumberInput name="travel" value={place?.travel_minutes} />
        </Field>
        <Field label="Usable">
          <NumberInput name="usable" value={place?.usable_minutes ?? 0} />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <div className="flex items-center gap-2">
        <button className="button-plain -ml-3">{place ? "Save" : "Add place"}</button>
        {place?.kind === "other" && (
          <button
            type="button"
            className="button-plain text-danger"
            onClick={() => remove(place.id)}
          >
            Delete
          </button>
        )}
        {saved && place && (
          <span role="status" className="text-sm text-muted">
            Saved
          </span>
        )}
      </div>
    </form>
  );
}

function NumberInput({ name, value }: { name: string; value?: number }) {
  return (
    <input
      name={name}
      type="number"
      inputMode="numeric"
      required
      min={0}
      max={600}
      className="field"
      defaultValue={value}
    />
  );
}
