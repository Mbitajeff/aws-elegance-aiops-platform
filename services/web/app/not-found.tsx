import Link from "next/link";

export default function NotFound() {
  return (
    <div className="wrap section empty">
      <h1>We could not find that page</h1>
      <Link href="/shop" className="btn dark">
        Back to the shop
      </Link>
    </div>
  );
}
