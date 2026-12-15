"use client";

import { useActionState } from "react";
import { placeOrder, type FormState } from "@/lib/actions";

type Props = { idempotencyKey: string; name: string; email: string };

export default function CheckoutForm({ idempotencyKey, name, email }: Props) {
  const [state, action, pending] = useActionState<FormState, FormData>(placeOrder, {});
  return (
    <form action={action} className="checkout">
      {/* One key per visit to this page: a double click or a retry never charges twice. */}
      <input type="hidden" name="idempotency_key" value={idempotencyKey} />
      <h2>Contact</h2>
      <label>
        Full name
        <input name="name" required minLength={2} defaultValue={name} autoComplete="name" />
      </label>
      <div className="row">
        <label>
          Email
          <input name="email" type="email" required defaultValue={email} autoComplete="email" />
        </label>
        <label>
          Mobile number
          <input name="phone" required placeholder="07xx xxx xxx" autoComplete="tel" inputMode="tel" />
        </label>
      </div>
      <h2>Delivery</h2>
      <label>
        Address
        <input name="address" required minLength={3} placeholder="Street, building, apartment" autoComplete="street-address" />
      </label>
      <label>
        Town or city
        <input name="city" required defaultValue="Nairobi" autoComplete="address-level2" />
      </label>
      <h2>Payment</h2>
      <p className="muted small">
        Demo checkout: payment is simulated, no card or M-Pesa details are collected and no money moves.
      </p>
      <button className="btn gold full" disabled={pending}>
        {pending ? "Placing your order..." : "Place order"}
      </button>
      {state.error && <p className="error">{state.error}</p>}
    </form>
  );
}
