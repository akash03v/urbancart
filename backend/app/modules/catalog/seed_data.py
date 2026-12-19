"""Sample catalogue data for development and tests.

Images are temporary placeholders, not photographs of real branded goods.
"""

from __future__ import annotations

PLACEHOLDER_IMAGE = "https://placehold.co/800x1000/1f2937/f9fafb/png?text=UrbanCart+Placeholder"
PLACEHOLDER_ALT = "Temporary UrbanCart placeholder image"

CATEGORIES: list[dict] = [
    {"slug": "mens-fashion", "name": "Men's Fashion", "parent": None, "sort_order": 1, "description": "Everyday and occasion wear for men."},
    {"slug": "mens-t-shirts", "name": "Men's T-Shirts", "parent": "mens-fashion", "sort_order": 1, "description": "Cotton and performance tees."},
    {"slug": "mens-shirts", "name": "Men's Shirts", "parent": "mens-fashion", "sort_order": 2, "description": "Casual and formal shirts."},
    {"slug": "mens-jeans", "name": "Men's Jeans", "parent": "mens-fashion", "sort_order": 3, "description": "Denim fits for daily wear."},
    {"slug": "womens-fashion", "name": "Women's Fashion", "parent": None, "sort_order": 2, "description": "Contemporary clothing for women."},
    {"slug": "womens-dresses", "name": "Women's Dresses", "parent": "womens-fashion", "sort_order": 1, "description": "Day and evening dresses."},
    {"slug": "womens-tops", "name": "Women's Tops", "parent": "womens-fashion", "sort_order": 2, "description": "Blouses, knits and kurtas."},
    {"slug": "womens-jeans", "name": "Women's Jeans", "parent": "womens-fashion", "sort_order": 3, "description": "High-rise and straight denim."},
    {"slug": "footwear", "name": "Footwear", "parent": None, "sort_order": 3, "description": "Sneakers, formals and sandals."},
    {"slug": "sneakers", "name": "Sneakers", "parent": "footwear", "sort_order": 1, "description": "Everyday and lifestyle sneakers."},
    {"slug": "formal-shoes", "name": "Formal Shoes", "parent": "footwear", "sort_order": 2, "description": "Leather formals for work."},
    {"slug": "bags", "name": "Bags", "parent": None, "sort_order": 4, "description": "Backpacks, totes and handbags."},
    {"slug": "backpacks", "name": "Backpacks", "parent": "bags", "sort_order": 1, "description": "Work and travel backpacks."},
    {"slug": "handbags", "name": "Handbags", "parent": "bags", "sort_order": 2, "description": "Totes and structured handbags."},
    {"slug": "accessories", "name": "Accessories", "parent": None, "sort_order": 5, "description": "Finishing pieces for daily wear."},
    {"slug": "belts-wallets", "name": "Belts and Wallets", "parent": "accessories", "sort_order": 1, "description": "Leather belts and wallets."},
    {"slug": "sunglasses-watches", "name": "Sunglasses and Watches", "parent": "accessories", "sort_order": 2, "description": "Eyewear and watches."},
]

CLOTHING_SIZES = ["S", "M", "L", "XL"]
SHOE_SIZES = ["6", "7", "8", "9", "10"]
ONE_SIZE = ["One Size"]


def _variants(sku_prefix: str, colors: list[str], sizes: list[str], price_paise: int, compare_at: int | None, stock: int) -> list[dict]:
    rows: list[dict] = []
    for color in colors:
        for size in sizes:
            sku = f"{sku_prefix}-{color[:3].upper()}-{size.replace(' ', '').upper()}"
            rows.append(
                {
                    "sku": sku,
                    "color": color,
                    "size": size,
                    "price_paise": price_paise,
                    "compare_at_price_paise": compare_at,
                    "stock_quantity": stock,
                }
            )
    return rows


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
) -> dict:
    sku_prefix = slug.replace("-", "")[:10].upper()
    return {
        "name": name,
        "slug": slug,
        "brand": brand,
        "category": category,
        "description": description,
        "status": status,
        "is_featured": featured,
        "is_new_arrival": new_arrival,
        "images": [
            {"url": PLACEHOLDER_IMAGE, "alt_text": f"{PLACEHOLDER_ALT} for {name}", "sort_order": 0, "is_primary": True},
            {"url": PLACEHOLDER_IMAGE, "alt_text": f"{PLACEHOLDER_ALT} detail for {name}", "sort_order": 1, "is_primary": False},
        ],
        "variants": _variants(sku_prefix, colors, sizes, price_paise, compare_at, stock),
    }


PRODUCTS: list[dict] = [
    _product(name="Harbour Cotton Crew Tee", slug="harbour-cotton-crew-tee", brand="Harbour", category="mens-t-shirts", description="A mid-weight cotton crew neck tee with a clean urban fit.", price_paise=89900, compare_at=119900, colors=["Black", "White", "Navy"], sizes=CLOTHING_SIZES, featured=True, new_arrival=True),
    _product(name="Metro Pique Polo", slug="metro-pique-polo", brand="Metro Line", category="mens-t-shirts", description="Breathable pique polo with a two-button placket for weekday wear.", price_paise=129900, compare_at=159900, colors=["Olive", "White"], sizes=CLOTHING_SIZES, featured=True),
    _product(name="Studio Oversized Tee", slug="studio-oversized-tee", brand="North Studio", category="mens-t-shirts", description="Dropped-shoulder oversized tee in garment-dyed cotton.", price_paise=109900, compare_at=None, colors=["Charcoal", "Sand"], sizes=CLOTHING_SIZES, new_arrival=True),
    _product(name="Ridge Linen Shirt", slug="ridge-linen-shirt", brand="Ridge", category="mens-shirts", description="Lightweight linen shirt with a relaxed collar for warm days.", price_paise=189900, compare_at=229900, colors=["White", "Sky"], sizes=CLOTHING_SIZES, featured=True),
    _product(name="Clark Oxford Shirt", slug="clark-oxford-shirt", brand="Clark & Co", category="mens-shirts", description="Classic oxford shirt with a button-down collar and curved hem.", price_paise=169900, compare_at=None, colors=["Blue", "White"], sizes=CLOTHING_SIZES),
    _product(name="Alder Flannel Shirt", slug="alder-flannel-shirt", brand="Alder", category="mens-shirts", description="Brushed flannel shirt for cooler evenings and weekend layers.", price_paise=179900, compare_at=219900, colors=["Forest", "Rust"], sizes=CLOTHING_SIZES, new_arrival=True),
    _product(name="Kite Slim Jeans", slug="kite-slim-jeans", brand="Kite Denim", category="mens-jeans", description="Slim-fit stretch denim with a mid rise and clean wash.", price_paise=249900, compare_at=299900, colors=["Indigo", "Black"], sizes=["30", "32", "34", "36"], featured=True),
    _product(name="Kite Straight Jeans", slug="kite-straight-jeans", brand="Kite Denim", category="mens-jeans", description="Straight-leg jeans with a comfortable seat and taper below the knee.", price_paise=239900, compare_at=None, colors=["Mid Blue"], sizes=["30", "32", "34", "36"]),
    _product(name="Field Chore Jacket", slug="field-chore-jacket", brand="Fieldwork", category="mens-fashion", description="Cotton chore jacket with patch pockets and a relaxed silhouette.", price_paise=349900, compare_at=429900, colors=["Khaki", "Navy"], sizes=CLOTHING_SIZES, featured=True, new_arrival=True),
    _product(name="Sienna Wrap Dress", slug="sienna-wrap-dress", brand="Sienna", category="womens-dresses", description="Midi wrap dress with a self-tie waist and soft viscose drape.", price_paise=279900, compare_at=349900, colors=["Wine", "Black"], sizes=CLOTHING_SIZES, featured=True),
    _product(name="Lumen Slip Dress", slug="lumen-slip-dress", brand="Lumen", category="womens-dresses", description="Bias-cut slip dress that works alone or under a jacket.", price_paise=219900, compare_at=None, colors=["Champagne", "Black"], sizes=CLOTHING_SIZES, new_arrival=True),
    _product(name="Meadow Shirt Dress", slug="meadow-shirt-dress", brand="Meadow", category="womens-dresses", description="Cotton shirt dress with a removable belt and rolled sleeves.", price_paise=199900, compare_at=249900, colors=["Olive", "White"], sizes=CLOTHING_SIZES),
    _product(name="Noor Embroidered Kurta", slug="noor-embroidered-kurta", brand="Noor", category="womens-tops", description="Straight kurta with tonal embroidery and side slits.", price_paise=189900, compare_at=239900, colors=["Ivory", "Teal"], sizes=CLOTHING_SIZES, featured=True),
    _product(name="Aria Rib Knit Top", slug="aria-rib-knit-top", brand="Aria", category="womens-tops", description="Fitted rib-knit top with a square neckline.", price_paise=99900, compare_at=129900, colors=["Black", "Rose"], sizes=CLOTHING_SIZES, new_arrival=True),
    _product(name="Pebble Linen Blouse", slug="pebble-linen-blouse", brand="Pebble", category="womens-tops", description="Airy linen blouse with a concealed placket.", price_paise=159900, compare_at=None, colors=["White", "Clay"], sizes=CLOTHING_SIZES),
    _product(name="Vera High Rise Jeans", slug="vera-high-rise-jeans", brand="Vera", category="womens-jeans", description="High-rise skinny jeans with stretch for all-day wear.", price_paise=229900, compare_at=279900, colors=["Indigo", "Black"], sizes=["26", "28", "30", "32"], featured=True),
    _product(name="Vera Wide Leg Jeans", slug="vera-wide-leg-jeans", brand="Vera", category="womens-jeans", description="Wide-leg denim with a high waist and clean hem.", price_paise=249900, compare_at=None, colors=["Light Blue"], sizes=["26", "28", "30", "32"], new_arrival=True),
    _product(name="Mira Tailored Blazer", slug="mira-tailored-blazer", brand="Mira", category="womens-fashion", description="Single-breasted blazer with a nipped waist and structured shoulder.", price_paise=399900, compare_at=499900, colors=["Black", "Camel"], sizes=CLOTHING_SIZES, featured=True),
    _product(name="Dash Court Sneaker", slug="dash-court-sneaker", brand="Dash", category="sneakers", description="Leather court sneaker with a cushioned insole and gum sole.", price_paise=349900, compare_at=429900, colors=["White", "Black"], sizes=SHOE_SIZES, featured=True, new_arrival=True),
    _product(name="Dash Knit Runner", slug="dash-knit-runner", brand="Dash", category="sneakers", description="Breathable knit runner for commuting and weekend walks.", price_paise=399900, compare_at=None, colors=["Grey", "Navy"], sizes=SHOE_SIZES),
    _product(name="Pulse Street High Top", slug="pulse-street-high-top", brand="Pulse", category="sneakers", description="High-top sneaker with a padded collar and durable canvas upper.", price_paise=329900, compare_at=379900, colors=["Black", "Olive"], sizes=SHOE_SIZES, new_arrival=True),
    _product(name="Monroe Leather Derby", slug="monroe-leather-derby", brand="Monroe", category="formal-shoes", description="Polished leather derby with a stitched toe and leather sole.", price_paise=459900, compare_at=549900, colors=["Brown", "Black"], sizes=SHOE_SIZES, featured=True),
    _product(name="Monroe Penny Loafer", slug="monroe-penny-loafer", brand="Monroe", category="formal-shoes", description="Classic penny loafer that works with denim or tailoring.", price_paise=429900, compare_at=None, colors=["Tan", "Black"], sizes=SHOE_SIZES),
    _product(name="Solea Leather Sandal", slug="solea-leather-sandal", brand="Solea", category="footwear", description="Minimal leather sandal with an adjustable strap.", price_paise=179900, compare_at=219900, colors=["Tan", "Black"], sizes=SHOE_SIZES),
    _product(name="Transit Work Backpack", slug="transit-work-backpack", brand="Transit", category="backpacks", description="Padded laptop backpack with a trolley sleeve and water-resistant shell.", price_paise=299900, compare_at=369900, colors=["Black", "Navy"], sizes=ONE_SIZE, featured=True),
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
