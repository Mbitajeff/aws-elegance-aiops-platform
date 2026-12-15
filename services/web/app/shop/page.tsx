import Link from "next/link";
import ProductCard from "@/components/ProductCard";
import { catalog, type ProductQuery } from "@/lib/api";
import type { Collection, Facets, Product } from "@/lib/types";

export const dynamic = "force-dynamic";
export const metadata = { title: "Shop" };

const SORTS = [
  ["featured", "Featured"],
  ["newest", "Newest"],
  ["price_asc", "Price: low to high"],
  ["price_desc", "Price: high to low"],
  ["rating", "Top rated"],
];

type Search = Promise<Record<string, string | undefined>>;

export default async function Shop({ searchParams }: { searchParams: Search }) {
  const sp = await searchParams;
  const q: ProductQuery = {
    collection: sp.collection,
    q: sp.q,
    size: sp.size,
    colour: sp.colour,
    max_price: sp.max_price,
    in_stock_only: sp.in_stock_only,
    sort: sp.sort ?? "featured",
  };
  let products: Product[] = [];
  let collections: Collection[] = [];
  let facets: Facets | null = null;
  let failed = false;
  try {
    [products, collections, facets] = await Promise.all([catalog.products(q), catalog.collections(), catalog.facets()]);
  } catch {
    failed = true;
  }
  const active = collections.find((c) => c.slug === sp.collection);
  const title = sp.q ? `Results for “${sp.q}”` : (active?.name ?? "All pieces");

  return (
    <div className="wrap shop">
      <div className="shop-head">
        <span className="eyebrow">{active ? "Collection" : "Shop"}</span>
        <h1>{title}</h1>
        {active && <p className="muted">{active.blurb}</p>}
      </div>
      <div className="shop-layout">
        <form className="filters" action="/shop">
          {sp.q && <input type="hidden" name="q" value={sp.q} />}
          <fieldset>
            <legend>Collection</legend>
            <label>
              <input type="radio" name="collection" value="" defaultChecked={!sp.collection} /> All
            </label>
            {collections.map((c) => (
              <label key={c.slug}>
                <input type="radio" name="collection" value={c.slug} defaultChecked={sp.collection === c.slug} /> {c.name}
                <small>{c.products}</small>
              </label>
            ))}
          </fieldset>
          {facets && (
            <>
              <fieldset>
                <legend>Size</legend>
                <div className="chips">
                  {facets.sizes.map((s) => (
                    <label key={s} className="chip">
                      <input type="radio" name="size" value={s} defaultChecked={sp.size === s} />
                      <span>{s}</span>
                    </label>
                  ))}
                </div>
              </fieldset>
              <fieldset>
                <legend>Colour</legend>
                <select name="colour" defaultValue={sp.colour ?? ""}>
                  <option value="">Any colour</option>
                  {facets.colours.map((c) => (
                    <option key={c.name} value={c.name}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </fieldset>
              <fieldset>
                <legend>Maximum price</legend>
                <select name="max_price" defaultValue={sp.max_price ?? ""}>
                  <option value="">Any price</option>
                  {[5000, 10000, 15000, 20000].map((v) => (
                    <option key={v} value={v}>
                      Up to KSh {v.toLocaleString("en-KE")}
                    </option>
                  ))}
                </select>
              </fieldset>
            </>
          )}
          <label className="check">
            <input type="checkbox" name="in_stock_only" value="true" defaultChecked={sp.in_stock_only === "true"} /> In
            stock only
          </label>
          <input type="hidden" name="sort" value={q.sort} />
          <button className="btn dark full">Apply filters</button>
          <Link href="/shop" className="reset">
            Clear all
          </Link>
        </form>

        <section>
          <div className="toolbar">
            <span>{products.length} pieces</span>
            <div className="sorts">
              {SORTS.map(([v, label]) => {
                const params = new URLSearchParams(
                  Object.entries({ ...sp, sort: v }).filter(([, x]) => x) as [string, string][],
                );
                return (
                  <Link key={v} href={`/shop?${params}`} className={q.sort === v ? "on" : ""}>
                    {label}
                  </Link>
                );
              })}
            </div>
          </div>
          {failed ? (
            <p className="muted">The collection is taking a moment to load. Please refresh.</p>
          ) : products.length ? (
            <div className="grid">
              {products.map((p) => (
                <ProductCard key={p.slug} p={p} />
              ))}
            </div>
          ) : (
            <div className="empty">
              <p>Nothing matches those filters.</p>
              <Link href="/shop" className="btn dark">
                See everything
              </Link>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
