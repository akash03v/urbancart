"""Curated, visually checked catalogue photography.

Each public product has one fixed colour and one or two photographs that
were inspected for product type, colour, crop and branding. Products
without a suitable photograph stay unpublished.
"""

from __future__ import annotations


def _unsplash(photo_id: str, alt: str, view_kind: str) -> dict:
    return {
        "source": "Unsplash",
        "id": photo_id,
        "url": f"https://images.unsplash.com/{photo_id}?w=1400&q=80",
        "alt_text": alt,
        "view_kind": view_kind,
    }


def _burst(slug: str, alt: str, view_kind: str) -> dict:
    return {
        "source": "Burst",
        "id": slug,
        "url": f"https://burst.shopifycdn.com/photos/{slug}.jpg?width=1400",
        "alt_text": alt,
        "view_kind": view_kind,
    }


PHOTOGRAPHY: dict[str, dict] = {
    "harbour-cotton-crew-tee": {
        "color": "White",
        "out_of_stock_sizes": {"S"},
        "images": [
            _unsplash(
                "photo-1581655353564-df123a1eb820",
                "White cotton crew-neck tee hanging against a dark wall",
                "front",
            ),
            _burst(
                "back-of-mens-white-shirt",
                "Back view of a white cotton crew-neck tee",
                "angle",
            ),
        ],
    },
    "field-chore-jacket": {
        "color": "Olive",
        "images": [
            _unsplash(
                "photo-1544022613-e87ca75a784a",
                "Olive utility jacket with patch pockets",
                "front",
            ),
        ],
    },
    "alder-bomber-jacket": {
        "color": "Rust",
        "images": [
            _unsplash(
                "photo-1591047139829-d91aecb6caea",
                "Rust bomber jacket with a zip front and ribbed cuffs",
                "front",
            ),
        ],
    },
    "mira-wool-coat": {
        "color": "Camel",
        "images": [
            _unsplash(
                "photo-1539533018447-63fcce2678e3",
                "Camel wool coat with a belt and wide lapels",
                "front",
            ),
        ],
    },
    "lumen-pleat-skirt": {
        "color": "Blush",
        "images": [
            _unsplash(
                "photo-1577900232427-18219b9166a0",
                "Blush pleated midi skirt",
                "front",
            ),
        ],
    },
    "vera-high-rise-jeans": {
        "color": "Light Blue",
        "images": [
            _unsplash(
                "photo-1475178626620-a4d074967452",
                "Light blue high-rise jeans",
                "front",
            ),
        ],
    },
    "dash-court-sneaker": {
        "color": "Sand",
        "out_of_stock_sizes": {"6"},
        "images": [
            _unsplash(
                "photo-1603808033192-082d6919d3e1",
                "Sand and white leather court sneakers",
                "front",
            ),
        ],
    },
    "dash-knit-runner": {
        "color": "Black",
        "images": [
            _burst(
                "black-and-white-running-shoe",
                "Black knit runner with a white sole",
                "front",
            ),
            _burst(
                "black-sneakers-with-white-sole",
                "Pair of black knit runners with white soles",
                "angle",
            ),
        ],
    },
    "monroe-leather-derby": {
        "color": "Brown",
        "images": [
            _unsplash(
                "photo-1614252235316-8c857d38b5f4",
                "Brown leather derby shoes",
                "front",
            ),
        ],
    },
    "transit-work-backpack": {
        "color": "Black",
        "images": [
            _burst(
                "black-fashion-backpack",
                "Black leather backpack, side view",
                "front",
            ),
            _burst(
                "backpack-in-black",
                "Black leather backpack, front view",
                "angle",
            ),
        ],
    },
    "transit-daypack": {
        "color": "Brown",
        "images": [
            _unsplash(
                "photo-1622560480605-d83c853bc5c3",
                "Brown leather daypack with a front pocket",
                "front",
            ),
        ],
    },
    "marlow-leather-tote": {
        "color": "Black",
        "images": [
            _burst(
                "black-tote-with-strap-options",
                "Black leather tote with shoulder straps",
                "front",
            ),
        ],
    },
    "marlow-mini-crossbody": {
        "color": "Rose",
        "images": [
            _burst(
                "over-the-shoulder-pink-purse",
                "Rose mini crossbody bag with a flap and adjustable strap",
                "front",
            ),
        ],
    },
    "cove-canvas-tote": {
        "color": "Natural",
        "images": [
            _unsplash(
                "photo-1544816155-12df9643f363",
                "Natural canvas tote with reinforced handles",
                "front",
            ),
        ],
    },
    "holt-leather-belt": {
        "color": "Brown",
        "images": [
            _unsplash(
                "photo-1624222247344-550fb60583dc",
                "Brown leather belt with a metal buckle",
                "front",
            ),
        ],
    },
    "holt-bifold-wallet": {
        "color": "Brown",
        "images": [
            _unsplash(
                "photo-1627123424574-724758594e93",
                "Brown leather bifold wallet",
                "front",
            ),
        ],
    },
    "solis-round-sunglasses": {
        "color": "Champagne",
        "images": [
            _unsplash(
                "photo-1577803645773-f96470509666",
                "Round champagne-acetate sunglasses with brown lenses",
                "front",
            ),
        ],
    },
    "vesper-dress-watch": {
        "color": "Taupe",
        "images": [
            _unsplash(
                "photo-1524592094714-0f0654e20314",
                "Slim analog dress watch with a taupe leather strap",
                "front",
            ),
        ],
    },
    "sienna-hoop-earrings": {
        "color": "Gold",
        "images": [
            _unsplash(
                "photo-1617038260897-41a1f14a8ca0",
                "Gold-tone hoop earrings on stone",
                "front",
            ),
        ],
    },
}


def public_product_count() -> int:
    return len(PHOTOGRAPHY)
