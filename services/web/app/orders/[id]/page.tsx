import Link from "next/link";
import { notFound } from "next/navigation";
import { ApiError, ordersApi } from "@/lib/api";
import { formatKes } from "@/lib/money";
import type { Order } from "@/lib/types";

export const dynamic = "force-dynamic";
export const metadata = { title: "Order confirmed" };

export default async function OrderPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let o: Order;
  try {
    o = await ordersApi.get(id);
  } catch (e) {
    if (e instanceof ApiError && (e.status === 404 || e.status === 422)) notFound();
    return <p className="wrap section muted">Your order is taking a moment to load. Please refresh.</p>;
  }
  const first = o.customer_name.split(" ")[0];
  return (
    <div className="wrap section confirm">
      <span className="eyebrow gold">Order {o.ref}</span>
      <h1>Asante, {first}. Your order is confirmed.</h1>
      <p className="muted">
        We will send updates to {o.phone_masked ?? "your phone"} as your order is prepared and delivered in {o.city}.
      </p>
      <div className="summary">
        <ul className="mini">
          {o.items.map((i) => (
            <li key={`${i.slug}-${i.size}`}>
              <span>
                {i.qty} × {i.name} <small>({i.size})</small>
              </span>
              <span>{formatKes(i.qty * i.unit_price_kes)}</span>
            </li>
          ))}
        </ul>
        <dl>
          <dt>Subtotal</dt>
          <dd>{formatKes(o.subtotal_kes)}</dd>
          <dt>Delivery</dt>
          <dd>{o.delivery_kes ? formatKes(o.delivery_kes) : "Free"}</dd>
          <dt className="total">Total paid</dt>
          <dd className="total">{o.total_display}</dd>
        </dl>
      </div>
      <Link href="/shop" className="btn dark">
        Continue shopping
      </Link>
    </div>
  );
}
