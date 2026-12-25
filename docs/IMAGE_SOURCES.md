# UrbanCart image sources

Catalogue photographs are stored locally in `frontend/public/catalog/` and `frontend/public/editorial/`. FastAPI stores relative paths such as `/catalog/harbour-cotton-crew-tee-1.jpg`. Next.js serves and optimises those files. The storefront does not hotlink remote image CDNs.

Every public product photograph was inspected for product type, colour, crop and branding before it was assigned. Photographs are never assigned at random. Products without a suitable photograph stay unpublished.

Administrators can replace or add photographs from `/admin/products/{id}` without editing source code. New uploads are stored outside the frontend public folder and served from `/media/...`.

## Licences

- **Unsplash License** — free to use commercially, no permission required. Source: [https://unsplash.com/license](https://unsplash.com/license)
- **Burst / Shopify License** — free to use commercially. Source: [https://burst.shopify.com](https://burst.shopify.com)
- **Pexels License** — free to use commercially. Source: [https://www.pexels.com/license](https://www.pexels.com/license)

Brand names, logos and trademarked products were rejected during selection. AI image generation was attempted for Day 11A and failed, so no generated photographs were used.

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

The machine-readable assignment is also stored in `docs/catalog_image_manifest.json`. Refresh local files with:

```bash
cd backend
source .venv/bin/activate
python -m app.cli.fetch_catalog_images
python -m app.cli.seed_catalog
```

`fetch_catalog_images` keeps an existing valid JPEG and only downloads a missing file. Seed publishes a product only when its slug is present in `PHOTOGRAPHY`.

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
| Clark Oxford Shirt | White | Pexels `28576622` | — |
| Alder Flannel Shirt | Forest | Pexels `212951` | — |
| Monroe Penny Loafer | Brown | Pexels `25381178` | — |
| Harbour Wool Overshirt | Grey | Pexels `13094146` | — |
| Meadow Poplin Shirt | White | Pexels `15628210` | — |
| Vera Straight Jeans | Light Blue | Pexels `17745134` | — |
| Ridge Band-Collar Linen Shirt | Cream | Pexels `22441297` | — |
| Harbour Classic White Tee | White | Pexels `11671964` | — |
| Harbour Everyday White Tee | White | Unsplash `photo-1521572163474-6864f9cf17ab` | — |
| Studio Cropped White Tee | White | Pexels `8148576` | — |
| Clark Stand-Collar Shirt | Blue | Pexels `19206561` | — |
| Clark White Dress Shirt | White | Unsplash `photo-1598033129183-c4f50c736f10` | — |
| Ridge Khaki Chinos | Khaki | Unsplash `photo-1473966968600-fa801b869a1a` | — |
| Harbour Crew Sweatshirt | White | Unsplash `photo-1620799140408-edc6dcb6d633` | — |
| Field Black Puffer Jacket | Black | Pexels `16341730` | — |
| Vera Paperbag Jeans | Light Blue | Pexels `39457820` | — |
| Vera Dark Indigo Jean | Indigo | Pexels `39457759` | — |
| Pebble Eyelet Blouse | White | Pexels `39457515` | — |
| Pebble Black Strapless Top | Black | Pexels `29850505` | — |
| Lumen Off-Shoulder Dress | White | Unsplash `photo-1515372039744-b8f02a3ae446` | — |
| Meadow Floral Wrap Dress | Floral | Unsplash `photo-1496747611176-843222e1e57c` | — |
| Sienna Red Gown | Red | Unsplash `photo-1595777457583-95e059d581b8` | — |
| Sienna Floral Shirt Dress | Floral | Unsplash `photo-1572804013309-59a88b7e92f1` | — |
| Sienna Gold Evening Dress | Gold | Pexels `13364869` | — |
| Lumen Lace Midi Dress | White | Pexels `4554202` | — |
| Lumen Crochet Poncho | Cream | Unsplash `photo-1434389677669-e08b4cac3105` | — |
| Lumen Leather Trench | Black | Pexels `8377450` | — |
| Lumen Sage Patterned Coat | Sage | Pexels `33772511` | — |
| Monroe Horsebit Loafer | Beige | Pexels `27018338` | — |
| Monroe Teal Suede Brogue | Teal | Unsplash `photo-1560343090-f0409e92791a` | — |
| Monroe Black Croc Loafer | Black | Pexels `9992899` | — |
| Solea Brown Ankle Sandal | Brown | Pexels `26965811` | — |
| Solea Brown Slingback | Brown | Pexels `36581192` | — |
| Solea Brown Padded Mule | Brown | Pexels `27174555` | — |
| Sienna Floral Stiletto | Floral | Unsplash `photo-1543163521-1bf539c55dd2` | — |
| Meadow Wide-Leg Trousers | Beige | Pexels `18173600` | — |
| Sand Wide-Leg Trousers | Sand | Pexels `27081006` | — |
| Lumen Rose Tapered Trousers | Rose | Unsplash `photo-1594633312681-425c7b97ccd1` | — |

## Temporarily hidden products

Catalogue rows without an inspected matching photograph remain drafts or archived. This includes remaining men's jeans, polos, graphic tees, unmatched dresses and tops, branded footwear, and most bags and accessories from the earlier expansion.

## Remaining photography and storefront limitations

- Day 11 publishes 57 products. The 100–150 target was not reached because unmatched photographs were rejected rather than assigned. Day 11C did not publish additional drafts.
- Oversized catalogue and editorial JPEGs were recompressed at quality 82. The photographs themselves were not replaced.
- North Studio Black Hoodie stays unpublished. The candidate photograph showed a black quilted jacket, not a hoodie.
- Harbour Crew Sweatshirt is listed under Men's Sweatshirts. Men's Hoodies and Men's Jeans have no published products and are hidden from customer navigation and filters.
- Several photographs are worn, cropped, or styled with other garments. Product names follow the garment that is clearly for sale.
- Clark Oxford Shirt is a close crop of a white button-down. A replacement oxford candidate was rejected because it showed a blue patterned shirt.
- Field Black Puffer Jacket is a close crop of a black quilted jacket.
- Clark Stand-Collar Shirt is cropped at the shoulders, so sleeve length is not described.
- Monroe Leather Derby is shown in a close crop. A replacement candidate was rejected because it showed monk-strap shoes.
- Meadow Wide-Leg Trousers is photographed with a coordinating blazer that is not part of the product.
- Sand Wide-Leg Trousers is cropped at the waist. Lumen Rose Tapered Trousers is cropped at the torso.
- Ridge Khaki Chinos, Harbour Crew Sweatshirt, Meadow Floral Wrap Dress and Clark White Dress Shirt include styling pieces that are not part of the product.
- Field Chore Jacket has a small mark on the model's beanie.
- Solis Round Sunglasses have brown lenses rather than a named UV rating.
- Unpublished product pages currently return the storefront message with HTTP 200.

## Match notes

- Alder Flannel Shirt — forest green check flannel, photographed from the back
- Meadow Poplin Shirt — oversized white button-down, recategorised as a women's shirt
- Vera Straight Jeans — light blue high-rise straight jeans
- Harbour Wool Overshirt — grey overshirt with chest pockets
- Monroe Penny Loafer — brown penny loafer with a white sole
- Sienna Floral Stiletto — blue floral print heels
- Meadow Wide-Leg Trousers — beige wide-leg trousers; the blazer is styling only
- Sand Wide-Leg Trousers — sand high-waist wide-leg trousers, cropped above the waist
- Lumen Rose Tapered Trousers — rose tapered trousers, cropped at the torso
- Unsplash and Pexels photographs may include recognisable people. They are used as catalogue illustrations, not as endorsements.
