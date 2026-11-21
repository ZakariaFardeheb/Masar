"""AI-07 (rule R4): search -> LLM extracts offers -> CODE filters and computes the figures."""
import os
from urllib.parse import urlparse

import httpx

from app.ai.client import LLMClient, load_prompt
from app.ai.schemas import Offers

MIN_OFFERS = 5


def search(query: str, domains: list[str]) -> list[dict]:
    """Example with Tavily. If the team chose another search API, change ONLY this function.
    Must return [{'url': ..., 'content': ...}]"""
    r = httpx.post("https://api.tavily.com/search", timeout=30, json={
        "api_key": os.environ["SEARCH_API_KEY"], "query": query,
        "include_domains": domains, "max_results": 10})
    r.raise_for_status()
    return [{"url": x["url"], "content": x["content"]} for x in r.json()["results"]]


def percentile(values: list[float], p: float) -> float:
    v = sorted(values)
    k = (len(v) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (k - lo), 2)


def compute_figures(offers: list[dict], previous: dict | None) -> dict:
    """offers = monthly housing offers. previous = last figures {'standard': 450, 'admin_verified': False} or None."""
    good = [o["price"] for o in offers
            if o["student_suitable"] and not o["luxury"] and o["period"] == "month"
            and 100 <= o["price"] <= 2000]
    if previous and previous.get("admin_verified"):
        return {**previous, "status": "kept_admin_verified"}
    if len(good) < MIN_OFFERS:
        return {**(previous or {}), "status": "thin", "sample_size": len(good)}
    result = {"budget": percentile(good, 25), "standard": percentile(good, 50),
              "comfortable": percentile(good, 75), "range": [percentile(good, 10), percentile(good, 90)],
              "sample_size": len(good), "status": "ok"}
    if previous and previous.get("standard"):
        change = abs(result["standard"] - previous["standard"]) / previous["standard"]
        result["flag_big_change"] = change > 0.30
    return result


def research_city(city: str, country: str, domains: list[str], previous: dict | None) -> dict:
    version, system = load_prompt("cost_research")
    results = search(f"logement étudiant {city} loyer prix", domains)
    text = "\n\n".join(f"URL: {r['url']}\n{r['content'][:1500]}" for r in results)
    offers = LLMClient().complete_json("cost_research", os.environ["AI_MODEL_SMALL"], version, system,
                                       f"City: {city}, {country}\n\n{text}", Offers)
    allowed = [
        o.model_dump()
        for o in offers.offers
        if (host := (urlparse(o.url).hostname or "").lower().removeprefix("www."))
        and any(host == domain or host.endswith("." + domain) for domain in domains)
    ]
    figures = compute_figures(allowed, previous)
    figures["sources"] = sorted({o["url"] for o in allowed})[:5]
    return figures


def research_city_costs(city: str, country: str, domains: list[str]) -> dict[str, list[dict]]:
    """Return raw source-backed offers for the deterministic database worker."""
    version, system = load_prompt("cost_research")
    results = search(f"student housing and student health insurance prices in {city}, {country}", domains)
    evidence = "\n\n".join(f"URL: {item['url']}\n{item['content'][:1500]}" for item in results)
    parsed = LLMClient().complete_json(
        "cost_research",
        os.environ["AI_MODEL_SMALL"],
        version,
        system,
        f"City: {city}, {country}\nTrusted domains: {domains}\n\n{evidence}",
        Offers,
    )
    output = {"housing": [], "insurance": []}
    for offer in parsed.offers:
        value = offer.model_dump()
        host = (urlparse(offer.url).hostname or "").lower().removeprefix("www.")
        if any(host == domain or host.endswith("." + domain) for domain in domains):
            output[offer.category].append(value)
    return output
