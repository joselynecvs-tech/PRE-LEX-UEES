from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from backend.config import Config
from backend.database import init_db
from backend.routes.admin_routes import admin_bp
from backend.routes.public_routes import public_bp


def create_app(test_config: dict | None = None) -> Flask:
    """Fábrica de aplicación Flask para PRE-LEX UEES."""
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["DATABASE_PATH"]).parent.mkdir(parents=True, exist_ok=True)

    CORS(app, supports_credentials=True)

    init_db(app.config["DATABASE_PATH"], app.config["UPLOAD_FOLDER"])

    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)

    @app.errorhandler(413)
    def file_too_large(_err):
        return (
            jsonify(
                {
                    "error": f"El archivo supera el tamaño máximo permitido ({app.config['MAX_UPLOAD_MB']} MB)."
                }
            ),
            413,
        )

    dist_dir = Path(app.config["FRONTEND_DIST_FOLDER"])

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_react_spa(path: str):
        if path.startswith("api/"):
            return jsonify({"error": "Endpoint no encontrado."}), 404
        if dist_dir.exists():
            candidate = dist_dir / path
            if path and candidate.is_file():
                return send_from_directory(dist_dir, path)
            index_file = dist_dir / "index.html"
            if index_file.exists():
                return send_from_directory(dist_dir, "index.html")
        return jsonify(
            {
                "app": "PRE-LEX UEES API",
                "estado": "Backend activo. Compile el frontend React con 'npm run build' en frontend/ o ejecute Vite dev server.",
            }
        )

    return app
