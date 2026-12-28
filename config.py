"""Configuración de la aplicación.

Todas las claves y datos sensibles se leen del archivo `.env`
(que nunca se sube a internet). Los valores de ejemplo están en `.env.example`.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _bool(nombre, por_defecto="0"):
    return os.getenv(nombre, por_defecto) == "1"


class Config:
    # --- Aplicación ---
    SECRET_KEY = os.getenv("SECRET_KEY", "cambia-esta-clave-en-produccion")
    PUERTO = int(os.getenv("PUERTO", "5000"))
    FLASK_DEBUG = _bool("FLASK_DEBUG")
    WEB_URL = os.getenv("WEB_URL", "http://127.0.0.1:5000").rstrip("/")

    # --- Carpetas de datos ---
    INSTANCE_DIR = BASE_DIR / "instance"
    DB_PATH = INSTANCE_DIR / "rebellos.db"
    UPLOADS_DIR = INSTANCE_DIR / "uploads"

    # --- Panel del estudio (/admin) ---
    ADMIN_USUARIO = os.getenv("ADMIN_USUARIO", "rebellos")
    ADMIN_CLAVE = os.getenv("ADMIN_CLAVE", "")

    # --- Asistente con IA (Free Claude Code / API compatible con OpenAI) ---
    IA_ACTIVA = _bool("IA_ACTIVA", "1")
    FCC_BASE_URL = os.getenv("FCC_BASE_URL", "http://127.0.0.1:8082/v1").rstrip("/")
    FCC_MODEL = os.getenv(
        "FCC_MODEL", "nvidia_nim/nvidia/nemotron-3.5-super-vl-120b-a12b"
    )
    FCC_API_KEY = os.getenv("FCC_API_KEY", "")

    # --- WhatsApp Business Platform (Meta Cloud API) ---
    WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
    WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "rebellos-verificacion")
    WHATSAPP_API_VERSION = os.getenv("WHATSAPP_API_VERSION", "v21.0")
    # Número público (solo dígitos, con lote de país) para links wa.me.
    # Si se deja vacío se usa el campo "whatsapp" de data/estudio.json.
    WHATSAPP_NUMERO_PUBLICO = os.getenv("WHATSAPP_NUMERO_PUBLICO", "")


config = Config()
