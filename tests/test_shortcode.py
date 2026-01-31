import pytest

from app.core.shortcode import generate_short_code, validate_short_code


def test_validate_short_code_accepts_alphanumeric():
    assert validate_short_code("abcd") is True
    assert validate_short_code("Ab12") is True
    assert validate_short_code("a" * 32) is True


def test_validate_short_code_rejects_invalid():
    assert validate_short_code("ab") is False
    assert validate_short_code("a" * 33) is False
    assert validate_short_code("ab-cd") is False
    assert validate_short_code("") is False


def test_generate_short_code_length():
    code = generate_short_code(8)
    assert len(code) == 8
    assert code.isalnum()
