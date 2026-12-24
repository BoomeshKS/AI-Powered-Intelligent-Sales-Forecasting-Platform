"""Evidence-grounded strategic recommendations with optional LLM synthesis."""
import json
from backend import llm
from backend.services.sales_analytics import get_sales_analytics


def _rule_insights(a):
    insights = []
    cats, regions = a["category_performance"], a["region_performance"]
    subs, products = a["subcategory_performance"], a["top_10_products"]
    if cats:
        best = max(cats, key=lambda x: x["total_sales"])
        insights.append({"type":"strength","title":"Top sales category","message":f"{best['product_category']} leads category revenue at {best['total_sales']:.2f}.","recommendation":"Protect availability and review whether the category's profit margin supports further growth."})
    if regions:
        best = max(regions, key=lambda x: x["total_sales"])
        weak = min(regions, key=lambda x: x["total_sales"])
        insights.append({"type":"opportunity","title":"Regional performance gap","message":f"{best['region']} leads revenue while {weak['region']} is lowest among reported regions.","recommendation":f"Compare conversion, product mix and discounting in {weak['region']} with {best['region']} before reallocating sales effort."})
    for item in subs:
        if item["total_profit"] < 0:
            insights.append({"type":"warning","title":"Loss-making subcategory","message":f"{item['product_sub_category']} has cumulative profit of {item['total_profit']:.2f}.","recommendation":"Review discount levels, unit costs, shipping and return rates before scaling this subcategory."})
    for item in products:
        if item["total_profit"] < 0:
            insights.append({"type":"warning","title":"Loss-making top product","message":f"{item['product_name']} has revenue {item['total_sales']:.2f} but profit {item['total_profit']:.2f}.","recommendation":"Investigate pricing, discounting and fulfilment costs for this product."})
    margin = (a["total_profit"] / a["total_sales"] * 100) if a["total_sales"] else 0
    insights.append({"type":"performance","title":"Overall profit margin","message":f"Overall profit margin is {margin:.2f}%.","recommendation":"Track margin alongside revenue so growth is not pursued at the expense of profitability."})
    return insights


def generate_strategic_insights():
    a = get_sales_analytics()
    baseline = _rule_insights(a)
    payload = {"total_sales":a["total_sales"],"total_profit":a["total_profit"],"total_deals":a["total_deals"],"monthly_performance":a["monthly_performance"][-12:],"category_performance":a["category_performance"],"region_performance":a["region_performance"],"loss_making_subcategories":[x for x in a["subcategory_performance"] if x["total_profit"] < 0]}
    prompt = "You are a cautious sales strategy analyst. Based only on this aggregated sales data, return JSON {\"strategic_insights\":[{\"type\":\"strength|opportunity|warning|performance\",\"title\":\"...\",\"message\":\"...\",\"recommendation\":\"...\"}]}. Give 3-6 concise, actionable insights. Do not invent causes, customers, targets, or facts; phrase hypotheses as checks to investigate. Data: " + json.dumps(payload)
    data, provider = llm.generate_json(prompt, temperature=0.2)
    if isinstance(data, dict) and isinstance(data.get("strategic_insights"), list):
        cleaned = []
        for x in data["strategic_insights"][:8]:
            if isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() for k in ("title","message","recommendation")):
                cleaned.append({"type":x.get("type","performance") if x.get("type") in {"strength","opportunity","warning","performance"} else "performance","title":x["title"][:120],"message":x["message"][:500],"recommendation":x["recommendation"][:500]})
        if cleaned:
            return {"total_sales":a["total_sales"],"total_profit":a["total_profit"],"profit_margin_percentage":round(a["total_profit"] / a["total_sales"] * 100,2) if a["total_sales"] else 0,"total_insights":len(cleaned),"strategic_insights":cleaned,"generation_mode":"llm","provider":provider,"data_scope":"bundled sample sales data"}
    return {"total_sales":a["total_sales"],"total_profit":a["total_profit"],"profit_margin_percentage":round(a["total_profit"] / a["total_sales"] * 100,2) if a["total_sales"] else 0,"total_insights":len(baseline),"strategic_insights":baseline,"generation_mode":"rule_based_fallback","provider":provider,"data_scope":"bundled sample sales data"}
