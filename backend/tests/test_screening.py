"""Role and follow-up rules that can also run without a database."""

from support.screening import after_follow_up, after_screening, can_progress


def test_a_check_is_needed_to_progress() -> None:
    for lead in (False, True):
        for state in ("pending", "referred", "unrecognized"):
            assert not can_progress(state, supervisor=lead)
        assert can_progress("checked", supervisor=lead)
        assert can_progress("supervised", supervisor=lead) is lead


def test_referral_persists_until_a_supervisor_checks() -> None:
    for state in ("pending", "checked", "referred", "supervised"):
        for lead in (False, True):
            assert after_screening(state, "refer", supervisor=lead) == "referred"
    assert after_screening("referred", "checked", supervisor=False) == "referred"
    assert after_screening("referred", "checked", supervisor=True) == "supervised"
    assert after_screening("supervised", "checked", supervisor=False) == "supervised"


def test_another_customer_message_renews_the_check() -> None:
    for state in ("checked", "pending"):
        assert after_follow_up(state) == "pending"
    for state in ("referred", "supervised"):
        assert after_follow_up(state) == "referred"
