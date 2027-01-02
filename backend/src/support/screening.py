"""Human triage policy. A referral restricts the whole thread, including later turns."""

from typing import Literal

Screening = Literal["checked", "refer"]
restricted = frozenset({"referred", "supervised"})


def after_screening(state: str, decision: Screening, *, supervisor: bool) -> str:
    if decision == "refer":
        return "referred"
    if state in restricted:
        return "supervised" if supervisor else state
    return "checked"


def after_follow_up(state: str) -> str:
    return "referred" if state in restricted else "pending"


def can_progress(state: str, *, supervisor: bool) -> bool:
    return state == "checked" or (state == "supervised" and supervisor)
