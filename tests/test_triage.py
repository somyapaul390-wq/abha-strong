from app import calculate_triage_score


def test_routine_adult():
    assert calculate_triage_score(1, 34) == 100


def test_critical_child():
    assert calculate_triage_score(3, 6) == 400


def test_severe_elder():
    assert calculate_triage_score(2, 71) == 300


def test_age_boundaries():
    assert calculate_triage_score(1, 12) == 100
    assert calculate_triage_score(1, 11) == 200
    assert calculate_triage_score(1, 65) == 100
    assert calculate_triage_score(1, 66) == 200
