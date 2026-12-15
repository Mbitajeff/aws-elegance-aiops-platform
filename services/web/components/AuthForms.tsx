"use client";

import { useActionState } from "react";
import { signIn, signUp, type FormState } from "@/lib/actions";

export default function AuthForms() {
  const [inState, inAction, inPending] = useActionState<FormState, FormData>(signIn, {});
  const [upState, upAction, upPending] = useActionState<FormState, FormData>(signUp, {});
  return (
    <div className="auth">
      <form action={inAction} className="checkout">
        <h2>Sign in</h2>
        <label>
          Email
          <input name="email" type="email" required autoComplete="email" />
        </label>
        <label>
          Password
          <input name="password" type="password" required autoComplete="current-password" />
        </label>
        <button className="btn dark full" disabled={inPending}>
          {inPending ? "Signing in..." : "Sign in"}
        </button>
        {inState.error && <p className="error">{inState.error}</p>}
      </form>
      <form action={upAction} className="checkout">
        <h2>Create an account</h2>
        <label>
          Full name
          <input name="name" required minLength={2} autoComplete="name" />
        </label>
        <label>
          Email
          <input name="email" type="email" required autoComplete="email" />
        </label>
        <label>
          Password <small>(at least 10 characters)</small>
          <input name="password" type="password" required minLength={10} autoComplete="new-password" />
        </label>
        <button className="btn gold full" disabled={upPending}>
          {upPending ? "Creating..." : "Create account"}
        </button>
        {upState.error && <p className="error">{upState.error}</p>}
      </form>
    </div>
  );
}
