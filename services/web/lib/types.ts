export type Product = {
  slug: string;
  name: string;
  collection: string;
  collection_name: string;
  price_kes: number;
  price_display: string;
  compare_at_kes: number | null;
  compare_at_display: string | null;
  colour: string;
  hex: string;
  art: string;
  badge: "NEW" | "LIMITED" | null;
  rating: number;
  reviews: number;
  sizes: string[];
  in_stock: boolean;
  units_left: number;
};

export type ProductDetail = Product & {
  description: string;
  details: string[];
  stock: Record<string, number>;
};

export type Collection = { slug: string; name: string; blurb: string; products: number };

export type Facets = {
  sizes: string[];
  colours: { name: string; hex: string }[];
  price_min_kes: number;
  price_max_kes: number;
};

export type CartLine = {
  slug: string;
  size: string;
  name: string;
  qty: number;
  unit_price_kes: number;
  line_total_kes: number;
  line_total_display: string;
};

export type Cart = {
  id: string;
  checked_out: boolean;
  lines: CartLine[];
  item_count: number;
  subtotal_kes: number;
  delivery_kes: number;
  total_kes: number;
  subtotal_display: string;
  delivery_display: string;
  total_display: string;
  free_delivery_from_kes: number;
  to_free_delivery_kes: number;
};

export type Order = {
  id: string;
  ref: string;
  status: string;
  items: { slug: string; size: string; qty: number; name: string; unit_price_kes: number }[];
  subtotal_kes: number;
  delivery_kes: number;
  total_kes: number;
  total_display: string;
  customer_name: string;
  phone_masked: string | null;
  city: string;
  failure_reason: string | null;
  created_at: string;
};

export type User = { id: string; name: string; email: string };
