import json
import os
from pathlib import Path
from flask import Blueprint, Response, current_app, g, jsonify, request, send_file

from backend.config import Config
from backend.database import get_db_connection, init_db
from backend.routes.public_routes import _cargar_detalle_publico
from backend.services.auth_service import (
    admin_required,
    autenticar_admin,
    emitir_token_admin,
)
from backend.services.pdf_service import generar_ficha_admision_pdf

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")

ESTADOS_DOCUMENTO_VALIDOS = {
    "Recibido",
    "En revisión",
    "Aprobado",
    "Ilegible",
    "Incorrecto",
}


def _registrar_historial(
    conn, solicitud_id: int, accion: str, estado_ant: str, estado_nvo: str, detalle: str
) -> None:
    admin = getattr(g, "admin", None) or {}
    conn.execute(
        """
        INSERT INTO historial_cambios
        (solicitud_id, admin_id, actor, accion, estado_anterior, estado_nuevo, detalle)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            solicitud_id,
            admin.get("id"),
            admin.get("nombre_completo") or admin.get("username") or "Administrador",
            accion,
            estado_ant,
            estado_nvo,
            detalle,
        ),
    )


@admin_bp.post("/login")
def admin_login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    if not username or not password:
        return jsonify({"error": "Ingrese usuario y contraseña."}), 400

    admin = autenticar_admin(username, password)
    if not admin:
        return jsonify({"error": "Credenciales administrativas incorrectas."}), 401

    token = emitir_token_admin(admin)
    resp = jsonify({"mensaje": "Inicio de sesión exitoso.", "token": token, "admin": admin})
    resp.set_cookie(
        current_app.config["SESSION_COOKIE_NAME"],
        token,
        httponly=True,
        samesite="Lax",
        max_age=current_app.config["SESSION_TTL_SECONDS"],
    )
    return resp


@admin_bp.post("/logout")
def admin_logout():
    resp = jsonify({"mensaje": "Sesión cerrada correctamente."})
    resp.delete_cookie(current_app.config["SESSION_COOKIE_NAME"])
    return resp


@admin_bp.get("/me")
@admin_required
def admin_me():
    return jsonify({"admin": g.admin})


@admin_bp.get("/dashboard")
@admin_required
def admin_dashboard():
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        total = conn.execute("SELECT COUNT(*) AS c FROM solicitudes").fetchone()["c"]
        por_estado_rows = conn.execute(
            "SELECT estado, COUNT(*) AS cantidad FROM solicitudes GROUP BY estado"
        ).fetchall()
        por_estado = {r["estado"]: r["cantidad"] for r in por_estado_rows}

        por_materia_rows = conn.execute(
            """
            SELECT m.nombre AS materia, COUNT(s.id) AS cantidad
            FROM solicitudes s
            JOIN materias_juridicas m ON m.id = s.materia_id
            GROUP BY m.id
            ORDER BY cantidad DESC
            """
        ).fetchall()

        por_eval_rows = conn.execute(
            "SELECT resultado, COUNT(*) AS cantidad FROM evaluaciones GROUP BY resultado"
        ).fetchall()

        recientes = conn.execute(
            """
            SELECT s.id, s.numero_solicitud, s.estado, s.created_at,
                   u.nombres_apellidos, m.nombre AS materia, e.resultado AS preevaluacion
            FROM solicitudes s
            JOIN usuarios u ON u.id = s.usuario_id
            JOIN materias_juridicas m ON m.id = s.materia_id
            LEFT JOIN evaluaciones e ON e.solicitud_id = s.id
            ORDER BY s.id DESC LIMIT 6
            """
        ).fetchall()

        return jsonify(
            {
                "metricas": {
                    "total": total,
                    "pendientes": por_estado.get("Pendiente", 0),
                    "en_revision": por_estado.get("En revisión", 0),
                    "aprobadas": por_estado.get("Aprobada", 0) + por_estado.get("Cita programada", 0),
                    "documentacion_incompleta": por_estado.get("Documentación incompleta", 0),
                    "rechazadas": por_estado.get("Rechazada", 0),
                    "citas_programadas": por_estado.get("Cita programada", 0),
                },
                "por_estado": por_estado,
                "por_materia": [dict(r) for r in por_materia_rows],
                "por_preevaluacion": [dict(r) for r in por_eval_rows],
                "recientes": [dict(r) for r in recientes],
            }
        )
    finally:
        conn.close()


@admin_bp.get("/solicitudes")
@admin_required
def listar_solicitudes():
    q = (request.args.get("q") or "").strip()
    estado = (request.args.get("estado") or "").strip()

    sql = """
        SELECT s.id, s.numero_solicitud, s.codigo_verificacion, s.estado,
               s.procedimiento_seleccionado, s.es_demo, s.created_at, s.updated_at,
               u.nombres_apellidos, u.cedula, u.canton, u.parroquia, u.telefono,
               m.nombre AS materia_nombre,
               e.ingresos_mensuales, e.resultado AS resultado_preevaluacion, e.codigo_resultado,
               (SELECT COUNT(*) FROM documentos d WHERE d.solicitud_id = s.id) AS total_documentos,
               (SELECT COUNT(*) FROM documentos d WHERE d.solicitud_id = s.id AND d.estado_revision IN ('Ilegible','Incorrecto')) AS documentos_observados,
               (SELECT c.fecha || ' ' || c.hora FROM citas c WHERE c.solicitud_id = s.id ORDER BY c.id DESC LIMIT 1) AS proxima_cita
        FROM solicitudes s
        JOIN usuarios u ON u.id = s.usuario_id
        JOIN materias_juridicas m ON m.id = s.materia_id
        LEFT JOIN evaluaciones e ON e.solicitud_id = s.id
        WHERE 1=1
    """
    params = []
    if q:
        sql += " AND (LOWER(u.nombres_apellidos) LIKE ? OR UPPER(s.numero_solicitud) LIKE ? OR u.cedula LIKE ?)"
        like_q = f"%{q.lower()}%"
        params.extend([like_q, f"%{q.upper()}%", f"%{q}%"])
    if estado and estado != "Todos":
        sql += " AND s.estado = ?"
        params.append(estado)

    sql += " ORDER BY s.id DESC"

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        rows = conn.execute(sql, params).fetchall()
        return jsonify({"solicitudes": [dict(r) for r in rows]})
    finally:
        conn.close()


@admin_bp.get("/solicitudes/<int:solicitud_id>")
@admin_required
def detalle_solicitud_admin(solicitud_id: int):
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        detalle = _cargar_detalle_publico(conn, solicitud_id)
        if not detalle:
            return jsonify({"error": "Solicitud no encontrada."}), 404
        extra = conn.execute(
            "SELECT observaciones_internas, es_demo FROM solicitudes WHERE id = ?",
            (solicitud_id,),
        ).fetchone()
        detalle["solicitud"]["observaciones_internas"] = extra["observaciones_internas"]
        detalle["solicitud"]["es_demo"] = extra["es_demo"]
        return jsonify({"detalle": detalle})
    finally:
        conn.close()


@admin_bp.get("/documentos/<int:doc_id>/descargar")
@admin_required
def descargar_documento_admin(doc_id: int):
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        doc = conn.execute("SELECT * FROM documentos WHERE id = ?", (doc_id,)).fetchone()
        if not doc:
            return jsonify({"error": "Documento no encontrado."}), 404
        ruta = Path(current_app.config["UPLOAD_FOLDER"]) / doc["nombre_archivo_seguro"]
        if not ruta.exists():
            return jsonify({"error": "Archivo PDF no encontrado en disco."}), 404

        inline = request.args.get("inline") == "1"
        return send_file(
            ruta,
            mimetype="application/pdf",
            as_attachment=not inline,
            download_name=doc["nombre_original"],
        )
    finally:
        conn.close()


@admin_bp.get("/solicitudes/<int:solicitud_id>/ficha-pdf")
@admin_required
def descargar_ficha_admin(solicitud_id: int):
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        detalle = _cargar_detalle_publico(conn, solicitud_id)
        if not detalle:
            return jsonify({"error": "Solicitud no encontrada."}), 404
        logo_path = os.path.join(current_app.config["STATIC_FOLDER"], "uees-logo.png")
        pdf_bytes = generar_ficha_admision_pdf(detalle, logo_path=logo_path)
        num = detalle["solicitud"]["numero_solicitud"]
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="Ficha_Admision_{num}.pdf"'},
        )
    finally:
        conn.close()


@admin_bp.patch("/documentos/<int:doc_id>")
@admin_required
def revisar_documento(doc_id: int):
    data = request.get_json(silent=True) or {}
    nuevo_estado = str(data.get("estado_revision", "")).strip()
    observacion = str(data.get("observacion", "")).strip()

    if nuevo_estado not in ESTADOS_DOCUMENTO_VALIDOS:
        return jsonify({"error": "Estado documental inválido."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        doc = conn.execute("SELECT * FROM documentos WHERE id = ?", (doc_id,)).fetchone()
        if not doc:
            return jsonify({"error": "Documento no encontrado."}), 404

        sol = conn.execute(
            "SELECT id, estado FROM solicitudes WHERE id = ?", (doc["solicitud_id"],)
        ).fetchone()

        conn.execute(
            """
            UPDATE documentos
            SET estado_revision = ?, observacion = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (nuevo_estado, observacion, doc_id),
        )

        estado_ant = sol["estado"]
        estado_nvo = estado_ant
        if nuevo_estado in ("Ilegible", "Incorrecto") and estado_ant not in ("Rechazada",):
            estado_nvo = "Documentación incompleta"
            conn.execute(
                "UPDATE solicitudes SET estado = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (estado_nvo, sol["id"]),
            )
        elif nuevo_estado == "En revisión" and estado_ant == "Pendiente":
            estado_nvo = "En revisión"
            conn.execute(
                "UPDATE solicitudes SET estado = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (estado_nvo, sol["id"]),
            )

        _registrar_historial(
            conn,
            sol["id"],
            "Revisión documental",
            estado_ant,
            estado_nvo,
            f"Documento '{doc['etiqueta_documento']}' marcado como '{nuevo_estado}'. {observacion}".strip(),
        )
        conn.commit()
        return jsonify({"mensaje": "Revisión documental actualizada.", "estado_solicitud": estado_nvo})
    finally:
        conn.close()


@admin_bp.patch("/solicitudes/<int:solicitud_id>/admision")
@admin_required
def actualizar_admision(solicitud_id: int):
    data = request.get_json(silent=True) or {}
    estado_nuevo = str(data.get("estado", "")).strip()
    motivo_rechazo = str(data.get("motivo_rechazo", "")).strip()
    obs_solicitante = str(data.get("observaciones_solicitante", "")).strip()
    obs_internas = str(data.get("observaciones_internas", "")).strip()

    if not estado_nuevo:
        return jsonify({"error": "Debe indicar un estado válido."}), 400
    if estado_nuevo == "Rechazada" and not motivo_rechazo:
        return jsonify({"error": "Para rechazar la solicitud debe documentar el motivo."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        sol = conn.execute("SELECT * FROM solicitudes WHERE id = ?", (solicitud_id,)).fetchone()
        if not sol:
            return jsonify({"error": "Solicitud no encontrada."}), 404

        conn.execute(
            """
            UPDATE solicitudes
            SET estado = ?, motivo_rechazo = ?, observaciones_solicitante = ?,
                observaciones_internas = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (estado_nuevo, motivo_rechazo, obs_solicitante, obs_internas, solicitud_id),
        )

        detalle_hist = f"Estado cambiado a '{estado_nuevo}'."
        if motivo_rechazo:
            detalle_hist += f" Motivo: {motivo_rechazo}."
        if obs_solicitante:
            detalle_hist += f" Nota al solicitante: {obs_solicitante}."

        _registrar_historial(
            conn, solicitud_id, "Decisión de admisión", sol["estado"], estado_nuevo, detalle_hist
        )
        conn.commit()
        return jsonify({"mensaje": "Resolución administrativa guardada correctamente."})
    finally:
        conn.close()


@admin_bp.post("/solicitudes/<int:solicitud_id>/cita")
@admin_required
def registrar_cita(solicitud_id: int):
    data = request.get_json(silent=True) or {}
    fecha = str(data.get("fecha", "")).strip()
    hora = str(data.get("hora", "")).strip()
    lugar = str(
        data.get(
            "lugar",
            "Consultorio Jurídico Gratuito UEES - Campus Samborondón / Punto Guayaquil",
        )
    ).strip()
    observaciones = str(data.get("observaciones", "")).strip()
    instrucciones = str(data.get("instrucciones", "")).strip()

    if not fecha or not hora:
        return jsonify({"error": "La fecha y hora de la cita presencial son obligatorias."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        sol = conn.execute("SELECT * FROM solicitudes WHERE id = ?", (solicitud_id,)).fetchone()
        if not sol:
            return jsonify({"error": "Solicitud no encontrada."}), 404

        conn.execute(
            """
            INSERT INTO citas (solicitud_id, fecha, hora, lugar, observaciones, instrucciones, estado, created_by)
            VALUES (?, ?, ?, ?, ?, ?, 'Programada', ?)
            """,
            (solicitud_id, fecha, hora, lugar, observaciones, instrucciones, g.admin["id"]),
        )
        nuevo_estado = "Cita programada" if sol["estado"] != "Rechazada" else sol["estado"]
        conn.execute(
            "UPDATE solicitudes SET estado = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (nuevo_estado, solicitud_id),
        )
        _registrar_historial(
            conn,
            solicitud_id,
            "Registro de cita presencial",
            sol["estado"],
            nuevo_estado,
            f"Cita agendada para el {fecha} a las {hora} en {lugar}.",
        )
        conn.commit()
        return jsonify({"mensaje": "Cita presencial registrada correctamente."}), 201
    finally:
        conn.close()


@admin_bp.get("/configuracion")
@admin_required
def obtener_configuracion_admin():
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        reglas_rows = conn.execute("SELECT clave, valor_json, descripcion FROM configuracion_reglas").fetchall()
        reglas = {
            r["clave"]: {"valor": json.loads(r["valor_json"]), "descripcion": r["descripcion"]}
            for r in reglas_rows
        }
        materias = [
            {**dict(m), "procedimientos": json.loads(m["procedimientos_json"] or "[]")}
            for m in conn.execute("SELECT * FROM materias_juridicas ORDER BY orden ASC, id ASC").fetchall()
        ]
        preguntas = [
            {**dict(p), "opciones": json.loads(p["opciones_json"] or "[]")}
            for p in conn.execute("SELECT * FROM preguntas_condicionales ORDER BY materia_id ASC, orden ASC").fetchall()
        ]
        requisitos = [
            dict(r)
            for r in conn.execute("SELECT * FROM requisitos_documentales ORDER BY materia_id ASC, orden ASC").fetchall()
        ]
        estados = [
            dict(e)
            for e in conn.execute("SELECT * FROM estados_solicitud ORDER BY orden ASC").fetchall()
        ]
        return jsonify(
            {
                "reglas": reglas,
                "materias": materias,
                "preguntas": preguntas,
                "requisitos": requisitos,
                "estados": estados,
            }
        )
    finally:
        conn.close()


@admin_bp.put("/configuracion/reglas")
@admin_required
def actualizar_reglas():
    data = request.get_json(silent=True) or {}
    preeval = data.get("preevaluacion_socioeconomica")
    deriv = data.get("derivacion_institucional")

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        if preeval is not None:
            sbu = float(preeval.get("salario_basico_unificado", 482))
            if sbu < 0:
                return jsonify({"error": "El límite salarial no puede ser negativo."}), 400
            parroquias = preeval.get("parroquias_priorizadas") or []
            if isinstance(parroquias, str):
                parroquias = [p.strip() for p in parroquias.split(",") if p.strip()]
            nuevo_val = {
                "canton_requerido": str(preeval.get("canton_requerido", "Guayaquil")).strip(),
                "parroquias_priorizadas": parroquias,
                "salario_basico_unificado": sbu,
                "margen_revision_adicional": float(preeval.get("margen_revision_adicional", 80)),
                "evaluar_otras_fuentes_revision": bool(preeval.get("evaluar_otras_fuentes_revision", True)),
                "nota_simulacion": str(
                    preeval.get("nota_simulacion", Config.DEFAULT_PREEVALUATION_RULES["nota_simulacion"])
                ),
            }
            conn.execute(
                """
                UPDATE configuracion_reglas
                SET valor_json = ?, updated_at = CURRENT_TIMESTAMP
                WHERE clave = 'preevaluacion_socioeconomica'
                """,
                (json.dumps(nuevo_val, ensure_ascii=False),),
            )

        if deriv is not None:
            conn.execute(
                """
                UPDATE configuracion_reglas
                SET valor_json = ?, updated_at = CURRENT_TIMESTAMP
                WHERE clave = 'derivacion_institucional'
                """,
                (json.dumps(deriv, ensure_ascii=False),),
            )

        conn.commit()
        return jsonify({"mensaje": "Reglas actualizadas correctamente."})
    finally:
        conn.close()


@admin_bp.put("/configuracion/materias/<int:materia_id>")
@admin_required
def actualizar_materia(materia_id: int):
    data = request.get_json(silent=True) or {}
    procs = data.get("procedimientos", [])
    if isinstance(procs, str):
        procs = [p.strip() for p in procs.split(",") if p.strip()]

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        conn.execute(
            """
            UPDATE materias_juridicas
            SET nombre = ?, descripcion = ?, es_competencia_familia = ?,
                procedimientos_json = ?, activa = ?
            WHERE id = ?
            """,
            (
                str(data.get("nombre", "")).strip(),
                str(data.get("descripcion", "")).strip(),
                1 if data.get("es_competencia_familia", True) else 0,
                json.dumps(procs, ensure_ascii=False),
                1 if data.get("activa", True) else 0,
                materia_id,
            ),
        )
        conn.commit()
        return jsonify({"mensaje": "Materia y procedimientos actualizados."})
    finally:
        conn.close()


@admin_bp.post("/configuracion/preguntas")
@admin_required
def crear_pregunta():
    data = request.get_json(silent=True) or {}
    materia_id = int(data.get("materia_id", 0))
    clave = str(data.get("clave", "")).strip().lower().replace(" ", "_")
    pregunta = str(data.get("pregunta", "")).strip()
    opciones = data.get("opciones", ["Sí", "No"])
    if isinstance(opciones, str):
        opciones = [o.strip() for o in opciones.split(",") if o.strip()]

    if not materia_id or not clave or not pregunta:
        return jsonify({"error": "Materia, clave y texto de la pregunta son obligatorios."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        conn.execute(
            """
            INSERT INTO preguntas_condicionales (materia_id, clave, pregunta, tipo_respuesta, opciones_json, orden, activa)
            VALUES (?, ?, ?, 'select', ?, ?, 1)
            """,
            (materia_id, clave, pregunta, json.dumps(opciones, ensure_ascii=False), int(data.get("orden", 10))),
        )
        conn.commit()
        return jsonify({"mensaje": "Pregunta condicional creada."}), 201
    finally:
        conn.close()


@admin_bp.delete("/configuracion/preguntas/<int:pregunta_id>")
@admin_required
def eliminar_pregunta(pregunta_id: int):
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        conn.execute("DELETE FROM preguntas_condicionales WHERE id = ?", (pregunta_id,))
        conn.commit()
        return jsonify({"mensaje": "Pregunta eliminada."})
    finally:
        conn.close()


@admin_bp.post("/configuracion/requisitos")
@admin_required
def crear_requisito():
    data = request.get_json(silent=True) or {}
    materia_id = int(data.get("materia_id", 0))
    nombre = str(data.get("nombre", "")).strip()
    categoria = str(data.get("categoria", "general")).strip()
    if categoria not in ("general", "condicional", "revision_juridica"):
        return jsonify({"error": "Categoría inválida."}), 400
    if not materia_id or not nombre:
        return jsonify({"error": "Materia y nombre del requisito son obligatorios."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        cur = conn.execute(
            """
            INSERT INTO requisitos_documentales
            (materia_id, nombre, descripcion, categoria, condicion_pregunta_clave, condicion_valor_esperado, orden, activo)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                materia_id,
                nombre,
                str(data.get("descripcion", "")).strip(),
                categoria,
                str(data.get("condicion_pregunta_clave", "")).strip(),
                str(data.get("condicion_valor_esperado", "")).strip(),
                int(data.get("orden", 10)),
            ),
        )
        conn.commit()
        return jsonify({"mensaje": "Requisito documental agregado.", "id": cur.lastrowid}), 201
    finally:
        conn.close()


@admin_bp.delete("/configuracion/requisitos/<int:req_id>")
@admin_required
def eliminar_requisito(req_id: int):
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        conn.execute("DELETE FROM requisitos_documentales WHERE id = ?", (req_id,))
        conn.commit()
        return jsonify({"mensaje": "Requisito documental eliminado."})
    finally:
        conn.close()


@admin_bp.post("/configuracion/estados")
@admin_required
def crear_estado():
    data = request.get_json(silent=True) or {}
    nombre = str(data.get("nombre", "")).strip()
    codigo = nombre.lower().replace(" ", "_")
    color = str(data.get("color", "slate")).strip()
    if not nombre:
        return jsonify({"error": "Nombre del estado obligatorio."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        conn.execute(
            "INSERT OR IGNORE INTO estados_solicitud (codigo, nombre, color, orden, activo) VALUES (?, ?, ?, ?, 1)",
            (codigo, nombre, color, int(data.get("orden", 10))),
        )
        conn.commit()
        return jsonify({"mensaje": "Estado agregado."}), 201
    finally:
        conn.close()


@admin_bp.post("/demo/limpiar-no-seed")
@admin_required
def limpiar_solicitudes_prueba():
    """Elimina solicitudes creadas durante pruebas manteniendo los casos semilla iniciales."""
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        docs = conn.execute(
            """
            SELECT d.nombre_archivo_seguro
            FROM documentos d
            JOIN solicitudes s ON s.id = d.solicitud_id
            WHERE s.es_demo = 0
            """
        ).fetchall()
        upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
        for d in docs:
            ruta = upload_dir / d["nombre_archivo_seguro"]
            if ruta.exists():
                ruta.unlink(missing_ok=True)

        conn.execute("DELETE FROM solicitudes WHERE es_demo = 0")
        conn.execute(
            "DELETE FROM usuarios WHERE id NOT IN (SELECT DISTINCT usuario_id FROM solicitudes)"
        )
        conn.commit()
        return jsonify({"mensaje": "Se eliminaron las solicitudes de prueba adicionales."})
    finally:
        conn.close()


@admin_bp.post("/demo/reiniciar-bd")
@admin_required
def reiniciar_bd_demo():
    """Reinicia completamente la base de datos de demostración y archivos PDF."""
    db_path = Path(current_app.config["DATABASE_PATH"])
    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])

    if upload_dir.exists():
        for item in upload_dir.iterdir():
            if item.is_file() and item.name != ".gitkeep":
                item.unlink(missing_ok=True)

    if db_path.exists():
        db_path.unlink(missing_ok=True)

    init_db(str(db_path), str(upload_dir))
    return jsonify({"mensaje": "Base de datos y archivos de demostración reiniciados correctamente."})
