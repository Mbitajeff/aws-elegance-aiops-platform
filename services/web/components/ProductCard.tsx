import Link from "next/link";
import ProductVisual from "./ProductVisual";
import Stars from "./Stars";
import type { Product } from "@/lib/types";

export default function ProductCard({ p }: { p: Product }) {
  return (
    <Link href={`/shop/${p.slug}`} className="card">
      <div className="card-visual">
        <ProductVisual slug={p.slug} name={p.name} art={p.art} hex={p.hex} colour={p.colour} className="fill" />
        {p.badge && <span className={`badge badge-${p.badge.toLowerCase()}`}>{p.badge === "NEW" ? "New" : "Limited"}</span>}
        {!p.in_stock && <span className="soldout">Sold out</span>}
      </div>
      <div className="card-body">
        <span className="eyebrow">{p.collection_name}</span>
        <h3>{p.name}</h3>
        <Stars rating={p.rating} reviews={p.reviews} />
        <div className="price">
          <span>{p.price_display}</span>
          {p.compare_at_display && <s>{p.compare_at_display}</s>}
        </div>
        <span className="swatch-row">
          <i className="swatch" style={{ background: p.hex }} aria-hidden /> {p.colour}
        </span>
      </div>
    </Link>
  );
}
