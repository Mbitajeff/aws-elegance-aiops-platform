import Link from "next/link";
import GarmentArt from "@/components/GarmentArt";
import ProductCard from "@/components/ProductCard";
import { catalog } from "@/lib/api";
import type { Collection, Product } from "@/lib/types";

export const dynamic = "force-dynamic";

const COLLECTION_ART: Record<string, [string, string, string]> = {
  evening: ["gown", "#0f5132", "Emerald"],
  tailoring: ["suit", "#36393f", "Charcoal"],
  "african-prints": ["blazer", "#2b3a8c", "Indigo print"],
  everyday: ["shirt", "#f4f1ea", "White"],
  accessories: ["clutch", "#c9a227", "Gold"],
};

export default async function Home() {
  let featured: Product[] = [];
  let collections: Collection[] = [];
  try {
    [featured, collections] = await Promise.all([catalog.products({ featured: "true", limit: "8" }), catalog.collections()]);
  } catch {
    /* the page still renders its editorial parts if catalog is down */
  }
  return (
    <>
      <section className="hero">
        <div className="wrap hero-grid">
          <div className="hero-copy">
            <span className="eyebrow gold">The December edit</span>
            <h1>
              Elegance,
              <br />
              <em>made in Nairobi.</em>
            </h1>
            <p>Evening gowns, sharp tailoring and bold African prints, cut by hands we know and priced in shillings.</p>
            <div className="hero-cta">
              <Link href="/shop" className="btn gold">
                Shop the collection
              </Link>
              <Link href="/shop?collection=african-prints" className="btn ghost">
                Explore African Prints
              </Link>
            </div>
          </div>
          <div className="hero-art" aria-hidden>
            <div className="arch">
              <GarmentArt art="gown" hex="#0f5132" colour="Emerald" label="" className="fill" />
            </div>
            <div className="arch small">
              <GarmentArt art="clutch" hex="#c9a227" colour="Gold" label="" className="fill" />
            </div>
          </div>
        </div>
      </section>

      <section className="values wrap">
        <div className="values-grid">
        {[
          ["Free Nairobi delivery", "On orders over KSh 10,000"],
          ["Tailored in Kenya", "Made by ateliers in Nairobi"],
          ["Easy exchanges", "Within 14 days of delivery"],
          ["Secure checkout", "Your details are encrypted"],
        ].map(([t, s]) => (
          <div key={t} className="value">
            <strong>{t}</strong>
            <span>{s}</span>
          </div>
        ))}
        </div>
      </section>

      {collections.length > 0 && (
        <section className="wrap section">
          <div className="section-head">
            <h2>Shop by collection</h2>
            <Link href="/shop">View all</Link>
          </div>
          <div className="collections">
            {collections.map((c) => {
              const [art, hex, colour] = COLLECTION_ART[c.slug] ?? ["dress", "#8b1e3f", "Ruby"];
              return (
                <Link key={c.slug} href={`/shop?collection=${c.slug}`} className="collection">
                  <GarmentArt art={art} hex={hex} colour={colour} label={c.name} className="fill" />
                  <div className="collection-label">
                    <h3>{c.name}</h3>
                    <span>{c.products} pieces</span>
                  </div>
                </Link>
              );
            })}
          </div>
        </section>
      )}

      <section className="wrap section">
        <div className="section-head">
          <h2>Most loved this season</h2>
          <Link href="/shop?sort=rating">See best sellers</Link>
        </div>
        {featured.length ? (
          <div className="grid">
            {featured.map((p) => (
              <ProductCard key={p.slug} p={p} />
            ))}
          </div>
        ) : (
          <p className="muted">The collection is taking a moment to load. Please refresh.</p>
        )}
      </section>

      <section className="story">
        <div className="wrap story-grid">
          <div>
            <span className="eyebrow gold">Our ateliers</span>
            <h2>Made by hands we know</h2>
            <p>
              Every piece is cut and finished by tailors and artisans in Nairobi and Kajiado. We pay fairly, buy fabric
              locally where we can, and make in small runs, so what you wear is rarely what everyone wears.
            </p>
            <Link href="/shop?collection=tailoring" className="btn gold">
              Discover tailoring
            </Link>
          </div>
          <div className="story-art" aria-hidden>
            <GarmentArt art="kaftan" hex="#b8892b" colour="Gold kente" label="" className="fill" />
          </div>
        </div>
      </section>
    </>
  );
}
