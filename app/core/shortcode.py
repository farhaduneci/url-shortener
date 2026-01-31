import re
import secrets
import string

SHORT_CODE_ALPHABET = string.ascii_letters + string.digits
SHORT_CODE_MIN_LEN = 4
SHORT_CODE_MAX_LEN = 32
SHORT_CODE_PATTERN = re.compile(rf"^[{re.escape(SHORT_CODE_ALPHABET)}]{{{SHORT_CODE_MIN_LEN},{SHORT_CODE_MAX_LEN}}}$")


def validate_short_code(code: str) -> bool:
    return bool(SHORT_CODE_PATTERN.match(code)) if code else False


def generate_short_code(length: int = 8) -> str:
    if length < SHORT_CODE_MIN_LEN or length > SHORT_CODE_MAX_LEN:
        length = 8
    return "".join(secrets.choice(SHORT_CODE_ALPHABET) for _ in range(length))
