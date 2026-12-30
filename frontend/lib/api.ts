import createClient from "openapi-fetch";
import type { components, paths } from "./api-types";

export type Place = components["schemas"]["PlaceOut"];
export type Rule = components["schemas"]["RuleOut"];
export type Calendar = components["schemas"]["CalendarOut"];
export type ScheduleItem = components["schemas"]["ScheduleItem"];

export const api = createClient<paths>();

api.use({
  onResponse({ response, schemaPath }) {
    if (response.status === 401 && schemaPath !== "/api/login") window.location.assign("/login");
  },
});

/** Waits for an API call and turns any failure into a message to show. */
export async function send<T>(
  call: Promise<{ data?: T; error?: unknown }>,
): Promise<{ data?: T; error: string | null }> {
  try {
    const { data, error } = await call;
    return error === undefined ? { data, error: null } : { error: describe(error) };
  } catch {
    return { error: "Couldn't reach the server. Check your connection and try again." };
  }
}

function describe(error: unknown): string {
  const detail = (error as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  // FastAPI lists what was wrong with each field. The first is enough to act on.
  if (Array.isArray(detail) && detail[0]?.msg) {
    return String(detail[0].msg).replace("Value error, ", "");
  }
  return "Something went wrong. Try again.";
}
