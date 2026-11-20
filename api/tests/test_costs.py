from decimal import Decimal

from app.services.costs import annualize_eur, build_cost_response, calculate_total_eur


def test_annualize_and_total_include_one_time_and_annual_costs():
    selected = {
        "housing": {"amount_eur": 300, "period": "month"},
        "living": {"amount_eur": 200, "period": "month"},
        "insurance": {"amount_eur": 100, "period": "year"},
        "visa": {"amount_eur": 50, "period": "once"},
        "flight": {"amount_eur": 80, "period": "once"},
        "startup": {"amount_eur": 150, "period": "once"},
    }
    total, missing = calculate_total_eur({"tuition_eur": 500, "application_fee_eur": 20}, selected)
    assert annualize_eur(Decimal("12.5"), "month") == Decimal("150.0")
    assert total == Decimal("6900")
    assert not missing


def test_cost_response_converts_to_dzd_and_classifies_affordability():
    selected = {key: {"amount_eur": 0, "period": "year"} for key in ("housing", "living", "insurance", "visa", "flight", "startup")}
    for item in selected.values():
        item.update({"scenario": "budget", "city": None, "refreshed_at": None, "needs_review": False,
                     "source_urls": [], "sample_size": None, "origin": "seed", "amount_min": None, "amount_max": None})
    response = build_cost_response(
        {"id": "abc", "tuition_eur": 100, "application_fee_eur": 0}, selected,
        {"rate_dzd": 150, "rate_type": "official", "source": "api", "fetched_at": None},
        budget_dzd=14_000, agency_margin=Decimal("0.3"), scenario="budget",
    )
    assert response["scenario"] == "budget"
    assert response["total_dzd"] == 15_000
    assert response["affordability"] == {"status": "tight", "gap_dzd": 1_000}
    assert not response["agency_suggestion"]


def test_missing_catalogue_categories_do_not_create_a_fake_total():
    total, missing = calculate_total_eur({"tuition_eur": 0, "application_fee_eur": 0}, {})
    assert total == 0
    assert set(missing) == {"housing", "living", "insurance", "visa", "flight", "startup"}
