import "server-only";
import type { Cart, Collection, Facets, Order, Product, ProductDetail, User } from "./types";

/**
 * The storefront talks to services on the cluster network, server-side only.
 * Shoppers' browsers never call services directly, so there is no CORS and
 * no internal address ever reaches the client.
 */
const URLS = {
  catalog: process.env.CATALOG_URL ?? "http://catalog",
  cart: process.env.CART_URL ?? "http://cart",
  orders: process.env.ORDERS_URL ?? "http://orders",
  users: process.env.USERS_URL ?? "http://users",
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public body?: unknown,
  ) {
    super(message);
  }
}

async function call<T>(service: keyof typeof URLS, path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${URLS[service]}${path}`, {
      ...init,
      cache: "no-store",
      signal: AbortSignal.timeout(service === "orders" ? 10_000 : 3_000),
      headers: { "content-type": "application/json", ...(init.headers ?? {}) },
    });
  } catch {
    throw new ApiError(503, `${service} is unavailable`);
  }
  const body = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const detail = (body as { detail?: unknown } | null)?.detail;
    throw new ApiError(res.status, typeof detail === "string" ? detail : `${service} returned ${res.status}`, body);
  }
  return body as T;
}

export type ProductQuery = {
  collection?: string;
  q?: string;
  size?: string;
  colour?: string;
  min_price?: string;
  max_price?: string;
  in_stock_only?: string;
  featured?: string;
  sort?: string;
  limit?: string;
};

export const catalog = {
  collections: () => call<Collection[]>("catalog", "/api/catalog/collections"),
  facets: () => call<Facets>("catalog", "/api/catalog/facets"),
  products: (q: ProductQuery = {}) => {
    const params = new URLSearchParams(Object.entries(q).filter(([, v]) => v) as [string, string][]);
    return call<Product[]>("catalog", `/api/catalog/products?${params}`);
  },
  product: (slug: string) => call<ProductDetail>("catalog", `/api/catalog/products/${encodeURIComponent(slug)}`),
};

export const cartApi = {
  create: () => call<Cart>("cart", "/api/cart", { method: "POST" }),
  get: (id: string) => call<Cart>("cart", `/api/cart/${id}`),
  add: (id: string, slug: string, size: string, qty: number) =>
    call<Cart>("cart", `/api/cart/${id}/items`, { method: "POST", body: JSON.stringify({ slug, size, qty }) }),
  set: (id: string, slug: string, size: string, qty: number) =>
    call<Cart>("cart", `/api/cart/${id}/items`, { method: "PUT", body: JSON.stringify({ slug, size, qty }) }),
};

export const ordersApi = {
  place: (body: Record<string, string>, idempotencyKey: string) =>
    call<Order>("orders", "/api/orders", {
      method: "POST",
      body: JSON.stringify(body),
      headers: { "Idempotency-Key": idempotencyKey },
    }),
  get: (id: string) => call<Order>("orders", `/api/orders/${id}`),
};

export const usersApi = {
  signUp: (name: string, email: string, password: string) =>
    call<{ user: User; token: string }>("users", "/api/users", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    }),
  signIn: (email: string, password: string) =>
    call<{ user: User; token: string }>("users", "/api/users/sessions", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: (token: string) => call<User>("users", "/api/users/me", { headers: { authorization: `Bearer ${token}` } }),
};
