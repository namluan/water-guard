"""Connexion à PostgreSQL, lue dans les variables d'environnement ou le .env à la racine du dépôt."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def database_url() -> str:
    """Adresse de connexion à PostgreSQL.

    Prend DATABASE_URL si elle existe, sinon la construit avec les variables POSTGRES_*
    du .env (utilisateur, mot de passe, hôte, port, base).
    """
    if url := os.getenv("DATABASE_URL"):
        return url
    user = os.getenv("POSTGRES_USER", "waterguard")
    password = os.getenv("POSTGRES_PASSWORD", "")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "waterguard")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"
