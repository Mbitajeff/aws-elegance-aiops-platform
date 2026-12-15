import Link from "next/link";
import GarmentArtThumb from "@/components/LineThumb";
import { setQuantity } from "@/lib/actions";
import { formatKes } from "@/lib/money";
import { currentCart } from "@/lib/session";

export const dynamic = "force-dynamic";
export const metadata = { title: "Your bag" };

export default async function Bag() {
  const cart = await currentCart();
  if (!cart || cart.lines.length === 0) {
    return (
      <div className="wrap section empty">
        <h1>Your bag is empty</h1>
        <p className="muted">Find something you will love.</p>
        <Link href="/shop" className="btn dark">
          Start shopping
        </Link>
      </div>
    );
  }
  return (
    <div className="wrap section">
      <h1>Your bag</h1>
      <div className="bag">
        <ul className="lines">
          {cart.lines.map((l) => (
            <li key={`${l.slug}-${l.size}`} className="line">
              <GarmentArtThumb slug={l.slug} name={l.name} />
              <div className="line-info">
                <Link href={`/shop/${l.slug}`}>
                  <strong>{l.name}</strong>
                </Link>
                <span className="muted">Size {l.size}</span>
                <span className="muted">{formatKes(l.unit_price_kes)} each</span>
              </div>
              <form action={setQuantity} className="qty">
                <input type="hidden" name="slug" value={l.slug} />
                <input type="hidden" name="size" value={l.size} />
                <button name="qty" value={l.qty - 1} aria-label="One fewer">
                  −
                </button>
                <span>{l.qty}</span>
                <button name="qty" value={l.qty + 1} aria-label="One more">
                  +
                </button>
                <button name="qty" value={0} className="remove">
                  Remove
                </button>
              </form>
              <strong className="line-total">{l.line_total_display}</strong>
            </li>
          ))}
        </ul>
        <aside className="summary">
          <h2>Order summary</h2>
          <dl>
            <dt>Subtotal</dt>
            <dd>{cart.subtotal_display}</dd>
            <dt>Delivery</dt>
            <dd>{cart.delivery_display}</dd>
            <dt className="total">Total</dt>
            <dd className="total">{cart.total_display}</dd>
          </dl>
          {cart.to_free_delivery_kes > 0 && (
            <p className="hint">Add {formatKes(cart.to_free_delivery_kes)} more for free Nairobi delivery.</p>
          )}
          <Link href="/checkout" className="btn gold full">
            Checkout
          </Link>
          <Link href="/shop" className="reset">
            Continue shopping
          </Link>
        </aside>
      </div>
    </div>
  );
}
