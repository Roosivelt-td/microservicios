import os

import asyncpg


DATABASE_URL = os.getenv("DATABASE_URL")


async def get_connection():
    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL no está configurada"
        )

    return await asyncpg.connect(DATABASE_URL)