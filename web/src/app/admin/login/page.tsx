"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, Label, Notice, TextInput } from "@/components/ui";
import { api, ApiError } from "@/lib/api";

export default function AdminLogin() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      await api.post("/admin/login", { email, password });
      router.replace("/admin");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not sign in. Try again.");
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-sm px-4 py-16">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/logo.svg" alt="Red Connect" className="h-10 w-auto" />
      <h1 className="mt-8 text-h4">Coordinator sign in</h1>
      <form
        className="mt-6 space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <div>
          <Label htmlFor="email">Email</Label>
          <TextInput id="email" type="email" dir="ltr" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required className="mt-1.5" />
        </div>
        <div>
          <Label htmlFor="pw">Password</Label>
          <TextInput id="pw" type="password" dir="ltr" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required className="mt-1.5" />
        </div>
        {error && <Notice tone="error">{error}</Notice>}
        <Button type="submit" busy={busy}>
          Sign in
        </Button>
      </form>
    </div>
  );
}
