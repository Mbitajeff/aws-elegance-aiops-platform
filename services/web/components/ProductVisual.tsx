import GarmentArt from "./GarmentArt";
import { PHOTOS } from "@/lib/photos";

type Props = { slug: string; name: string; art: string; hex: string; colour: string; className?: string };

/** A product photo when we have one, otherwise its illustration. */
export default function ProductVisual({ slug, name, art, hex, colour, className }: Props) {
  const photo = PHOTOS[slug];
  if (photo) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={photo.src} alt={photo.alt} className={className} loading="lazy" />;
  }
  return <GarmentArt art={art} hex={hex} colour={colour} label={name} className={className} />;
}
