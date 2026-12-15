"use client";

import Link from "next/link";
import { useActionState, useState } from "react";
import { addToBag, type FormState } from "@/lib/actions";

export default function AddToBag({ slug, stock }: { slug: string; stock: Record<string, number> }) {
  const sizes = Object.entries(stock);
  const firstAvailable = sizes.find(([, n]) => n > 0)?.[0] ?? "";
  const [size, setSize] = useState(sizes.length === 1 ? firstAvailable : "");
  const [state, action, pending] = useActionState<FormState, FormData>(addToBag, {});
  const soldOut = !firstAvailable;
  const left = size ? stock[size] : 0;

  return (
    <form action={action} className="add">
      <input type="hidden" name="slug" value={slug} />
      <input type="hidden" name="size" value={size} />
      <div className="size-head">
        <span>Size</span>
        {size && left > 0 && left <= 3 && <span className="low">Only {left} left</span>}
      </div>
      <div className="sizes" role="radiogroup" aria-label="Choose a size">
        {sizes.map(([s, n]) => (
          <button
            type="button"
            key={s}
            role="radio"
            aria-checked={size === s}
            disabled={n === 0}
            className={size === s ? "size on" : "size"}
            onClick={() => setSize(s)}
          >
            {s}
          </button>
        ))}
      </div>
      <button className="btn dark full" disabled={pending || soldOut}>
        {soldOut ? "Sold out" : pending ? "Adding..." : "Add to bag"}
      </button>
      {state.error && <p className="error">{state.error}</p>}
      {state.ok && (
        <p className="ok">
          Added to your bag. <Link href="/bag">View bag</Link>
        </p>
      )}
    </form>
  );
}
