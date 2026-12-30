import type { ReactNode } from "react";

export function Title({ children }: { children: ReactNode }) {
  return <h1 className="mb-5 text-2xl font-semibold tracking-tight">{children}</h1>;
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block min-w-0 flex-1">
      <span className="mb-1 block text-sm text-muted">{label}</span>
      {children}
    </label>
  );
}

export function ErrorText({ children }: { children: string | null }) {
  return children ? (
    <p role="alert" className="text-danger">
      {children}
    </p>
  ) : null;
}

export function TimeFields({
  start,
  end,
  onChange,
}: {
  start: string;
  end: string;
  onChange: (times: { start: string; end: string }) => void;
}) {
  return (
    <div className="flex gap-3">
      <Field label="Start">
        <input
          type="time"
          required
          className="field"
          value={start}
          onChange={(e) => onChange({ start: e.target.value, end })}
        />
      </Field>
      <Field label={start && end && end < start ? "End (next day)" : "End"}>
        <input
          type="time"
          required
          className="field"
          value={end}
          onChange={(e) => onChange({ start, end: e.target.value })}
        />
      </Field>
    </div>
  );
}
