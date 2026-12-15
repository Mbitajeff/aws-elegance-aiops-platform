import Link from "next/link";
import { notFound } from "next/navigation";
import AddToBag from "@/components/AddToBag";
import ProductVisual from "@/components/ProductVisual";
import Stars from "@/components/Stars";
import ProductCard from "@/components/ProductCard";
import { ApiError, catalog } from "@/lib/api";
import type { Product, ProductDetail } from "@/lib/types";

export const dynamic = "force-dynamic";

type Params = Promise<{ slug: string }>;

export async function generateMetadata({ params }: { params: Params }) {
  const { slug } = await params;
  try {
    const p = await catalog.product(slug);
    return { title: p.name, description: p.description };
  } catch {
    return { title: "Product" };
  }
}

export default async function ProductPage({ params }: { params: Params }) {
  const { slug } = await params;
  let p: ProductDetail;
  try {
    p = await catalog.product(slug);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    return <p className="wrap muted section">This piece is taking a moment to load. Please refresh.</p>;
  }
  let related: Product[] = [];
  try {
    related = (await catalog.products({ collection: p.collection, limit: "5" })).filter((r) => r.slug !== p.slug).slice(0, 4);
  } catch {
    /* optional */
  }
  return (
    <div className="wrap">
      <nav className="crumbs" aria-label="Breadcrumb">
        <Link href="/shop">Shop</Link> / <Link href={`/shop?collection=${p.collection}`}>{p.collection_name}</Link> /{" "}
        <span>{p.name}</span>
      </nav>
      <div className="pdp">
        <div className="pdp-visual">
          <ProductVisual slug={p.slug} name={p.name} art={p.art} hex={p.hex} colour={p.colour} className="fill" />
          {p.badge && <span className={`badge badge-${p.badge.toLowerCase()}`}>{p.badge === "NEW" ? "New" : "Limited"}</span>}
        </div>
        <div className="pdp-info">
          <span className="eyebrow">{p.collection_name}</span>
          <h1>{p.name}</h1>
          <Stars rating={p.rating} reviews={p.reviews} />
          <div className="price big">
            <span>{p.price_display}</span>
            {p.compare_at_display && <s>{p.compare_at_display}</s>}
          </div>
          <p className="lead">{p.description}</p>
          <p className="swatch-row">
            <i className="swatch" style={{ background: p.hex }} aria-hidden /> {p.colour}
          </p>
          <AddToBag slug={p.slug} stock={p.stock} />
          <ul className="details">
            {p.details.map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ul>
          <div className="assure">
            <span>Free Nairobi delivery over KSh 10,000</span>
            <span>Exchanges within 14 days</span>
          </div>
        </div>
      </div>
      {related.length > 0 && (
        <section className="section">
          <div className="section-head">
            <h2>You may also like</h2>
          </div>
          <div className="grid">
            {related.map((r) => (
              <ProductCard key={r.slug} p={r} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
