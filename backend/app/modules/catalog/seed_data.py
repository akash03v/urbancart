"""Sample catalogue data for development and tests.

Product photographs are stored as local Next.js public assets under
`frontend/public/catalog/`. FastAPI stores the relative paths; Next.js
serves the files. Sources and licences are documented in
`docs/IMAGE_SOURCES.md`.
"""

from __future__ import annotations

CATEGORIES: list[dict] = [
    {"slug": "mens-fashion", "name": "Men's Fashion", "parent": None, "sort_order": 1, "description": "Everyday and occasion wear for men.", "size_system": "clothing"},
    {"slug": "mens-t-shirts", "name": "Men's T-Shirts", "parent": "mens-fashion", "sort_order": 1, "description": "Cotton and performance tees.", "size_system": "clothing"},
    {"slug": "mens-shirts", "name": "Men's Shirts", "parent": "mens-fashion", "sort_order": 2, "description": "Casual and formal shirts.", "size_system": "clothing"},
    {"slug": "mens-jeans", "name": "Men's Jeans", "parent": "mens-fashion", "sort_order": 3, "description": "Denim fits for daily wear.", "size_system": "waist"},
    {"slug": "mens-jackets", "name": "Men's Jackets", "parent": "mens-fashion", "sort_order": 4, "description": "Chore coats, bombers and overshirts.", "size_system": "clothing"},
    {"slug": "mens-trousers", "name": "Men's Trousers", "parent": "mens-fashion", "sort_order": 5, "description": "Chinos and tailored trousers.", "size_system": "waist"},
    {"slug": "mens-hoodies", "name": "Men's Hoodies", "parent": "mens-fashion", "sort_order": 6, "description": "Hoodies and fleece layers.", "size_system": "clothing"},
    {"slug": "mens-sweatshirts", "name": "Men's Sweatshirts", "parent": "mens-fashion", "sort_order": 7, "description": "Crew-neck fleece and sweatshirts.", "size_system": "clothing"},
    {"slug": "womens-fashion", "name": "Women's Fashion", "parent": None, "sort_order": 2, "description": "Contemporary clothing for women.", "size_system": "clothing"},
    {"slug": "womens-dresses", "name": "Women's Dresses", "parent": "womens-fashion", "sort_order": 1, "description": "Day and evening dresses.", "size_system": "clothing"},
    {"slug": "womens-tops", "name": "Women's Tops", "parent": "womens-fashion", "sort_order": 2, "description": "Blouses, knits and kurtas.", "size_system": "clothing"},
    {"slug": "womens-jeans", "name": "Women's Jeans", "parent": "womens-fashion", "sort_order": 3, "description": "High-rise and straight denim.", "size_system": "waist"},
    {"slug": "womens-skirts", "name": "Women's Skirts", "parent": "womens-fashion", "sort_order": 4, "description": "Midi, wrap and tailored skirts.", "size_system": "clothing"},
    {"slug": "womens-outerwear", "name": "Women's Outerwear", "parent": "womens-fashion", "sort_order": 5, "description": "Blazers, coats and light jackets.", "size_system": "clothing"},
    {"slug": "womens-shirts", "name": "Women's Shirts", "parent": "womens-fashion", "sort_order": 6, "description": "Shirts and oversized button-downs.", "size_system": "clothing"},
    {"slug": "womens-trousers", "name": "Women's Trousers", "parent": "womens-fashion", "sort_order": 7, "description": "Tailored and relaxed trousers.", "size_system": "clothing"},
    {"slug": "footwear", "name": "Footwear", "parent": None, "sort_order": 3, "description": "Sneakers, formals and sandals.", "size_system": "footwear"},
    {"slug": "sneakers", "name": "Sneakers", "parent": "footwear", "sort_order": 1, "description": "Everyday and lifestyle sneakers.", "size_system": "footwear"},
    {"slug": "formal-shoes", "name": "Formal Shoes", "parent": "footwear", "sort_order": 2, "description": "Leather formals for work.", "size_system": "footwear"},
    {"slug": "sandals", "name": "Sandals", "parent": "footwear", "sort_order": 3, "description": "Leather sandals and slides.", "size_system": "footwear"},
    {"slug": "heels", "name": "Heels", "parent": "footwear", "sort_order": 4, "description": "Occasion heels and pumps.", "size_system": "footwear"},
    {"slug": "bags", "name": "Bags", "parent": None, "sort_order": 4, "description": "Backpacks, totes and handbags.", "size_system": "one_size"},
    {"slug": "backpacks", "name": "Backpacks", "parent": "bags", "sort_order": 1, "description": "Work and travel backpacks.", "size_system": "one_size"},
    {"slug": "handbags", "name": "Handbags", "parent": "bags", "sort_order": 2, "description": "Totes and structured handbags.", "size_system": "one_size"},
    {"slug": "accessories", "name": "Accessories", "parent": None, "sort_order": 5, "description": "Finishing pieces for daily wear.", "size_system": "one_size"},
    {"slug": "belts-wallets", "name": "Belts and Wallets", "parent": "accessories", "sort_order": 1, "description": "Leather belts and wallets.", "size_system": "belt"},
    {"slug": "sunglasses-watches", "name": "Sunglasses and Watches", "parent": "accessories", "sort_order": 2, "description": "Eyewear and watches.", "size_system": "one_size"},
]

CLOTHING_SIZES = ["S", "M", "L", "XL"]
SHOE_SIZES = ["6", "7", "8", "9", "10"]
WAIST_SIZES = ["30", "32", "34", "36"]
WOMENS_WAIST = ["26", "28", "30", "32"]
BELT_SIZES = ["32", "34", "36"]
ONE_SIZE = ["One Size"]

COLOR_HEX: dict[str, str] = {
    "Black": "#1C1917",
    "White": "#F6F1E8",
    "Navy": "#1E2A44",
    "Olive": "#5C6B4A",
    "Charcoal": "#3F3A36",
    "Sand": "#CDB892",
    "Sky": "#A9C4D4",
    "Blue": "#3D5A80",
    "Forest": "#2F4A3C",
    "Rust": "#A24B32",
    "Indigo": "#2C3E6B",
    "Mid Blue": "#4F6F8F",
    "Khaki": "#B7A27A",
    "Wine": "#6E2C3A",
    "Champagne": "#E4D2B0",
    "Ivory": "#F3EBDD",
    "Teal": "#2F6F6A",
    "Rose": "#C48B8B",
    "Clay": "#B57A62",
    "Light Blue": "#8EADC4",
    "Camel": "#C19A6B",
    "Grey": "#8A8680",
    "Brown": "#6B4226",
    "Beige": "#D8C3A5",
    "Tan": "#C4A574",
    "Natural": "#D9CBB3",
    "Burgundy": "#6B2D3C",
    "Tortoise": "#6B4A2B",
    "Gold": "#B08D57",
    "Silver": "#C0C0C0",
    "Blush": "#E4C4C0",
    "Taupe": "#8A7968",
    "Cream": "#EFE6D4",
    "Stone": "#B7A99A",
    "Sage": "#8A9A7B",
    "Mustard": "#C4A035",
    "Coral": "#C96B5A",
    "Emerald": "#2F5D50",
    "Plum": "#5C3A4E",
    "Red": "#B42318",
    "Floral": "#C97B84",
    "Beige": "#D8C3A5",
}

IMAGE_ALTS: dict[str, tuple[str, str]] = {
    "harbour-cotton-crew-tee": ("Teal cotton crew-neck tee on a hanger", "White cotton crew-neck tee worn outdoors"),
    "metro-pique-polo": ("White short-sleeve collared shirt on a city street", "White textured shirt against a pink wall"),
    "studio-oversized-tee": ("Grey cotton crew-neck tee", "Beige cotton tee with a relaxed shoulder"),
    "ridge-linen-shirt": ("White textured shirt with an open collar", "White short-sleeve shirt worn outdoors"),
    "clark-oxford-shirt": ("White button-down shirt with a spread collar", "White button-down shirt close crop"),
    "alder-flannel-shirt": ("Forest green check flannel shirt from the back", "Forest green check flannel shirt"),
    "kite-slim-jeans": ("Dark slim jeans in an urban setting", "Folded blue denim jeans in several washes"),
    "kite-straight-jeans": ("Denim jeans hanging on a rail", "Stack of folded blue jeans"),
    "field-chore-jacket": ("Olive utility jacket with patch pockets", "Rust bomber-style jacket on a hanger"),
    "sienna-wrap-dress": ("Red wrap-style midi dress with a tied waist", "Wine strapless midi dress"),
    "lumen-slip-dress": ("Red sleeveless mini dress", "White off-shoulder dress on outdoor stairs"),
    "meadow-shirt-dress": ("Blue denim shirt dress with a button front", "Floral wrap dress by the sea"),
    "noor-embroidered-kurta": ("Embroidered Indian occasion wear with a sheer dupatta", "White shirt with embroidered sleeves"),
    "aria-rib-knit-top": ("White crew-neck sweatshirt laid flat", "Beige cotton top"),
    "pebble-linen-blouse": ("White blouse with embroidered sleeves", "White embroidered short-sleeve blouse"),
    "vera-high-rise-jeans": ("Blue jeans with hands resting on the thighs", "Stack of folded blue jeans"),
    "vera-wide-leg-jeans": ("Denim jeans hanging on a rail", "Folded blue denim jeans"),
    "mira-tailored-blazer": ("Woman wearing a tailored blazer", "Woman in business attire with a teal blazer"),
    "dash-court-sneaker": ("Pair of black sneakers against a white brick wall", "Black sneakers with a white sole"),
    "dash-knit-runner": ("Black knit running shoe with a white sole", "Black sneakers with a white sole"),
    "pulse-street-high-top": ("Patterned high-top sneakers on a wooden beam", "Pair of black sneakers"),
    "monroe-leather-derby": ("Brown leather derby shoes", "Black leather dress shoes"),
    "monroe-penny-loafer": ("Brown leather penny loafer with a white sole", "Brown leather penny loafer"),
    "solea-leather-sandal": ("Leather platform sandals with an ankle strap", "Leather sandals with a wooden sole"),
    "transit-work-backpack": ("Black fashion backpack", "Black backpack on a plain background"),
    "transit-daypack": ("Brown leather daypack", "Casual black backpack"),
    "marlow-leather-tote": ("Black leather tote with strap options", "Structured blue handbag"),
    "marlow-mini-crossbody": ("Pink mini shoulder bag", "Leather handbag on a bed"),
    "cove-canvas-tote": ("Natural canvas tote bag", "Canvas tote beside a clothing rail"),
    "marlow-weekend-duffel": ("Leather duffel bag handle detail", "Leather bag on a bed"),
    "holt-leather-belt": ("Brown leather belt with a metal buckle", "Close-up of blue jeans with a belt"),
    "holt-bifold-wallet": ("Brown leather bifold wallet", "Brown leather card holder"),
    "holt-card-holder": ("Brown leather card holder", "Brown leather bifold wallet"),
    "solis-round-sunglasses": ("Round gold-tone sunglasses on a white surface", "Round sunglasses with dark lenses"),
    "solis-aviator-sunglasses": ("Round gold-tone sunglasses", "Round sunglasses with dark lenses"),
    "vesper-classic-watch": ("Minimal analog watch with a leather strap", "Wooden watches with leather straps"),
    "vesper-mesh-watch": ("Wooden watches with leather straps", "Minimal analog watch with a leather strap"),
    "lumen-silk-scarf": ("Plaid scarf worn with a coat", "Person holding coffee while wearing a plaid scarf"),
    "alder-wool-beanie": ("Ribbed knit beanie worn outdoors", "Green ribbed beanie from behind"),
    "sienna-hoop-earrings": ("Gold-tone hoop earrings on stones", "Twisted gold hoop earrings"),
    "draft-archive-tee": ("Plain black crew-neck tee", "Teal cotton crew-neck tee"),
    "archived-court-sneaker": ("Pair of black sneakers", "Black sneakers with a white sole"),
}


def _sku_prefix(slug: str, explicit: str | None = None) -> str:
    if explicit:
        return explicit
    return slug.replace("-", "")[:10].upper()


def _variants(
    sku_prefix: str,
    colors: list[str],
    sizes: list[str],
    price_paise: int,
    compare_at: int | None,
    stock: int,
    out_of_stock: set[tuple[str, str]] | None = None,
) -> list[dict]:
    rows: list[dict] = []
    unavailable = out_of_stock or set()
    for color in colors:
        for size in sizes:
            sku = f"{sku_prefix}-{color[:3].upper()}-{size.replace(' ', '').upper()}"
            rows.append(
                {
                    "sku": sku,
                    "color": color,
                    "color_hex": COLOR_HEX.get(color, "#8A8175"),
                    "size": size,
                    "price_paise": price_paise,
                    "compare_at_price_paise": compare_at,
                    "stock_quantity": 0 if (color, size) in unavailable else stock,
                }
            )
    return rows


def _images(slug: str, name: str, colors: list[str]) -> list[dict]:
    primary_alt, secondary_alt = IMAGE_ALTS.get(slug, (f"{name}, front view", f"{name}, detail view"))
    views = [
        ("front", primary_alt),
        ("detail", secondary_alt),
        ("angle", f"{name}, alternate angle"),
        ("worn", f"{name}, styled view"),
    ]
    images: list[dict] = []
    for index, (view_kind, alt_text) in enumerate(views):
        images.append(
            {
                "url": f"/catalog/{slug}-{index + 1}.jpg",
                "alt_text": alt_text[:160],
                "sort_order": index,
                "is_primary": index == 0,
                "color": None,
                "view_kind": view_kind,
            }
        )
    return images


def _product(
    *,
    name: str,
    slug: str,
    brand: str,
    category: str,
    description: str,
    price_paise: int,
    compare_at: int | None,
    colors: list[str],
    sizes: list[str],
    featured: bool = False,
    new_arrival: bool = False,
    status: str = "active",
    stock: int = 8,
    out_of_stock: set[tuple[str, str]] | None = None,
    style: str = "everyday",
    sku_prefix: str | None = None,
) -> dict:
    return {
        "name": name,
        "slug": slug,
        "brand": brand,
        "category": category,
        "description": description,
        "status": status,
        "is_featured": featured,
        "is_new_arrival": new_arrival,
        "style": style,
        "images": _images(slug, name, colors),
        "variants": _variants(
            _sku_prefix(slug, sku_prefix),
            colors,
            sizes,
            price_paise,
            compare_at,
            stock,
            out_of_stock,
        ),
    }


PRODUCTS: list[dict] = [
    _product(name="Harbour Cotton Crew Tee", slug="harbour-cotton-crew-tee", brand="Harbour", category="mens-t-shirts", description="A mid-weight cotton crew neck tee with a clean urban fit.", price_paise=89900, compare_at=119900, colors=["Black", "White", "Navy"], sizes=CLOTHING_SIZES, featured=True, new_arrival=True, out_of_stock={("Black", "S")}),
    _product(name="Metro Pique Polo", slug="metro-pique-polo", brand="Metro Line", category="mens-t-shirts", description="Breathable pique polo with a two-button placket for weekday wear.", price_paise=129900, compare_at=159900, colors=["Olive", "White"], sizes=CLOTHING_SIZES, featured=True),
    _product(name="Studio Oversized Tee", slug="studio-oversized-tee", brand="North Studio", category="mens-t-shirts", description="Dropped-shoulder oversized tee in garment-dyed cotton.", price_paise=109900, compare_at=None, colors=["Charcoal", "Sand"], sizes=CLOTHING_SIZES, new_arrival=True),
    _product(name="Ridge Linen Shirt", slug="ridge-linen-shirt", brand="Ridge", category="mens-shirts", description="Lightweight linen shirt with a relaxed collar for warm days.", price_paise=189900, compare_at=229900, colors=["White", "Sky"], sizes=CLOTHING_SIZES, featured=True),
    _product(name="Clark Oxford Shirt", slug="clark-oxford-shirt", brand="Clark & Co", category="mens-shirts", description="White button-down shirt with a spread collar and a chest pocket.", price_paise=169900, compare_at=None, colors=["Blue", "White"], sizes=CLOTHING_SIZES),
    _product(name="Alder Flannel Shirt", slug="alder-flannel-shirt", brand="Alder", category="mens-shirts", description="Forest green check flannel shirt with buttoned cuffs.", price_paise=179900, compare_at=219900, colors=["Forest", "Rust"], sizes=CLOTHING_SIZES, new_arrival=True),
    _product(name="Kite Slim Jeans", slug="kite-slim-jeans", brand="Kite Denim", category="mens-jeans", description="Slim-fit stretch denim with a mid rise and clean wash.", price_paise=249900, compare_at=299900, colors=["Indigo", "Black"], sizes=["30", "32", "34", "36"], featured=True),
    _product(name="Kite Straight Jeans", slug="kite-straight-jeans", brand="Kite Denim", category="mens-jeans", description="Straight-leg jeans with a comfortable seat and taper below the knee.", price_paise=239900, compare_at=None, colors=["Mid Blue"], sizes=["30", "32", "34", "36"]),
    _product(name="Field Chore Jacket", slug="field-chore-jacket", brand="Fieldwork", category="mens-jackets", description="Cotton chore jacket with patch pockets and a relaxed silhouette.", price_paise=349900, compare_at=429900, colors=["Khaki", "Navy"], sizes=CLOTHING_SIZES, featured=True, new_arrival=True, style="outerwear"),
    _product(name="Sienna Wrap Dress", slug="sienna-wrap-dress", brand="Sienna", category="womens-dresses", description="Midi wrap dress with a self-tie waist and soft viscose drape.", price_paise=279900, compare_at=349900, colors=["Wine", "Black"], sizes=CLOTHING_SIZES, featured=True),
    _product(name="Lumen Slip Dress", slug="lumen-slip-dress", brand="Lumen", category="womens-dresses", description="Bias-cut slip dress that works alone or under a jacket.", price_paise=219900, compare_at=None, colors=["Champagne", "Black"], sizes=CLOTHING_SIZES, new_arrival=True),
    _product(name="Meadow Shirt Dress", slug="meadow-shirt-dress", brand="Meadow", category="womens-dresses", description="Cotton shirt dress with a removable belt and rolled sleeves.", price_paise=199900, compare_at=249900, colors=["Olive", "White"], sizes=CLOTHING_SIZES),
    _product(name="Noor Embroidered Kurta", slug="noor-embroidered-kurta", brand="Noor", category="womens-tops", description="Straight kurta with tonal embroidery and side slits.", price_paise=189900, compare_at=239900, colors=["Ivory", "Teal"], sizes=CLOTHING_SIZES, featured=True),
    _product(name="Aria Rib Knit Top", slug="aria-rib-knit-top", brand="Aria", category="womens-tops", description="Fitted rib-knit top with a square neckline.", price_paise=99900, compare_at=129900, colors=["Black", "Rose"], sizes=CLOTHING_SIZES, new_arrival=True),
    _product(name="Pebble Linen Blouse", slug="pebble-linen-blouse", brand="Pebble", category="womens-tops", description="Airy linen blouse with a concealed placket.", price_paise=159900, compare_at=None, colors=["White", "Clay"], sizes=CLOTHING_SIZES),
    _product(name="Vera High Rise Jeans", slug="vera-high-rise-jeans", brand="Vera", category="womens-jeans", description="High-rise skinny jeans with stretch for all-day wear.", price_paise=229900, compare_at=279900, colors=["Indigo", "Black"], sizes=["26", "28", "30", "32"], featured=True),
    _product(name="Vera Wide Leg Jeans", slug="vera-wide-leg-jeans", brand="Vera", category="womens-jeans", description="Wide-leg denim with a high waist and clean hem.", price_paise=249900, compare_at=None, colors=["Light Blue"], sizes=["26", "28", "30", "32"], new_arrival=True),
    _product(name="Mira Tailored Blazer", slug="mira-tailored-blazer", brand="Mira", category="womens-outerwear", description="Single-breasted blazer with a nipped waist and structured shoulder.", price_paise=399900, compare_at=499900, colors=["Black", "Camel"], sizes=CLOTHING_SIZES, featured=True, style="tailored"),
    _product(name="Dash Court Sneaker", slug="dash-court-sneaker", brand="Dash", category="sneakers", description="Leather court sneaker with a cushioned insole and a white sole.", price_paise=349900, compare_at=429900, colors=["White", "Black"], sizes=SHOE_SIZES, featured=True, new_arrival=True, out_of_stock={("White", "6")}),
    _product(name="Dash Knit Runner", slug="dash-knit-runner", brand="Dash", category="sneakers", description="Breathable knit runner for commuting and weekend walks.", price_paise=399900, compare_at=None, colors=["Grey", "Navy"], sizes=SHOE_SIZES),
    _product(name="Pulse Street High Top", slug="pulse-street-high-top", brand="Pulse", category="sneakers", description="High-top sneaker with a padded collar and durable canvas upper.", price_paise=329900, compare_at=379900, colors=["Black", "Olive"], sizes=SHOE_SIZES, new_arrival=True),
    _product(name="Monroe Leather Derby", slug="monroe-leather-derby", brand="Monroe", category="formal-shoes", description="Polished brown leather derby shoes with a textured toe panel.", price_paise=459900, compare_at=549900, colors=["Brown", "Black"], sizes=SHOE_SIZES, featured=True),
    _product(name="Monroe Penny Loafer", slug="monroe-penny-loafer", brand="Monroe", category="formal-shoes", description="Brown leather penny loafer with a contrast white sole.", price_paise=429900, compare_at=None, colors=["Tan", "Black"], sizes=SHOE_SIZES),
    _product(name="Solea Leather Sandal", slug="solea-leather-sandal", brand="Solea", category="sandals", description="Minimal leather sandal with an adjustable strap.", price_paise=179900, compare_at=219900, colors=["Tan", "Black"], sizes=SHOE_SIZES, style="casual"),
    _product(name="Transit Work Backpack", slug="transit-work-backpack", brand="Transit", category="backpacks", description="Black leather backpack with a front zip pocket and adjustable straps.", price_paise=299900, compare_at=369900, colors=["Black", "Navy"], sizes=ONE_SIZE, featured=True),
    _product(name="Transit Daypack", slug="transit-daypack", brand="Transit", category="backpacks", description="Compact daypack for city walks and short commutes.", price_paise=199900, compare_at=None, colors=["Olive", "Black"], sizes=ONE_SIZE, new_arrival=True),
    _product(name="Marlow Leather Tote", slug="marlow-leather-tote", brand="Marlow", category="handbags", description="Structured leather tote with an interior zip pocket.", price_paise=449900, compare_at=549900, colors=["Tan", "Black"], sizes=ONE_SIZE, featured=True),
    _product(name="Marlow Mini Crossbody", slug="marlow-mini-crossbody", brand="Marlow", category="handbags", description="Mini crossbody with an adjustable strap and magnetic flap.", price_paise=279900, compare_at=329900, colors=["Black", "Burgundy"], sizes=ONE_SIZE, new_arrival=True),
    _product(name="Cove Canvas Tote", slug="cove-canvas-tote", brand="Cove", category="handbags", description="Heavy canvas tote with reinforced handles for daily errands.", price_paise=129900, compare_at=None, colors=["Natural", "Navy"], sizes=ONE_SIZE),
    _product(name="Marlow Weekend Duffel", slug="marlow-weekend-duffel", brand="Marlow", category="bags", description="Soft duffel with a shoe compartment for short trips.", price_paise=379900, compare_at=449900, colors=["Olive", "Black"], sizes=ONE_SIZE),
    _product(name="Holt Leather Belt", slug="holt-leather-belt", brand="Holt", category="belts-wallets", description="Full-grain leather belt with a brushed metal buckle.", price_paise=129900, compare_at=159900, colors=["Brown", "Black"], sizes=["32", "34", "36"], featured=True),
    _product(name="Holt Bifold Wallet", slug="holt-bifold-wallet", brand="Holt", category="belts-wallets", description="Slim bifold wallet with four card slots and a note compartment.", price_paise=149900, compare_at=None, colors=["Brown", "Black"], sizes=ONE_SIZE),
    _product(name="Holt Card Holder", slug="holt-card-holder", brand="Holt", category="belts-wallets", description="Compact card holder that fits a front pocket.", price_paise=79900, compare_at=99900, colors=["Tan", "Black"], sizes=ONE_SIZE, new_arrival=True),
    _product(name="Solis Round Sunglasses", slug="solis-round-sunglasses", brand="Solis", category="sunglasses-watches", description="Round acetate sunglasses with UV400 lenses.", price_paise=189900, compare_at=229900, colors=["Tortoise", "Black"], sizes=ONE_SIZE, featured=True),
    _product(name="Solis Aviator Sunglasses", slug="solis-aviator-sunglasses", brand="Solis", category="sunglasses-watches", description="Metal aviator frames with gradient lenses.", price_paise=209900, compare_at=None, colors=["Gold", "Silver"], sizes=ONE_SIZE),
    _product(name="Vesper Classic Watch", slug="vesper-classic-watch", brand="Vesper", category="sunglasses-watches", description="Minimal analog watch with a leather strap and date window.", price_paise=499900, compare_at=599900, colors=["Black", "Brown"], sizes=ONE_SIZE, featured=True, new_arrival=True),
    _product(name="Vesper Mesh Watch", slug="vesper-mesh-watch", brand="Vesper", category="sunglasses-watches", description="Slim mesh-strap watch with a brushed steel case.", price_paise=459900, compare_at=None, colors=["Silver", "Gold"], sizes=ONE_SIZE),
    _product(name="Lumen Silk Scarf", slug="lumen-silk-scarf", brand="Lumen", category="accessories", description="Printed silk scarf that can be worn at the neck or on a bag.", price_paise=119900, compare_at=149900, colors=["Ivory", "Rust"], sizes=ONE_SIZE, new_arrival=True),
    _product(name="Alder Wool Beanie", slug="alder-wool-beanie", brand="Alder", category="accessories", description="Ribbed wool beanie for cool mornings.", price_paise=69900, compare_at=None, colors=["Charcoal", "Camel"], sizes=ONE_SIZE),
    _product(name="Sienna Hoop Earrings", slug="sienna-hoop-earrings", brand="Sienna", category="accessories", description="Lightweight gold-tone hoop earrings for daily wear.", price_paise=89900, compare_at=119900, colors=["Gold"], sizes=ONE_SIZE),
    _product(name="Draft Archive Tee", slug="draft-archive-tee", brand="Harbour", category="mens-t-shirts", description="Unpublished sample tee used to confirm drafts stay hidden.", price_paise=79900, compare_at=None, colors=["Black"], sizes=["M"], status="draft", stock=3),
    _product(name="Archived Court Sneaker", slug="archived-court-sneaker", brand="Dash", category="sneakers", description="Archived sneaker used to confirm hidden catalogue items.", price_paise=299900, compare_at=None, colors=["White"], sizes=["8"], status="archived", stock=0),
]

def product_count() -> int:
    return len(PRODUCTS)
