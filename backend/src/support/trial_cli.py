"""Operator-only integration console. No environment-driven polling or replay."""

import argparse
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from typing import Literal

from support.db import engine
from support.gmail import Gmail, Unavailable
from support.gmail_transport import dedicated_test_client
from support.mail_auth import DesktopClient, authorize
from support.mail_trial import TrialMailbox, bind, dispatch, intake, supervisor


def run(
    settings: TrialMailbox,
    gateway: Gmail,
    operation: str,
    key: str,
    language: Literal["it", "en"],
    *,
    reload_settings: Callable[[], TrialMailbox] | None = None,
) -> None:
    if gateway.config != settings.binding():
        raise Unavailable("account_changed")
    if operation == "import":
        expected = settings.messages.get(key)
        if not expected:
            raise Unavailable("message_not_authorized")
        mail = gateway.get_selected(key)
        if sha256(mail.raw).hexdigest() != expected:
            raise Unavailable("synthetic_fixture_mismatch")
        current = reload_settings() if reload_settings is not None else settings
        if (
            current.binding() != settings.binding()
            or current.operator_id != settings.operator_id
            or current.messages.get(key) != expected
        ):
            raise Unavailable("authorization_changed")
        with engine.begin() as db:
            actor = supervisor(db, settings.operator_id)
            tid = intake(db, actor, gateway.config, mail, language)
        print("Ticket", tid)
        return
    if operation not in {"send", "reconcile"} or not key.isdecimal():
        raise Unavailable("invalid_operation")
    recovery = operation == "reconcile"
    if not recovery and not settings.allow_send:
        raise Unavailable("sending_disabled")
    with engine.begin() as db:
        reply = bind(db, settings, int(key), recovery=recovery)
    confirmation = ""
    if not recovery:
        reference = reply.reference_id(gateway.config.account)
        print("Dedicated test only. Review exact recipient, thread, subject and content.")
        print(
            ascii(reply.to),
            ascii(reply.thread),
            ascii(reply.subject),
            ascii(reply.content),
            reference,
            sep="\n",
        )
        confirmation = input("To send once, type the full reference above: ")
    current = reload_settings() if reload_settings is not None else settings
    if current.binding() != settings.binding() or current.operator_id != settings.operator_id:
        raise Unavailable("authorization_changed")
    result = dispatch(gateway, current, int(key), confirmation, recovery=recovery)
    print(result.state, result.provider_id or "")
    if result.state != "SENT":
        raise Unavailable("delivery_not_confirmed")


def load_settings() -> TrialMailbox:
    return TrialMailbox.model_validate_json(Path("/run/secrets/mail_trial").read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["import", "send", "reconcile"])
    parser.add_argument("key")
    parser.add_argument("--language", choices=["it", "en"], default="it")
    args = parser.parse_args()
    try:
        if (
            not Path("/run/secrets/mail_trial").is_file()
            or not Path("/run/secrets/desktop_client").is_file()
        ):
            raise Unavailable("disabled")
        settings = load_settings()
        if args.operation == "send" and not settings.allow_send:
            raise Unavailable("sending_disabled")
        if args.operation == "import" and args.key not in settings.messages:
            raise Unavailable("message_not_authorized")
        binding = settings.binding()
        if any(value.endswith(".invalid") for value in (binding.account, binding.correspondent)):
            raise Unavailable("offline_only")
        with engine.begin() as db:
            supervisor(db, settings.operator_id)
        client = DesktopClient.model_validate_json(Path("/run/secrets/desktop_client").read_bytes())
        gateway = dedicated_test_client(
            settings.binding(), authorize(client, sending=args.operation == "send")
        )
        run(
            settings,
            gateway,
            args.operation,
            args.key,
            args.language,
            reload_settings=load_settings,
        )
    except Exception:
        raise SystemExit(
            "Trial stopped. Check authorization, source and delivery state before continuing."
        ) from None


if __name__ == "__main__":
    main()
