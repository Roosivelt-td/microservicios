from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.database import get_connection


app = FastAPI(
    title="Name Validator",
    version="1.0.0"
)


# ============================================================
# MODELOS
# ============================================================

class NameValidationRequest(BaseModel):
    first_name: str
    last_name: str


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/v1/health")
async def health():
    return {
        "status": "ok",
        "service": "name-validator"
    }


# ============================================================
# CONSULTAR TODAS LAS PALABRAS BLOQUEADAS
# ============================================================

@app.get("/v1/names/blocked")
async def get_blocked_words():

    connection = await get_connection()

    try:

        rows = await connection.fetch(
            """
            SELECT id, word
            FROM blocked_words
            ORDER BY word
            """
        )

        return {
            "total": len(rows),
            "words": [
                {
                    "id": row["id"],
                    "word": row["word"]
                }
                for row in rows
            ]
        }

    finally:
        await connection.close()


# ============================================================
# VALIDAR NOMBRE Y APELLIDO
# ============================================================

@app.post("/v1/names/validate")
async def validate_name(
    data: NameValidationRequest
):

    first_name = data.first_name.strip().lower()
    last_name = data.last_name.strip().lower()

    # Separar nombres y apellidos en palabras
    words = (
        first_name.split()
        + last_name.split()
    )

    connection = await get_connection()

    try:

        rows = await connection.fetch(
            """
            SELECT word
            FROM blocked_words
            WHERE LOWER(word) = ANY($1::text[])
            """,
            words
        )

    finally:
        await connection.close()

    blocked_words = [
        row["word"]
        for row in rows
    ]

    # ========================================================
    # RECHAZADO
    # ========================================================

    if blocked_words:

        return {
            "valid": False,
            "blocked_words": blocked_words
        }

    # ========================================================
    # ACEPTADO
    # ========================================================

    return {
        "valid": True,
        "blocked_words": []
    }