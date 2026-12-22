from datetime import datetime


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _money(paise: int) -> str:
    return f"INR {paise / 100:,.2f}"


def build_receipt_pdf(order) -> bytes:
    placed = order.placed_at or order.created_at
    if isinstance(placed, datetime):
        date_label = placed.strftime("%d %b %Y %H:%M UTC")
    else:
        date_label = str(placed)
    method = "Cash on Delivery" if order.payment_method == "cod" else "Online Payment"
    lines = [
        "URBANCART DEMO STORE",
        "DEMO / TEST RECEIPT - NOT A TAX INVOICE",
        "This document is generated for a local demo store.",
        "GST registration and merchant tax details are not provided.",
        "",
        f"Order number: {order.order_number}",
        f"Order date: {date_label}",
        f"Payment method: {method}",
        f"Payment status: {order.payment_status.replace('_', ' ')}",
        f"Order status: {order.status.replace('_', ' ')}",
        "",
        "Items",
    ]
    for item in order.items:
        lines.append(
            f"{item.product_name} ({item.variant_label}) x {item.quantity}  {_money(item.line_total_paise)}"
        )
    lines.extend(
        [
            "",
            f"Subtotal: {_money(order.subtotal_paise)}",
            f"Discount: {_money(order.discount_paise)}",
            f"Shipping: {_money(order.shipping_paise)}",
            f"Total: {_money(order.total_paise)}",
            "",
            "UrbanCart demo receipt. Not valid for tax, accounting or legal use.",
        ]
    )
    content_lines = ["BT", "/F1 11 Tf", "50 780 Td", "14 TL"]
    for index, line in enumerate(lines):
        prefix = "T*" if index else ""
        content_lines.append(f"{prefix}({_escape(line)}) Tj")
    content_lines.append("ET")
    stream = "\n".join(content_lines).encode("latin-1", errors="replace")
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        b"4 0 obj << /Length " + str(len(stream)).encode() + b" >> stream\n" + stream + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(output))
        output.extend(obj)
    xref_at = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF\n".encode()
    )
    return bytes(output)
