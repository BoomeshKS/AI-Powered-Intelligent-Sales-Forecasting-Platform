from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from backend.services.chart_data import sales_charts


def line(i, category, month, revenue, cost=0):
    sale = SimpleNamespace(id=i, sold_on=date(2026, month, 1), reference=f"I-{i}",
                           revenue=Decimal(revenue), cost=Decimal(cost) if cost is not None else None)
    return sale, SimpleNamespace(category=category, name=category)


def test_month_window_zero_absence_and_grouped_returns():
    rows = [line(i, str(i), i, i*10) for i in range(1, 10)]
    rows += [line(10, "1", 9, -50), line(11, "9", 8, 0, None)]
    result = sales_charts(rows)
    assert result["months"] == [f"2026-{m:02}" for m in range(2, 10)]
    largest, *_, other = result["categories"]
    assert largest["months"] == [None]*6 + [0, 90]
    assert other["category"] is None and other["revenue"] == 50
    assert result["negative_category"] and result["missing_cost_lines"] == 1
    assert sum(c["revenue"] for c in result["categories"]) == sum(s.revenue for s,_ in rows)


def test_scatter_sample_is_stable_and_includes_both_extremes():
    rows = [line(i, "One", 1, i-75) for i in range(250)]
    result = sales_charts(rows)
    assert result == sales_charts(rows[::-1])
    assert len({p["id"] for p in result["points"]}) == 200
    assert result["costed_lines"] == 250
    assert result["points"][0]["revenue"] == -75 and result["points"][-1]["revenue"] == 174
