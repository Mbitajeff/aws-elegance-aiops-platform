import Link from "next/link";
import { redirect } from "next/navigation";
import { randomUUID } from "node:crypto";
import CheckoutForm from "@/components/CheckoutForm";
import { currentCart, currentUser } from "@/lib/session";

export const dynamic = "force-dynamic";
export const metadata = { title: "Checkout" };

export default async function Checkout() {
  const [cart, user] = await Promise.all([currentCart(), currentUser()]);
  if (!cart || cart.lines.length === 0) redirect("/bag");
  return (
    <div className="wrap section">
      <h1>Checkout</h1>
      <div className="bag">
        <CheckoutForm idempotencyKey={randomUUID()} name={user?.name ?? ""} email={user?.email ?? ""} />
        <aside className="summary">
          <h2>Your order</h2>
          <ul className="mini">
            {cart.lines.map((l) => (
              <li key={`${l.slug}-${l.size}`}>
                <span>
                  {l.qty} × {l.name} <small>({l.size})</small>
                </span>
                <span>{l.line_total_display}</span>
              </li>
            ))}
          </ul>
          <dl>
            <dt>Subtotal</dt>
            <dd>{cart.subtotal_display}</dd>
            <dt>Delivery</dt>
            <dd>{cart.delivery_display}</dd>
            <dt className="total">Total</dt>
            <dd className="total">{cart.total_display}</dd>
          </dl>
          <Link href="/bag" className="reset">
            Edit bag
          </Link>
        </aside>
      </div>
    </div>
  );
}
