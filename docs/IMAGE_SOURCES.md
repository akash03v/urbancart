# UrbanCart image sources

Catalogue photographs are stored locally in `frontend/public/catalog/` and `frontend/public/editorial/`. FastAPI stores relative paths such as `/catalog/harbour-cotton-crew-tee-1.jpg`. Next.js serves and optimises those files. The storefront does not hotlink remote image CDNs.

Every public product photograph was inspected for product type, colour, crop and branding before it was assigned. Photographs are never assigned at random. Products without a suitable photograph stay unpublished.

Administrators can now replace or add photographs from `/admin/products/{id}` without editing source code. New uploads are stored outside the frontend public folder and served from `/media/...`.

## Licences

- **Unsplash License** — free to use commercially, no permission required. Source: [https://unsplash.com/license](https://unsplash.com/license)
- **Burst / Shopify License** — free to use commercially. Source: [https://burst.shopify.com](https://burst.shopify.com)

Brand names, logos and trademarked products were rejected during selection.

## Editorial images

| File | Source | Original |
|---|---|---|
| `/editorial/hero.jpg` | Unsplash | `photo-1558769132-cb1aea458c5e` |
| `/editorial/womens.jpg` | Unsplash | `photo-1490481651871-ab68de25d43d` |
| `/editorial/mens.jpg` | Unsplash | `photo-1441984904996-e0b6ba687e04` |
| `/editorial/arrivals.jpg` | Unsplash | `photo-1523381210434-271e8be1f52b` |
| `/editorial/shirts.jpg` | Unsplash | `photo-1489987707025-afc232f7ea0f` |
| `/editorial/footwear.jpg` | Unsplash | `photo-1614252235316-8c857d38b5f4` |
| `/editorial/accessories.jpg` | Unsplash | `photo-1511499767150-a48a237f0083` |
| `/editorial/bags.jpg` | Burst | `clothes-rail-beside-gray-wall` |
| `/editorial/collection.jpg` | Unsplash | `photo-1445205170230-053b83016050` |

## Public product images

The machine-readable assignment is also stored in `docs/catalog_image_manifest.json`. Download or refresh the local files with:

```bash
cd backend
source .venv/bin/activate
python -m app.cli.fetch_catalog_images
python -m app.cli.seed_catalog
```

| Product | Colour | Primary source | Second source |
|---|---|---|---|
| Harbour Cotton Crew Tee | White | Unsplash `photo-1581655353564-df123a1eb820` | Burst `back-of-mens-white-shirt` |
| Field Chore Jacket | Olive | Unsplash `photo-1544022613-e87ca75a784a` | — |
| Alder Bomber Jacket | Rust | Unsplash `photo-1591047139829-d91aecb6caea` | — |
| Mira Wool Coat | Camel | Unsplash `photo-1539533018447-63fcce2678e3` | — |
| Lumen Pleat Skirt | Blush | Unsplash `photo-1577900232427-18219b9166a0` | — |
| Vera High Rise Jeans | Light Blue | Unsplash `photo-1475178626620-a4d074967452` | — |
| Dash Court Sneaker | Sand | Unsplash `photo-1603808033192-082d6919d3e1` | — |
| Dash Knit Runner | Black | Burst `black-and-white-running-shoe` | Burst `black-sneakers-with-white-sole` |
| Monroe Leather Derby | Brown | Unsplash `photo-1614252235316-8c857d38b5f4` | — |
| Transit Work Backpack | Black | Burst `black-fashion-backpack` | Burst `backpack-in-black` |
| Transit Daypack | Brown | Unsplash `photo-1622560480605-d83c853bc5c3` | — |
| Marlow Leather Tote | Black | Burst `black-tote-with-strap-options` | — |
| Marlow Mini Crossbody | Rose | Burst `over-the-shoulder-pink-purse` | — |
| Cove Canvas Tote | Natural | Unsplash `photo-1544816155-12df9643f363` | — |
| Holt Leather Belt | Brown | Unsplash `photo-1624222247344-550fb60583dc` | — |
| Holt Bifold Wallet | Brown | Unsplash `photo-1627123424574-724758594e93` | — |
| Solis Round Sunglasses | Champagne | Unsplash `photo-1577803645773-f96470509666` | — |
| Vesper Dress Watch | Taupe | Unsplash `photo-1524592094714-0f0654e20314` | — |
| Sienna Hoop Earrings | Gold | Unsplash `photo-1617038260897-41a1f14a8ca0` | — |

## Temporarily hidden products

These catalogue rows are preserved as drafts because no inspected photograph matched the product description closely enough:

- Men's shirts, men's jeans, polos, oversized and graphic tees
- Remaining dresses, including the Sienna Wrap Dress, women's tops, wide-leg jeans and the tailored blazer crop
- High-tops, loafers, sandals, duffels and travel bags without an entire unbranded product shot
- Card holder, aviator and square sunglasses, classic date-window watch, mesh watch, scarf and beanie
- All remaining extra products created during the interrupted 120-product expansion

## Remaining photography and storefront limitations

- There is still no inspected public photograph for men's shirts, men's jeans, women's tops, dresses, or sandals
- Empty categories such as Men's Shirts remain listed and currently show 0 pieces with a ₹0–₹0 price range
- Field Chore Jacket has a small mark on the model's beanie
- Monroe Leather Derby is shown in a close crop
- Several worn photographs crop the head or feet
- Solis Round Sunglasses have brown lenses rather than a named UV rating
- Cove Canvas Tote canvas weight is not confirmed from the photograph alone
- Harbour related products fill with weaker matches when fewer than four close matches exist
- Unpublished product pages currently return the storefront message with HTTP 200
- Administrators can replace these photographs from the dashboard; this milestone did not download or assign new demo photographs

## Match notes

- Field Chore Jacket — olive utility jacket with patch pockets; the original seed colours were Khaki and Navy. A small mark is visible on the model's beanie
- Mira Wool Coat — camel wrap coat with a belt and wide lapels
- Dash Court Sneaker — sand and white court sneaker with a white sole
- Transit Work Backpack — black leather backpack with a front zip pocket
- Vesper Dress Watch — slim dress watch with a taupe leather strap
- Solis Round Sunglasses — rounded acetate frames; the lenses are brown rather than a named UV rating
- Cove Canvas Tote — natural tote with reinforced handles; canvas weight is not confirmed from the photograph alone
- Monroe Leather Derby — brown leather derby pair, shown in a close crop
- Several worn photographs crop the head or feet while still showing the product clearly

Unsplash and Burst photographs may include recognisable people. They are used as catalogue illustrations, not as endorsements.
