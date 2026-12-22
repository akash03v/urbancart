from app.modules.catalog.models import ProductVariant


def available_quantity(variant: ProductVariant) -> int:
    reserved = getattr(variant, "reserved_quantity", 0) or 0
    return max(variant.stock_quantity - reserved, 0)
