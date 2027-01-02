"""Boundary checks that do not need a database or any message fixtures."""

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from support.knowledge import Article, chunks


def test_paragraph_boundary() -> None:
    assert chunks("a" * 1200) == ["a" * 1200]
    assert chunks("z\n" + "x" * 1198) == ["z " + "x" * 1198]
    with pytest.raises(HTTPException) as exc:
        chunks("z\n" + "x" * 1199)
    assert exc.value.status_code == 422
    with pytest.raises(HTTPException):
        chunks("x" * 1201)


@pytest.mark.parametrize("bad", ["a\x00b", "a\ud800b"])
def test_invalid_unicode(bad: str) -> None:
    values = {"title": "Test", "category": "shipping", "language": "en", "body": "Example"}
    Article.model_validate(values)
    with pytest.raises(ValidationError):
        Article.model_validate({**values, "body": bad})
