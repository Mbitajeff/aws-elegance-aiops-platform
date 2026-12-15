"use server";

import { randomUUID } from "node:crypto";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { ApiError, cartApi, ordersApi, usersApi } from "./api";
import { cookies } from "next/headers";
import { CART_COOKIE, clearSession, currentCart, ensureCartId, setSession } from "./session";

export type FormState = { error?: string; ok?: boolean };

export async function addToBag(_: FormState, form: FormData): Promise<FormState> {
  const slug = String(form.get("slug") ?? "");
  const size = String(form.get("size") ?? "");
  if (!size) return { error: "Choose a size first." };
  try {
    const id = await ensureCartId();
    await cartApi.add(id, slug, size, 1);
  } catch (e) {
    return { error: e instanceof ApiError ? capitalise(e.message) : "Something went wrong. Please try again." };
  }
  revalidatePath("/", "layout");
  return { ok: true };
}

export async function setQuantity(form: FormData) {
  const cart = await currentCart();
  if (!cart) return;
  const qty = Math.max(0, Math.min(10, Number(form.get("qty") ?? 0)));
  try {
    await cartApi.set(cart.id, String(form.get("slug")), String(form.get("size")), qty);
  } catch {
    /* stock changed: the bag page re-renders with current quantities */
  }
  revalidatePath("/", "layout");
}

export async function placeOrder(_: FormState, form: FormData): Promise<FormState> {
  const cart = await currentCart();
  if (!cart || cart.lines.length === 0) return { error: "Your bag is empty." };
  const fields = ["name", "email", "phone", "address", "city"] as const;
  const body: Record<string, string> = { cart_id: cart.id };
  for (const f of fields) body[f] = String(form.get(f) ?? "").trim();
  const key = String(form.get("idempotency_key") || randomUUID());
  let orderId: string;
  try {
    orderId = (await ordersApi.place(body, key)).id;
  } catch (e) {
    if (e instanceof ApiError) {
      if (e.status === 422) return { error: "Please check your details: a valid email and a Kenyan mobile number." };
      if (e.status === 402) return { error: "Your payment was declined. No money was taken. Please try again." };
      if (e.status === 503) return { error: "Payments are slow right now. Please try again in a moment." };
      return { error: capitalise(e.message) };
    }
    return { error: "Something went wrong. Please try again." };
  }
  // The bag is now an order: start fresh straight away, without waiting for the event to land.
  (await cookies()).delete(CART_COOKIE);
  revalidatePath("/", "layout");
  redirect(`/orders/${orderId}`);
}

export async function signIn(_: FormState, form: FormData): Promise<FormState> {
  try {
    const r = await usersApi.signIn(String(form.get("email")), String(form.get("password")));
    await setSession(r.token);
  } catch (e) {
    return { error: e instanceof ApiError && e.status === 401 ? "Email or password is incorrect." : "Please try again." };
  }
  redirect("/account");
}

export async function signUp(_: FormState, form: FormData): Promise<FormState> {
  try {
    const r = await usersApi.signUp(String(form.get("name")), String(form.get("email")), String(form.get("password")));
    await setSession(r.token);
  } catch (e) {
    return { error: e instanceof ApiError ? capitalise(e.message) : "Please try again." };
  }
  redirect("/account");
}

export async function signOut() {
  await clearSession();
  redirect("/account");
}

function capitalise(s: string) {
  return s.charAt(0).toUpperCase() + s.slice(1) + (s.endsWith(".") ? "" : ".");
}
