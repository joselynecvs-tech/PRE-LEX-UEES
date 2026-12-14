from functools import wraps
from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash
from backend.database import get_db_connection


def _get_serializer(salt: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=salt)


def emitir_token_admin(admin_row: dict) -> str:
    s = _get_serializer("prelex-admin-auth")
    return s.dumps(
        {
            "admin_id": admin_row["id"],
            "username": admin_row["username"],
            "rol": admin_row["rol"],
        }
    )


def verificar_token_admin(token: str) -> dict | None:
    if not token:
        return None
    s = _get_serializer("prelex-admin-auth")
    try:
        return s.loads(token, max_age=current_app.config["SESSION_TTL_SECONDS"])
    except (BadSignature, SignatureExpired):
        return None


def emitir_token_solicitante(solicitud_id: int, numero_solicitud: str) -> str:
    s = _get_serializer("prelex-applicant-access")
    return s.dumps(
        {"solicitud_id": solicitud_id, "numero_solicitud": numero_solicitud}
    )


def verificar_token_solicitante(token: str) -> dict | None:
    if not token:
        return None
    s = _get_serializer("prelex-applicant-access")
    try:
        return s.loads(token, max_age=current_app.config["APPLICANT_TOKEN_TTL_SECONDS"])
    except (BadSignature, SignatureExpired):
        return None


def extraer_token_admin_request() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    cookie_name = current_app.config.get("SESSION_COOKIE_NAME", "prelex_admin_session")
    return request.cookies.get(cookie_name)


def autenticar_admin(username: str, password: str) -> dict | None:
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        row = conn.execute(
            """
            SELECT id, username, password_hash, nombre_completo, rol, activo
            FROM administradores
            WHERE username = ? AND activo = 1
            """,
            (username.strip(),),
        ).fetchone()
        if not row:
            return None
        if not check_password_hash(row["password_hash"], password):
            return None
        return {
            "id": row["id"],
            "username": row["username"],
            "nombre_completo": row["nombre_completo"],
            "rol": row["rol"],
        }
    finally:
        conn.close()


def admin_required(fn):
    """Decorador que protege rutas administrativas mediante token firmado y verificación en BD."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = extraer_token_admin_request()
        payload = verificar_token_admin(token)
        if not payload:
            return jsonify({"error": "Sesión administrativa no autorizada o expirada."}), 401

        conn = get_db_connection(current_app.config["DATABASE_PATH"])
        try:
            admin = conn.execute(
                "SELECT id, username, nombre_completo, rol, activo FROM administradores WHERE id = ? AND activo = 1",
                (payload.get("admin_id"),),
            ).fetchone()
            if not admin:
                return jsonify({"error": "Administrador inactivo o no encontrado."}), 403
            g.admin = dict(admin)
        finally:
            conn.close()
        return fn(*args, **kwargs)

    return wrapper
