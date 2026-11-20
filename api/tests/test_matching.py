from datetime import date

from app.services.matching import calculate_components, is_program_eligible, score_program


def test_program_eligibility_rejects_level_stream_and_expired_deadline():
    profile = {"target_level": "M1", "bac_stream": "Science"}
    program = {"level": "M1", "eligible_streams": ["Science"], "deadline": date(2030, 1, 1)}
    assert is_program_eligible(profile, program, today=date(2029, 1, 1))
    assert not is_program_eligible({**profile, "target_level": "L3"}, program, today=date(2029, 1, 1))
    assert not is_program_eligible({**profile, "bac_stream": "Literature"}, program, today=date(2029, 1, 1))
    assert not is_program_eligible(profile, {**program, "deadline": date(2028, 1, 1)}, today=date(2029, 1, 1))


def test_component_formula_and_cefr_one_level_below():
    profile = {
        "bac_avg": 14,
        "lang_fr": "B1",
        "budget_dzd": 1_000_000,
        "target_fields": ["computer_science"],
        "target_countries": ["FR"],
        "study_languages": ["fr"],
    }
    program = {
        "min_avg": 12,
        "required_lang_level": "B2",
        "language": "fr",
        "field_family": "computer_science",
        "country_code": "FR",
    }
    components, _ = calculate_components(profile, program, 1_250_000, {})
    assert components == {"avg": 1.0, "lang": 0.5, "budget": 0.75, "field": 1.0, "prefs": 1.0}


def test_scoring_uses_configured_weights_and_french_arabic_templates():
    profile = {"bac_avg": 14, "lang_fr": "B2", "budget_dzd": 1_000_000, "target_fields": ["cs"], "target_countries": ["FR"], "study_languages": ["fr"]}
    program = {"min_avg": 12, "required_lang_level": "B2", "language": "fr", "field_family": "cs", "country_code": "FR"}
    config = {"weights": {"avg": 35, "lang": 25, "budget": 20, "field": 10, "prefs": 10}, "bands": {"high": 75, "medium": 50}, "field_families": {}}
    fr = score_program(profile, program, 500_000, config, "fr")
    ar = score_program(profile, program, 500_000, config, "ar")
    assert fr["score"] == 100 and fr["chance"] == "high"
    assert "moyenne" in fr["reasons"]["plus"][0].lower()
    assert "معدلك" in ar["reasons"]["plus"][0]
