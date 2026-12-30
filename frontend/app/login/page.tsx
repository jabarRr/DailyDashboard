"use client";

import { useState } from "react";
import { ErrorText, Field, Title } from "@/components/ui";
import { api, send } from "@/lib/api";

function guessDevice(): string {
  const agent = navigator.userAgent;
  if (agent.includes("iPhone")) return "iPhone";
  return agent.includes("Windows") ? "Windows computer" : "Browser";
}

export default function LoginPage() {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function signIn(form: FormData) {
    setBusy(true);
    const body = {
      passphrase: String(form.get("passphrase")),
      device_name: String(form.get("device")).trim() || guessDevice(),
    };
    const result = await send(api.POST("/api/login", { body }));
    if (result.error) {
      setError(result.error);
      setBusy(false);
    } else {
      window.location.assign("/");
    }
  }

  return (
    <form
      className="mx-auto mt-[15vh] max-w-sm space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        signIn(new FormData(e.currentTarget));
      }}
    >
      <Title>Daily dashboard</Title>
      <Field label="Passphrase">
        <input
          name="passphrase"
          type="password"
          autoComplete="current-password"
          required
          className="field"
        />
      </Field>
      <Field label="Name for this device (optional)">
        <input name="device" maxLength={100} autoComplete="off" className="field" />
      </Field>
      <ErrorText>{error}</ErrorText>
      <button className="button w-full" disabled={busy}>
        {busy ? "Signing in..." : "Sign in"}
      </button>
    </form>
  );
}
