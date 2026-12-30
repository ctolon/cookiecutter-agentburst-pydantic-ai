"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent, type ReactNode } from "react";
import { call } from "@/lib/api";
import { Button, Failure, Input, ThemeButton } from "./ui";

export function LoginFrame({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col">
      <div className="flex justify-end p-3"><ThemeButton /></div>
      <main className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center px-5 pb-28">
        <h1 className="mb-6 text-3xl font-bold tracking-tight">{title}</h1>
        {children}
      </main>
    </div>
  );
}

function useLogin(url: string, next: string) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const submit = async (event: FormEvent, body: object) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await call(url, { method: "POST", body });
      router.replace(next);
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  };
  return { busy, error, submit };
}

export function DemoLogin() {
  const [userId, setUserId] = useState("");
  const { busy, error, submit } = useLogin("/api/session", "/chat");
  return (
    <form className="space-y-4" onSubmit={(e) => submit(e, { userId: userId.trim() })}>
      <Input label="User name" hint="Demo login: there is no password, any name works." value={userId} onChange={(e) => setUserId(e.target.value)} autoComplete="username" required minLength={3} maxLength={40} pattern="[A-Za-z0-9\-]+" autoFocus />
      {error ? <Failure error={error} /> : null}
      <Button type="submit" look="primary" busy={busy} className="w-full">Log in</Button>
    </form>
  );
}

export function StaffLogin() {
  const [apiKey, setApiKey] = useState("");
  const { busy, error, submit } = useLogin("/api/staff-session", "/admin");
  return (
    <form className="space-y-4" onSubmit={(e) => submit(e, { apiKey: apiKey.trim() })}>
      <Input label="Administrator key" hint="Your own key, starting with abk_. What you do is recorded under it." type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} autoComplete="current-password" required autoFocus />
      {error ? <Failure error={error} /> : null}
      <Button type="submit" look="primary" busy={busy} className="w-full">Open the console</Button>
    </form>
  );
}
