from app.services.agencies import _distance, trust_breakdown


def test_trust_score_awards_only_ok_signals_and_verified_sample_threshold():
    signals = [
        {"signal": "rc_verified", "status": "ok", "evidence_url": "https://example.test/rc", "ai_flag": False, "admin_confirmed": True},
        {"signal": "physical_office", "status": "ok", "evidence_url": None, "ai_flag": False, "admin_confirmed": True},
        {"signal": "written_contract", "status": "ok", "evidence_url": None, "ai_flag": False, "admin_confirmed": True},
        {"signal": "refund_policy", "status": "ok", "evidence_url": None, "ai_flag": False, "admin_confirmed": True},
        {"signal": "published_prices", "status": "ok", "evidence_url": None, "ai_flag": False, "admin_confirmed": True},
        {"signal": "no_misleading_ads", "status": "warning", "evidence_url": "https://example.test/ad", "ai_flag": True, "admin_confirmed": True},
    ]
    score, breakdown, warnings = trust_breakdown(signals, verified_outcome_count=4)
    assert score == 75
    assert next(item for item in breakdown if item["signal"] == "verified_outcomes")["points"] == 0
    assert warnings[0]["evidence_url"] == "https://example.test/ad"


def test_unconfirmed_ai_warning_does_not_affect_public_trust_score():
    score, _, warnings = trust_breakdown(
        [{"signal": "no_misleading_ads", "status": "warning", "evidence_url": "https://example.test/ad", "ai_flag": True, "admin_confirmed": False}],
        verified_outcome_count=0,
    )
    assert score == 0
    assert warnings == []


def test_wilaya_distance_bands_do_not_invent_precision_within_same_wilaya():
    wilayas = {
        "16": {"code": 16, "name": "Alger", "lat": 36.75, "lng": 3.05},
        "alger": {"code": 16, "name": "Alger", "lat": 36.75, "lng": 3.05},
    }
    distance = _distance(
        {"wilaya": "16", "commune": "Bab El Oued"},
        {"wilaya_code": 16, "commune": "Hydra"},
        wilayas,
    )
    assert distance == {"label": "same_wilaya", "km": None, "score": 0.7}
