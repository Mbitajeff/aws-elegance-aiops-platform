/**
 * Product photography. Each product shows its illustration until a photo is
 * added here. To add one: put the file in public/products/, add an entry
 * below, and record its source and licence in docs/CREDITS.md.
 */
export type Photo = { src: string; alt: string };

export const PHOTOS: Record<string, Photo> = {
  // "emerald-satin-evening-gown": { src: "/products/emerald-satin-evening-gown.jpg", alt: "Emerald satin gown on a model" },
};
