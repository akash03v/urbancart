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


def _pexels(photo_id: str, alt: str, view_kind: str) -> dict:
    return {
        "source": "Pexels",
        "id": photo_id,
        "url": f"https://images.pexels.com/photos/{photo_id}/pexels-photo-{photo_id}.jpeg?auto=compress&cs=tinysrgb&w=1400",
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
    "clark-oxford-shirt": {
        "color": "White",
        "images": [_pexels("28576622", "White button-down shirt with a spread collar and chest pocket", "detail")],
    },
    "alder-flannel-shirt": {
        "color": "Forest",
        "images": [_pexels("212951", "Forest green check flannel shirt worn from the back", "angle")],
    },
    "monroe-penny-loafer": {
        "color": "Brown",
        "images": [_pexels("25381178", "Brown leather penny loafer with a contrast white sole", "front")],
    },
    "harbour-wool-overshirt": {
        "color": "Grey",
        "images": [_pexels("13094146", "Grey brushed overshirt with two chest pockets", "front")],
    },
    "meadow-poplin-shirt": {
        "color": "White",
        "images": [_pexels("15628210", "Oversized white button-down shirt with a relaxed drape", "front")],
    },
    "vera-straight-jeans": {
        "color": "Light Blue",
        "images": [_pexels("17745134", "Light blue high-rise straight jeans", "front")],
    },
    "ridge-band-collar-linen-shirt": {
        "color": "Cream",
        "images": [_pexels("22441297", "Cream linen shirt with a band collar on a hanger", "front")],
    },
    "harbour-classic-white-tee": {
        "color": "White",
        "images": [_pexels("11671964", "White crew-neck tee hanging on a white hanger", "front")],
    },
    "harbour-everyday-white-tee": {
        "color": "White",
        "images": [_unsplash("photo-1521572163474-6864f9cf17ab", "Plain white crew-neck tee worn with dark trousers", "front")],
    },
    "studio-cropped-white-tee": {
        "color": "White",
        "images": [_pexels("8148576", "Cropped white crew-neck tee on a black hanger", "front")],
    },
    "clark-stand-collar-shirt": {
        "color": "Blue",
        "images": [_pexels("19206561", "Blue stand-collar shirt on a mannequin", "detail")],
    },
    "clark-white-dress-shirt": {
        "color": "White",
        "images": [_unsplash("photo-1598033129183-c4f50c736f10", "White long-sleeve dress shirt with a pointed collar", "front")],
    },
    "ridge-khaki-chinos": {
        "color": "Khaki",
        "images": [_unsplash("photo-1473966968600-fa801b869a1a", "Khaki slim chinos with a tapered ankle", "front")],
    },
    "harbour-crew-sweatshirt": {
        "color": "White",
        "images": [_unsplash("photo-1620799140408-edc6dcb6d633", "White crew-neck sweatshirt laid flat", "front")],
    },
    "field-black-puffer": {
        "color": "Black",
        "images": [_pexels("16341730", "Black quilted puffer jacket with a zip front", "detail")],
    },
    "vera-paperbag-jeans": {
        "color": "Light Blue",
        "images": [_pexels("39457820", "Light blue paperbag jeans with a self-tie waist", "front")],
    },
    "vera-dark-indigo-jean": {
        "color": "Indigo",
        "images": [_pexels("39457759", "Dark indigo high-rise skinny jeans", "front")],
    },
    "pebble-eyelet-blouse": {
        "color": "White",
        "images": [_pexels("39457515", "White eyelet blouse with short sleeves, shown from the back", "angle")],
    },
    "pebble-black-strapless-top": {
        "color": "Black",
        "images": [_pexels("29850505", "Black strapless ruched top", "front")],
    },
    "lumen-off-shoulder-dress": {
        "color": "White",
        "images": [_unsplash("photo-1515372039744-b8f02a3ae446", "White off-shoulder mini dress with a ruffled neckline", "front")],
    },
    "meadow-floral-wrap-dress": {
        "color": "Floral",
        "images": [_unsplash("photo-1496747611176-843222e1e57c", "Cream floral wrap dress with a tie waist", "front")],
    },
    "sienna-red-gown": {
        "color": "Red",
        "images": [_unsplash("photo-1595777457583-95e059d581b8", "Red sleeveless floor-length gown", "front")],
    },
    "sienna-floral-shirt-dress": {
        "color": "Floral",
        "images": [_unsplash("photo-1572804013309-59a88b7e92f1", "Red floral shirt dress with a full skirt and belt", "front")],
    },
    "sienna-gold-evening-dress": {
        "color": "Gold",
        "images": [_pexels("13364869", "Gold metallic strapless evening dress", "front")],
    },
    "lumen-lace-midi-dress": {
        "color": "White",
        "images": [_pexels("4554202", "White lace midi dress with long sleeves", "front")],
    },
    "lumen-crochet-poncho": {
        "color": "Cream",
        "images": [_unsplash("photo-1434389677669-e08b4cac3105", "Cream open-knit poncho with a fringe hem", "front")],
    },
    "lumen-leather-trench": {
        "color": "Black",
        "images": [_pexels("8377450", "Black leather trench coat with a self belt", "front")],
    },
    "lumen-sage-patterned-coat": {
        "color": "Sage",
        "images": [_pexels("33772511", "Sage long coat with a tonal leaf pattern", "front")],
    },
    "monroe-horsebit-loafer": {
        "color": "Beige",
        "images": [_pexels("27018338", "Beige patent loafer with a metal horsebit", "front")],
    },
    "monroe-teal-suede-brogue": {
        "color": "Teal",
        "images": [_unsplash("photo-1560343090-f0409e92791a", "Teal suede brogue with a brown sole", "front")],
    },
    "monroe-black-croc-loafer": {
        "color": "Black",
        "images": [_pexels("9992899", "Black loafer with a crocodile-embossed vamp", "front")],
    },
    "solea-brown-ankle-sandal": {
        "color": "Brown",
        "images": [_pexels("26965811", "Brown leather ankle-strap sandal with a white sole", "front")],
    },
    "solea-brown-slingback": {
        "color": "Brown",
        "images": [_pexels("36581192", "Brown leather slingback with a block heel", "front")],
    },
    "solea-brown-padded-mule": {
        "color": "Brown",
        "images": [_pexels("27174555", "Brown padded leather mule with a block heel", "front")],
    },
    "sienna-floral-stiletto": {
        "color": "Floral",
        "images": [_unsplash("photo-1543163521-1bf539c55dd2", "Blue floral pointed-toe stiletto heels", "front")],
    },
    "meadow-wide-leg-trousers": {
        "color": "Beige",
        "images": [_pexels("18173600", "Beige wide-leg trousers worn with a coordinating blazer", "front")],
    },
    "sand-wide-leg-trousers": {
        "color": "Sand",
        "images": [_pexels("27081006", "Sand wide-leg trousers with a high waist", "front")],
    },
    "lumen-rose-tapered-trousers": {
        "color": "Rose",
        "images": [_unsplash("photo-1594633312681-425c7b97ccd1", "Rose tapered trousers with patch pockets and gathered ankles", "front")],
    },
}


def public_product_count() -> int:
    return len(PHOTOGRAPHY)
