# Adding product photos

Every product shows an SVG illustration until it has a photo, so the shop always looks finished. Photos are optional and can be added one at a time.

## Steps

1. Get the image. Two kinds are allowed:
   * **Free stock**: [Unsplash](https://unsplash.com/license) or [Pexels](https://www.pexels.com/license/). Avoid photos where a real brand or a recognisable person is the subject.
   * **AI-generated**: from a tool whose terms allow commercial use. Do not imitate a real designer's or brand's product.
2. Crop to portrait **4:5**, about **1200 × 1500 px**, and export as JPEG (quality 80) or WebP. Keep each file under 300 KB.
3. Name it after the product slug and save it in `services/web/public/products/`, for example `emerald-satin-evening-gown.jpg`.
4. Register it in `services/web/lib/photos.ts`:

   ```ts
   "emerald-satin-evening-gown": { src: "/products/emerald-satin-evening-gown.jpg", alt: "Emerald satin gown with a fitted waist" },
   ```

5. Add a row to [CREDITS.md](CREDITS.md) with the source, creator and licence.
6. Check it: `make web-dev` and open the product page.

Product slugs are listed by `curl localhost:8202/api/catalog/products` or in `services/catalog/migrations/0002_seed.sql`.
