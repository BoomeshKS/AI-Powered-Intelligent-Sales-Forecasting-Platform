"""Display series derived from the same filtered invoice lines as the sales KPIs."""
from collections import defaultdict
from decimal import Decimal


def sales_charts(rows):
    categories = defaultdict(Decimal)
    monthly = defaultdict(lambda: defaultdict(Decimal))
    points = []
    for sale, product in rows:
        month = sale.sold_on.strftime("%Y-%m")
        categories[product.category] += sale.revenue
        monthly[month][product.category] += sale.revenue
        if sale.cost is not None:
            points.append({
                "id": sale.id, "reference": sale.reference, "product": product.name,
                "date": sale.sold_on, "revenue": sale.revenue, "profit": sale.revenue - sale.cost,
            })

    months = sorted(monthly)[-8:]
    names = sorted(categories, key=lambda name: (-categories[name], name))
    groups = [[name] for name in names[:6]] if len(names) <= 6 else [[name] for name in names[:5]] + [names[5:]]
    series = []
    for group in groups:
        combined = len(group) > 1
        series.append({
            "name": f"Other ({len(group)} categories)" if combined else group[0],
            "category": None if combined else group[0],
            "revenue": sum(categories[name] for name in group),
            "months": [
                sum(monthly[month][name] for name in group if name in monthly[month])
                if any(name in monthly[month] for name in group) else None
                for month in months
            ],
        })

    # Evenly sample the revenue-ordered population, including both extremes.
    points.sort(key=lambda point: (point["revenue"], point["id"]))
    known = len(points)
    limit = 200
    if known > limit:
        points = [points[i * (known - 1) // (limit - 1)] for i in range(limit)]
    return {
        "categories": series, "months": months,
        "negative_category": any(amount < 0 for amount in categories.values()),
        "points": points, "costed_lines": known, "missing_cost_lines": len(rows) - known,
    }
