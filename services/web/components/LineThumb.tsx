import { catalog } from "@/lib/api";
import ProductVisual from "./ProductVisual";

/** Small product image for bag and order lines. */
export default async function LineThumb({ slug, name }: { slug: string; name: string }) {
  try {
    const p = await catalog.product(slug);
    return (
      <div className="thumb">
        <ProductVisual slug={slug} name={name} art={p.art} hex={p.hex} colour={p.colour} className="fill" />
      </div>
    );
  } catch {
    return <div className="thumb" />;
  }
}
