import Link from "next/link";
import { currentCart } from "@/lib/session";

const NAV = [
  ["Evening", "/shop?collection=evening"],
  ["Tailoring", "/shop?collection=tailoring"],
  ["African Prints", "/shop?collection=african-prints"],
  ["Everyday", "/shop?collection=everyday"],
  ["Accessories", "/shop?collection=accessories"],
];

export default async function Header() {
  const cart = await currentCart();
  const count = cart?.item_count ?? 0;
  return (
    <header className="site-header">
      <div className="announce">Free delivery in Nairobi on orders over KSh 10,000 · Tailored in Kenya</div>
      <div className="bar wrap">
        <Link href="/" className="logo" aria-label="Elegance home">
          ELEGANCE
          <small>Nairobi</small>
        </Link>
        <nav className="nav" aria-label="Collections">
          <Link href="/shop">Shop all</Link>
          {NAV.map(([label, href]) => (
            <Link key={href} href={href}>
              {label}
            </Link>
          ))}
        </nav>
        <div className="tools">
          <form action="/shop" className="search" role="search">
            <input name="q" placeholder="Search" aria-label="Search products" />
          </form>
          <Link href="/account" className="tool">
            Account
          </Link>
          <Link href="/bag" className="tool bag-link">
            Bag <span className="count">{count}</span>
          </Link>
        </div>
      </div>
    </header>
  );
}
