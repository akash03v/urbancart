from html import escape


def _money(paise: int) -> str:
    return f"₹{paise / 100:,.2f}"


def branded_email(*, title: str, intro: str, rows: list[tuple[str, str]], footer: str) -> tuple[str, str]:
    text_lines = [title, "", intro, ""]
    html_rows = []
    for label, value in rows:
        text_lines.append(f"{label}: {value}")
        html_rows.append(
            f"<tr><td style='padding:6px 0;color:#6b6258'>{escape(label)}</td>"
            f"<td style='padding:6px 0;text-align:right'>{escape(value)}</td></tr>"
        )
    text_lines.extend(["", footer])
    html = f"""
    <div style="font-family:Georgia,serif;background:#f6f1e8;padding:24px;color:#2b2723">
      <div style="max-width:560px;margin:0 auto;background:#fff;border:1px solid #e6ddd0;padding:28px">
        <p style="letter-spacing:0.18em;font-size:11px;text-transform:uppercase;color:#8a7d70">UrbanCart demo store</p>
        <h1 style="font-weight:normal;font-size:28px;margin:8px 0 16px">{escape(title)}</h1>
        <p style="font-family:Arial,sans-serif;font-size:14px;line-height:1.6">{escape(intro)}</p>
        <table style="width:100%;font-family:Arial,sans-serif;font-size:14px;margin-top:16px">{''.join(html_rows)}</table>
        <p style="font-family:Arial,sans-serif;font-size:12px;color:#8a7d70;margin-top:24px">{escape(footer)}</p>
      </div>
    </div>
    """
    return "\n".join(text_lines), html


def order_rows(order) -> list[tuple[str, str]]:
    return [
        ("Order", order.order_number),
        ("Payment method", "Cash on Delivery" if order.payment_method == "cod" else "Online Payment"),
        ("Total", _money(order.total_paise)),
        ("Status", order.status.replace("_", " ")),
    ]
