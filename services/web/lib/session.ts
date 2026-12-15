import "server-only";
import { cookies } from "next/headers";
import { cartApi, usersApi } from "./api";
import type { Cart, User } from "./types";

export const CART_COOKIE = "el_cart";
export const SESSION_COOKIE = "el_session";
const COOKIE = { httpOnly: true, sameSite: "lax" as const, secure: process.env.NODE_ENV === "production", path: "/" };

/** The shopper's bag, or null if they have not added anything yet. */
export async function currentCart(): Promise<Cart | null> {
  const id = (await cookies()).get(CART_COOKIE)?.value;
  if (!id) return null;
  try {
    const cart = await cartApi.get(id);
    return cart.checked_out ? null : cart;
  } catch {
    return null;
  }
}

/** Reuse the bag in the cookie, or start a new one (after checkout, or if it vanished). */
export async function ensureCartId(): Promise<string> {
  const jar = await cookies();
  const existing = await currentCart();
  if (existing) return existing.id;
  const cart = await cartApi.create();
  jar.set(CART_COOKIE, cart.id, { ...COOKIE, maxAge: 60 * 60 * 24 * 30 });
  return cart.id;
}

export async function currentUser(): Promise<User | null> {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) return null;
  try {
    return await usersApi.me(token);
  } catch {
    return null;
  }
}

export async function setSession(token: string) {
  (await cookies()).set(SESSION_COOKIE, token, { ...COOKIE, maxAge: 60 * 60 });
}

export async function clearSession() {
  (await cookies()).delete(SESSION_COOKIE);
}
