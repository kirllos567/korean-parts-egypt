from decimal import Decimal, ROUND_HALF_UP


def unit_price(product, user=None, special=None):
    """Lowest of public price, customer-specific price and approved wholesale discount."""
    base = product["sale_price"] if product["sale_price"] is not None else product["price"]
    options = [base]
    if user and user["account_type"] == "wholesale":
        if special is not None:
            options.append(special)
        if user["wholesale_discount_pct"]:
            options.append((product["price"] * (100 - user["wholesale_discount_pct"]) / 100).quantize(Decimal("0.01"), ROUND_HALF_UP))
    return min(options)
