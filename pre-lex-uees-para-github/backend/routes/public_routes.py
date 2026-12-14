import json
import os
import secrets
import string
from pathlib import Path
from flask import Blueprint, Response, current_app, jsonify, request, send_file
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from backend.config import Config
from backend.database import get_db_connection
from backend.models.consultorios_guayaquil import recomendar_consultorios_guayaquil
from backend.models.rules_engine import (
    evaluar_socioeconomico,
    generar_checklist,
    obtener_reglas_preevaluacion,
)
from backend.models.validators import (
    generar_nombre_almacenamiento,
    sanitizar_nombre_archivo,
    validar_datos_socioeconomicos,
    validar_pdf_archivo,
)
from backend.services.auth_service import (
    emitir_token_solicitante,
    verificar_token_solicitante,
)
from backend.services.pdf_service import generar_ficha_admision_pdf

public_bp = Blueprint("public", __name__, url_prefix="/api")

ETIQUETAS_DOCUMENTOS = {
    "cedula": "Cédula de identidad escaneada",
    "planilla_servicios": "Planilla de servicios básicos",
    "certificacion_laboral": "Certificación laboral o carta del empleador",
    "certificado_iess": "Certificado del IESS (afiliado, no registra afiliación o cesante)",
    "carta_recomendacion_1": "Certificado de honorabilidad / Carta de recomendación #1",
    "carta_recomendacion_2": "Certificado de honorabilidad / Carta de recomendación #2",
}

SITUACIONES_NO_TRABAJA = {
    "Desempleado",
    "Trabajador del hogar no remunerado",
    "Jubilado / Pensionista",
}


def _staging_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="prelex-staging-pdf")


def _generar_numero_solicitud(conn) -> str:
    row = conn.execute("SELECT COUNT(*) AS total FROM solicitudes").fetchone()
    seq = (row["total"] if row else 0) + 1
    while True:
        candidato = f"PRELEX-2026-{seq:04d}"
        existe = conn.execute(
            "SELECT 1 FROM solicitudes WHERE numero_solicitud = ?", (candidato,)
        ).fetchone()
        if not existe:
            return candidato
        seq += 1


def _generar_codigo_verificacion() -> str:
    alfabeto = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alfabeto) for _ in range(6))


def _cargar_detalle_publico(conn, solicitud_id: int) -> dict | None:
    sol = conn.execute(
        """
        SELECT s.id, s.numero_solicitud, s.codigo_verificacion, s.usuario_id, s.materia_id,
               s.estado, s.procedimiento_seleccionado, s.respuestas_condicionales_json,
               s.checklist_generado_json, s.motivo_rechazo, s.observaciones_solicitante,
               s.created_at, s.updated_at
        FROM solicitudes s
        WHERE s.id = ?
        """,
        (solicitud_id,),
    ).fetchone()
    if not sol:
        return None

    usr = conn.execute(
        """
        SELECT id, nombres_apellidos, cedula, edad, canton, direccion, parroquia, telefono
        FROM usuarios WHERE id = ?
        """,
        (sol["usuario_id"],),
    ).fetchone()

    ev = conn.execute(
        "SELECT * FROM evaluaciones WHERE solicitud_id = ?", (solicitud_id,)
    ).fetchone()

    mat = conn.execute(
        "SELECT id, codigo, nombre, area_general, es_competencia_familia FROM materias_juridicas WHERE id = ?",
        (sol["materia_id"],),
    ).fetchone()

    docs = conn.execute(
        """
        SELECT id, tipo_documento, etiqueta_documento, nombre_original, tamano_bytes,
               es_legible, detalle_legibilidad, estado_revision, observacion, updated_at
        FROM documentos
        WHERE solicitud_id = ?
        ORDER BY id ASC
        """,
        (solicitud_id,),
    ).fetchall()

    cita = conn.execute(
        """
        SELECT id, fecha, hora, lugar, observaciones, instrucciones, estado, created_at
        FROM citas
        WHERE solicitud_id = ?
        ORDER BY id DESC LIMIT 1
        """,
        (solicitud_id,),
    ).fetchone()

    historial = conn.execute(
        """
        SELECT actor, accion, estado_anterior, estado_nuevo, detalle, created_at
        FROM historial_cambios
        WHERE solicitud_id = ?
        ORDER BY id DESC
        """,
        (solicitud_id,),
    ).fetchall()

    return {
        "solicitud": dict(sol),
        "usuario": dict(usr),
        "evaluacion": dict(ev) if ev else {},
        "materia": dict(mat) if mat else {},
        "checklist": json.loads(sol["checklist_generado_json"] or "{}"),
        "respuestas_condicionales": json.loads(sol["respuestas_condicionales_json"] or "{}"),
        "documentos": [dict(d) for d in docs],
        "cita": dict(cita) if cita else None,
        "historial": [dict(h) for h in historial],
    }


@public_bp.get("/health")
def health():
    return jsonify({"status": "ok", "app": "PRE-LEX UEES"})


@public_bp.get("/public/config")
def get_public_config():
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        reglas = obtener_reglas_preevaluacion(conn)
        deriv_row = conn.execute(
            "SELECT valor_json FROM configuracion_reglas WHERE clave = ?",
            ("derivacion_institucional",),
        ).fetchone()
        derivacion = (
            json.loads(deriv_row["valor_json"])
            if deriv_row
            else Config.DEFAULT_DERIVACION_INFO
        )

        materias = [
            {
                **dict(m),
                "procedimientos": json.loads(m["procedimientos_json"] or "[]"),
            }
            for m in conn.execute(
                "SELECT * FROM materias_juridicas WHERE activa = 1 ORDER BY orden ASC, id ASC"
            ).fetchall()
        ]

        preguntas_rows = conn.execute(
            """
            SELECT id, materia_id, clave, pregunta, tipo_respuesta, opciones_json, orden
            FROM preguntas_condicionales
            WHERE activa = 1
            ORDER BY orden ASC, id ASC
            """
        ).fetchall()
        preguntas_por_materia = {}
        for p in preguntas_rows:
            mid = str(p["materia_id"])
            preguntas_por_materia.setdefault(mid, []).append(
                {
                    "id": p["id"],
                    "materia_id": p["materia_id"],
                    "clave": p["clave"],
                    "pregunta": p["pregunta"],
                    "tipo_respuesta": p["tipo_respuesta"],
                    "opciones": json.loads(p["opciones_json"] or "[]"),
                    "orden": p["orden"],
                }
            )

        estados = [
            dict(e)
            for e in conn.execute(
                "SELECT codigo, nombre, color, orden FROM estados_solicitud WHERE activo = 1 ORDER BY orden ASC"
            ).fetchall()
        ]

        return jsonify(
            {
                "reglas_preevaluacion": reglas,
                "derivacion_institucional": derivacion,
                "materias": materias,
                "preguntas_por_materia": preguntas_por_materia,
                "estados": estados,
                "max_upload_mb": current_app.config["MAX_UPLOAD_MB"],
            }
        )
    finally:
        conn.close()


@public_bp.post("/public/preevaluar")
def preevaluar():
    data = request.get_json(silent=True) or {}
    valido, errores, limpio = validar_datos_socioeconomicos(data)
    if not valido:
        return jsonify({"valido": False, "errores": errores}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        reglas = obtener_reglas_preevaluacion(conn)
        resultado = evaluar_socioeconomico(limpio, reglas)
        return jsonify({"valido": True, "datos": limpio, "preevaluacion": resultado})
    finally:
        conn.close()


@public_bp.post("/public/checklist")
def obtener_checklist():
    data = request.get_json(silent=True) or {}
    materia_id = data.get("materia_id")
    respuestas = data.get("respuestas_condicionales") or {}
    if not materia_id:
        return jsonify({"error": "Debe seleccionar una materia jurídica."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        checklist = generar_checklist(conn, int(materia_id), respuestas)
        return jsonify({"checklist": checklist})
    finally:
        conn.close()


@public_bp.post("/public/documentos/staging")
def subir_documento_staging():
    """Valida un archivo PDF y lo guarda de forma segura en almacenamiento privado temporal."""
    tipo_doc = (request.form.get("tipo_documento") or "documento").strip()
    if tipo_doc not in ETIQUETAS_DOCUMENTOS:
        return jsonify({"error": "Tipo de documento no reconocido."}), 400

    if "archivo" not in request.files:
        return jsonify({"error": "No se adjuntó ningún archivo PDF."}), 400

    archivo = request.files["archivo"]
    content_bytes = archivo.read()
    max_bytes = current_app.config["MAX_CONTENT_LENGTH"]

    ok, msg, meta = validar_pdf_archivo(archivo.filename or "", content_bytes, max_bytes)
    if not ok:
        return jsonify({"error": msg}), 400

    nombre_original = sanitizar_nombre_archivo(archivo.filename or "documento.pdf")
    nombre_seguro = generar_nombre_almacenamiento(tipo_doc)

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    upload_dir.mkdir(parents=True, exist_ok=True)
    destino = upload_dir / nombre_seguro
    destino.write_bytes(content_bytes)

    token = _staging_serializer().dumps(
        {
            "tipo_documento": tipo_doc,
            "etiqueta_documento": ETIQUETAS_DOCUMENTOS[tipo_doc],
            "nombre_original": nombre_original,
            "nombre_archivo_seguro": nombre_seguro,
            "tamano_bytes": meta["tamano_bytes"],
            "es_legible": True,
            "detalle_legibilidad": msg,
        }
    )

    return jsonify(
        {
            "file_token": token,
            "tipo_documento": tipo_doc,
            "etiqueta_documento": ETIQUETAS_DOCUMENTOS[tipo_doc],
            "nombre_original": nombre_original,
            "tamano_bytes": meta["tamano_bytes"],
            "es_legible": True,
            "detalle_legibilidad": msg,
        }
    )


@public_bp.post("/public/solicitudes")
def crear_solicitud():
    """Registra la solicitud completa, evaluación socioeconómica, checklist y documentos vinculados."""
    if request.content_type and "multipart/form-data" in request.content_type:
        payload_raw = request.form.get("payload", "{}")
        try:
            data = json.loads(payload_raw)
        except Exception:
            return jsonify({"error": "Formato JSON inválido en payload."}), 400
    else:
        data = request.get_json(silent=True) or {}

    valido, errores, limpio = validar_datos_socioeconomicos(data)
    if not valido:
        return jsonify({"error": "Datos socioeconómicos inválidos.", "errores": errores}), 400

    materia_id = data.get("materia_id")
    if not materia_id:
        return jsonify({"error": "Debe seleccionar una materia jurídica."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        materia = conn.execute(
            "SELECT * FROM materias_juridicas WHERE id = ? AND activa = 1", (int(materia_id),)
        ).fetchone()
        if not materia:
            return jsonify({"error": "Materia jurídica no encontrada."}), 404
        if not materia["es_competencia_familia"]:
            rec = recomendar_consultorios_guayaquil(materia["codigo"], materia["nombre"])
            return (
                jsonify(
                    {
                        "error": rec["mensaje_formal"],
                        "recomendacion": rec,
                    }
                ),
                400,
            )

        # Procesar documentos (vía staged tokens o archivos multipart directos)
        documentos_para_guardar = []
        staged_tokens = data.get("staged_files") or []
        serializer = _staging_serializer()
        upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
        upload_dir.mkdir(parents=True, exist_ok=True)

        for tok in staged_tokens:
            try:
                info = serializer.loads(tok, max_age=60 * 60 * 4)
                ruta_arch = upload_dir / info["nombre_archivo_seguro"]
                if ruta_arch.exists():
                    documentos_para_guardar.append(info)
            except (BadSignature, SignatureExpired):
                return jsonify({"error": "Uno de los documentos cargados expiró o es inválido. Vuelva a subirlo."}), 400

        if request.files:
            max_bytes = current_app.config["MAX_CONTENT_LENGTH"]
            for campo, archivo in request.files.items():
                if not archivo or not archivo.filename:
                    continue
                tipo_doc = campo if campo in ETIQUETAS_DOCUMENTOS else "cedula"
                content_bytes = archivo.read()
                ok_pdf, msg_pdf, meta_pdf = validar_pdf_archivo(
                    archivo.filename, content_bytes, max_bytes
                )
                if not ok_pdf:
                    return jsonify({"error": f"Archivo '{archivo.filename}': {msg_pdf}"}), 400
                seguro = generar_nombre_almacenamiento(tipo_doc)
                (upload_dir / seguro).write_bytes(content_bytes)
                documentos_para_guardar.append(
                    {
                        "tipo_documento": tipo_doc,
                        "etiqueta_documento": ETIQUETAS_DOCUMENTOS[tipo_doc],
                        "nombre_original": sanitizar_nombre_archivo(archivo.filename),
                        "nombre_archivo_seguro": seguro,
                        "tamano_bytes": meta_pdf["tamano_bytes"],
                        "es_legible": True,
                        "detalle_legibilidad": msg_pdf,
                    }
                )

        # Verificar documentos obligatorios (certificación laboral obligatoria solo si trabaja)
        tipos_subidos = {d["tipo_documento"] for d in documentos_para_guardar}
        trabaja = limpio["situacion_laboral"] not in SITUACIONES_NO_TRABAJA
        faltantes_obligatorios = []
        for clave_doc, etiqueta in ETIQUETAS_DOCUMENTOS.items():
            if clave_doc == "certificacion_laboral" and not trabaja:
                continue
            if clave_doc not in tipos_subidos:
                faltantes_obligatorios.append(etiqueta)
        if faltantes_obligatorios:
            return (
                jsonify(
                    {
                        "error": (
                            "Faltan documentos obligatorios en PDF: "
                            + ", ".join(faltantes_obligatorios)
                        )
                    }
                ),
                400,
            )

        reglas = obtener_reglas_preevaluacion(conn)
        preeval = evaluar_socioeconomico(limpio, reglas)
        respuestas = data.get("respuestas_condicionales") or {}
        checklist = generar_checklist(conn, int(materia_id), respuestas)
        procedimiento = str(data.get("procedimiento_seleccionado", "")).strip()

        # Crear o actualizar usuario por cédula (evita duplicación de usuario por clave única)
        usr_row = conn.execute(
            "SELECT id FROM usuarios WHERE cedula = ?", (limpio["cedula"],)
        ).fetchone()
        if usr_row:
            usuario_id = usr_row["id"]
            conn.execute(
                """
                UPDATE usuarios
                SET nombres_apellidos = ?, edad = ?, canton = ?, direccion = ?,
                    parroquia = ?, telefono = ?, acepta_privacidad = 1,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    limpio["nombres_apellidos"],
                    limpio["edad"],
                    limpio["canton"],
                    limpio["direccion"],
                    limpio["parroquia"],
                    limpio["telefono"],
                    usuario_id,
                ),
            )
        else:
            cur_u = conn.execute(
                """
                INSERT INTO usuarios
                (nombres_apellidos, cedula, edad, canton, direccion, parroquia, telefono, acepta_privacidad)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    limpio["nombres_apellidos"],
                    limpio["cedula"],
                    limpio["edad"],
                    limpio["canton"],
                    limpio["direccion"],
                    limpio["parroquia"],
                    limpio["telefono"],
                ),
            )
            usuario_id = cur_u.lastrowid

        numero_solicitud = _generar_numero_solicitud(conn)
        codigo_verificacion = _generar_codigo_verificacion()

        cur_s = conn.execute(
            """
            INSERT INTO solicitudes
            (numero_solicitud, codigo_verificacion, usuario_id, materia_id, estado,
             procedimiento_seleccionado, respuestas_condicionales_json, checklist_generado_json, es_demo)
            VALUES (?, ?, ?, ?, 'Pendiente', ?, ?, ?, 0)
            """,
            (
                numero_solicitud,
                codigo_verificacion,
                usuario_id,
                int(materia_id),
                procedimiento,
                json.dumps(respuestas, ensure_ascii=False),
                json.dumps(checklist, ensure_ascii=False),
            ),
        )
        solicitud_id = cur_s.lastrowid

        conn.execute(
            """
            INSERT INTO evaluaciones
            (solicitud_id, situacion_laboral, tipo_actividad_laboral, ingresos_mensuales,
             afiliacion_iess, otras_fuentes_ingresos, numero_dependientes, observaciones_economicas,
             resultado, codigo_resultado, explicacion, detalle_reglas_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                solicitud_id,
                limpio["situacion_laboral"],
                limpio["tipo_actividad_laboral"],
                limpio["ingresos_mensuales"],
                limpio["afiliacion_iess"],
                limpio["otras_fuentes_ingresos"],
                limpio["numero_dependientes"],
                limpio["observaciones_economicas"],
                preeval["resultado"],
                preeval["codigo"],
                preeval["explicacion"],
                json.dumps(preeval["parametros_aplicados"], ensure_ascii=False),
            ),
        )

        for d in documentos_para_guardar:
            conn.execute(
                """
                INSERT INTO documentos
                (solicitud_id, tipo_documento, etiqueta_documento, nombre_original, nombre_archivo_seguro,
                 tamano_bytes, mime_type, es_legible, detalle_legibilidad, estado_revision, es_privado)
                VALUES (?, ?, ?, ?, ?, ?, 'application/pdf', 1, ?, 'Recibido', 1)
                """,
                (
                    solicitud_id,
                    d["tipo_documento"],
                    d["etiqueta_documento"],
                    d["nombre_original"],
                    d["nombre_archivo_seguro"],
                    d["tamano_bytes"],
                    d.get("detalle_legibilidad", "PDF válido"),
                ),
            )

        conn.execute(
            """
            INSERT INTO historial_cambios
            (solicitud_id, admin_id, actor, accion, estado_anterior, estado_nuevo, detalle)
            VALUES (?, NULL, ?, 'Creación de solicitud', '', 'Pendiente', ?)
            """,
            (
                solicitud_id,
                limpio["nombres_apellidos"],
                f"Solicitud enviada con preevaluación: {preeval['resultado']}.",
            ),
        )

        conn.commit()
        access_token = emitir_token_solicitante(solicitud_id, numero_solicitud)
        detalle = _cargar_detalle_publico(conn, solicitud_id)

        return (
            jsonify(
                {
                    "mensaje": "Solicitud enviada correctamente al Consultorio Jurídico Gratuito UEES.",
                    "numero_solicitud": numero_solicitud,
                    "codigo_verificacion": codigo_verificacion,
                    "access_token": access_token,
                    "detalle": detalle,
                }
            ),
            201,
        )
    finally:
        conn.close()


@public_bp.post("/public/consulta")
def consultar_estado():
    """Consulta segura de estado mediante número de solicitud + cédula o código de verificación."""
    data = request.get_json(silent=True) or {}
    numero = str(data.get("numero_solicitud", "")).strip().upper()
    verificacion = str(data.get("verificacion", "")).strip()

    if not numero or not verificacion:
        return (
            jsonify(
                {
                    "error": "Ingrese su número de solicitud y su número de cédula o código de verificación."
                }
            ),
            400,
        )

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        row = conn.execute(
            """
            SELECT s.id, s.numero_solicitud, s.codigo_verificacion, u.cedula
            FROM solicitudes s
            JOIN usuarios u ON u.id = s.usuario_id
            WHERE UPPER(s.numero_solicitud) = ?
            """,
            (numero,),
        ).fetchone()

        if not row:
            return jsonify({"error": "No se encontró ninguna solicitud con esos datos."}), 404

        coincide = (
            verificacion.upper() == row["codigo_verificacion"].upper()
            or verificacion == row["cedula"]
        )
        if not coincide:
            return (
                jsonify(
                    {
                        "error": "La cédula o código de verificación no coincide con la solicitud."
                    }
                ),
                403,
            )

        detalle = _cargar_detalle_publico(conn, row["id"])
        token = emitir_token_solicitante(row["id"], row["numero_solicitud"])
        return jsonify({"access_token": token, "detalle": detalle})
    finally:
        conn.close()


def _autorizar_solicitante(numero_solicitud: str) -> tuple[dict | None, str | None]:
    token = request.args.get("token") or ""
    auth_header = request.headers.get("Authorization", "")
    if not token and auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()

    payload = verificar_token_solicitante(token)
    if not payload or payload.get("numero_solicitud", "").upper() != numero_solicitud.upper():
        return None, "Acceso denegado: debe verificar su solicitud con su código de verificación o cédula."
    return payload, None


@public_bp.get("/public/solicitudes/<numero_solicitud>/ficha-pdf")
def descargar_ficha_publica(numero_solicitud: str):
    payload, err = _autorizar_solicitante(numero_solicitud)
    if err:
        return jsonify({"error": err}), 403

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        detalle = _cargar_detalle_publico(conn, payload["solicitud_id"])
        if not detalle:
            return jsonify({"error": "Solicitud no encontrada."}), 404

        logo_path = os.path.join(current_app.config["STATIC_FOLDER"], "uees-logo.png")
        pdf_bytes = generar_ficha_admision_pdf(detalle, logo_path=logo_path)
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="Ficha_Admision_{numero_solicitud}.pdf"'
            },
        )
    finally:
        conn.close()


@public_bp.get("/public/solicitudes/<numero_solicitud>/documentos/<int:doc_id>")
def descargar_documento_propio(numero_solicitud: str, doc_id: int):
    """Permite únicamente al titular verificado descargar su propio documento privado."""
    payload, err = _autorizar_solicitante(numero_solicitud)
    if err:
        return jsonify({"error": err}), 403

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        doc = conn.execute(
            "SELECT * FROM documentos WHERE id = ? AND solicitud_id = ?",
            (doc_id, payload["solicitud_id"]),
        ).fetchone()
        if not doc:
            return jsonify({"error": "Documento no encontrado o no pertenece a su solicitud."}), 404

        ruta = Path(current_app.config["UPLOAD_FOLDER"]) / doc["nombre_archivo_seguro"]
        if not ruta.exists():
            return jsonify({"error": "Archivo no disponible en almacenamiento."}), 404

        return send_file(
            ruta,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=doc["nombre_original"],
        )
    finally:
        conn.close()


@public_bp.post("/public/solicitudes/<numero_solicitud>/documentos/<int:doc_id>/reemplazar")
def reemplazar_documento_propio(numero_solicitud: str, doc_id: int):
    """Permite al solicitante corregido reemplazar un documento observado (Ilegible / Incorrecto)."""
    payload, err = _autorizar_solicitante(numero_solicitud)
    if err:
        return jsonify({"error": err}), 403

    if "archivo" not in request.files:
        return jsonify({"error": "Adjunte el nuevo archivo PDF."}), 400

    archivo = request.files["archivo"]
    content_bytes = archivo.read()
    ok, msg, meta = validar_pdf_archivo(
        archivo.filename or "", content_bytes, current_app.config["MAX_CONTENT_LENGTH"]
    )
    if not ok:
        return jsonify({"error": msg}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        doc = conn.execute(
            "SELECT * FROM documentos WHERE id = ? AND solicitud_id = ?",
            (doc_id, payload["solicitud_id"]),
        ).fetchone()
        if not doc:
            return jsonify({"error": "Documento no encontrado."}), 404

        upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
        upload_dir.mkdir(parents=True, exist_ok=True)
        nuevo_seguro = generar_nombre_almacenamiento(doc["tipo_documento"])
        (upload_dir / nuevo_seguro).write_bytes(content_bytes)

        # Eliminar archivo anterior si existía
        anterior = upload_dir / doc["nombre_archivo_seguro"]
        if anterior.exists():
            try:
                anterior.unlink()
            except OSError:
                pass

        conn.execute(
            """
            UPDATE documentos
            SET nombre_original = ?, nombre_archivo_seguro = ?, tamano_bytes = ?,
                es_legible = 1, detalle_legibilidad = ?, estado_revision = 'Recibido',
                observacion = 'Reemplazado por el solicitante para nueva revisión.',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                sanitizar_nombre_archivo(archivo.filename or "documento.pdf"),
                nuevo_seguro,
                meta["tamano_bytes"],
                msg,
                doc_id,
            ),
        )
        conn.execute(
            """
            UPDATE solicitudes
            SET estado = CASE WHEN estado = 'Documentación incompleta' THEN 'En revisión' ELSE estado END,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (payload["solicitud_id"],),
        )
        conn.execute(
            """
            INSERT INTO historial_cambios
            (solicitud_id, admin_id, actor, accion, estado_anterior, estado_nuevo, detalle)
            VALUES (?, NULL, 'Solicitante', 'Reemplazo de documento', '', '', ?)
            """,
            (
                payload["solicitud_id"],
                f"El solicitante reemplazó '{doc['etiqueta_documento']}'.",
            ),
        )
        conn.commit()
        detalle = _cargar_detalle_publico(conn, payload["solicitud_id"])
        return jsonify({"mensaje": "Documento reemplazado correctamente.", "detalle": detalle})
    finally:
        conn.close()


@public_bp.post("/public/recomendar-consultorios")
def recomendar_consultorios():
    """Retorna el mensaje formal de no competencia y las opciones de Consultorios en Guayaquil."""
    data = request.get_json(silent=True) or {}
    materia_id = data.get("materia_id")
    codigo = str(data.get("codigo_materia", "")).strip()
    nombre = str(data.get("nombre_materia", "")).strip()

    if materia_id and not codigo:
        conn = get_db_connection(current_app.config["DATABASE_PATH"])
        try:
            mat = conn.execute(
                "SELECT codigo, nombre FROM materias_juridicas WHERE id = ?",
                (int(materia_id),),
            ).fetchone()
            if mat:
                codigo = mat["codigo"]
                nombre = mat["nombre"]
        finally:
            conn.close()

    return jsonify(recomendar_consultorios_guayaquil(codigo, nombre))
