import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent


class Config:
    """Configuración central de la aplicación PRE-LEX UEES."""

    SECRET_KEY = os.environ.get(
        "SECRET_KEY", "prelex-uees-simulador-academico-clave-secreta-2026"
    )
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", str(BACKEND_DIR / "data" / "prelex_uees.db")
    )
    UPLOAD_FOLDER = os.environ.get(
        "UPLOAD_FOLDER", str(BACKEND_DIR / "private_uploads")
    )
    STATIC_FOLDER = str(BACKEND_DIR / "static")
    FRONTEND_DIST_FOLDER = str(BASE_DIR / "frontend" / "dist")

    MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "5"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024
    ALLOWED_EXTENSIONS = {"pdf"}

    SESSION_COOKIE_NAME = "prelex_admin_session"
    SESSION_TTL_SECONDS = 60 * 60 * 8  # 8 horas
    APPLICANT_TOKEN_TTL_SECONDS = 60 * 60 * 2  # 2 horas

    # Parámetros de demostración por defecto (ficticios y modificables desde el Panel Admin)
    DEFAULT_PREEVALUATION_RULES = {
        "canton_requerido": "Guayaquil",
        "parroquias_priorizadas": ["Tarqui", "Ximena"],
        "salario_basico_unificado": 970.0,
        "margen_revision_adicional": 80.0,
        "evaluar_otras_fuentes_revision": True,
        "nota_simulacion": (
            "Parámetros de demostración configurados con fines académicos y modificables "
            "desde el panel administrativo. Límite monetario de referencia: 2 Salarios Básicos Unificados ($970.00)."
        ),
    }

    DEFAULT_DERIVACION_INFO = {
        "consultorio_deriva": (
            "CONSULTORIO JURÍDICO GRATUITO DE LA UNIVERSIDAD DE ESPECIALIDADES ESPÍRITU SANTO"
        ),
        "coordinador_deriva": "AB. GISSELA MACÍAS ZAMBRANO",
        "institucion_receptora": (
            'CONSULTORIO JURÍDICO GRATUITO DE LA UNIVERSIDAD TECNOLÓGICA EMPRESARIAL "UTEG"'
        ),
        "ciudad": "GUAYAQUIL",
    }
