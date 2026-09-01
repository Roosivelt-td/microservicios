import re
import unicodedata

from .database import get_connection


# Permitimos letras Unicode, espacios, guiones y apóstrofes.
VALID_NAME_PATTERN = re.compile(
    r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$",
    re.UNICODE,
)


def normalize_text(text: str) -> str:
    """
    Normaliza el texto para realizar comparaciones.

    Ejemplo:
        "  JOSÉ   Pérez " -> "jose perez"
    """

    text = text.strip().lower()

    # Quitar tildes únicamente para la comparación.
    text = unicodedata.normalize("NFD", text)
    text = "".join(
        char
        for char in text
        if unicodedata.category(char) != "Mn"
    )

    # Convertir múltiples espacios en uno.
    text = re.sub(r"\s+", " ", text)

    return text


def validate_format(text: str) -> bool:
    """
    Comprueba que el nombre solamente contenga:
    - letras
    - espacios
    - guiones
    - apóstrofes
    """

    if not text:
        return False

    if len(text) > 100:
        return False

    return bool(VALID_NAME_PATTERN.fullmatch(text.strip()))


def split_words(text: str) -> list[str]:
    """
    Divide el nombre en palabras.
    """

    normalized = normalize_text(text)

    return [
        word
        for word in re.split(r"[ '\-]+", normalized)
        if word
    ]


async def find_blocked_words(text: str) -> list[str]:
    """
    Busca las palabras recibidas en PostgreSQL.
    """

    words = split_words(text)

    if not words:
        return []

    connection = await get_connection()

    try:
        rows = await connection.fetch(
            """
            SELECT word
            FROM blocked_words
            WHERE word = ANY($1::text[])
            """,
            words,
        )

        return [row["word"] for row in rows]

    finally:
        await connection.close()


async def validate_name(
    first_name: str,
    last_name: str,
) -> dict:

    flags = []
    blocked_words = []

    # -------------------------
    # Validación de nombre
    # -------------------------

    first_name = first_name.strip()
    last_name = last_name.strip()

    if not validate_format(first_name):
        flags.append("INVALID_FIRST_NAME_FORMAT")

    if not validate_format(last_name):
        flags.append("INVALID_LAST_NAME_FORMAT")

    # Si el formato ya es inválido, no seguimos consultando.
    if flags:
        return {
            "valid": False,
            "decision": "invalid",
            "score": 0,
            "blocked_words": [],
            "flags": flags,
        }

    # -------------------------
    # Buscar palabras bloqueadas
    # -------------------------

    first_blocked = await find_blocked_words(first_name)
    last_blocked = await find_blocked_words(last_name)

    blocked_words = list(
        dict.fromkeys(first_blocked + last_blocked)
    )

    if blocked_words:
        flags.append("BLOCKED_WORD")

    # -------------------------
    # Score
    # -------------------------

    score = 100

    if blocked_words:
        score -= 90

    if len(first_name) < 2:
        score -= 20

    if len(last_name) < 2:
        score -= 20

    score = max(0, min(100, score))

    valid = len(blocked_words) == 0 and score >= 50

    decision = "valid" if valid else "invalid"

    return {
        "valid": valid,
        "decision": decision,
        "score": score,
        "blocked_words": blocked_words,
        "flags": flags,
    }