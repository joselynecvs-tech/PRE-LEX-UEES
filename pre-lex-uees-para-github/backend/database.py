import json
import os
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash
from backend.config import Config


def get_db_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Retorna una conexión SQLite con claves foráneas activas y filas tipo diccionario."""
    target = db_path or Config.DATABASE_PATH
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombres_apellidos TEXT NOT NULL,
    cedula TEXT NOT NULL UNIQUE,
    edad INTEGER NOT NULL,
    canton TEXT NOT NULL,
    direccion TEXT NOT NULL,
    parroquia TEXT NOT NULL,
    telefono TEXT NOT NULL,
    acepta_privacidad INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS administradores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    nombre_completo TEXT NOT NULL,
    rol TEXT NOT NULL DEFAULT 'coordinador',
    activo INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS materias_juridicas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL UNIQUE,
    area_general TEXT NOT NULL DEFAULT 'Familia, Mujer, Niñez y Adolescencia',
    es_competencia_familia INTEGER NOT NULL DEFAULT 1,
    descripcion TEXT NOT NULL DEFAULT '',
    procedimientos_json TEXT NOT NULL DEFAULT '[]',
    activa INTEGER NOT NULL DEFAULT 1,
    orden INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS preguntas_condicionales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    materia_id INTEGER NOT NULL,
    clave TEXT NOT NULL,
    pregunta TEXT NOT NULL,
    tipo_respuesta TEXT NOT NULL DEFAULT 'select',
    opciones_json TEXT NOT NULL DEFAULT '[]',
    orden INTEGER NOT NULL DEFAULT 1,
    activa INTEGER NOT NULL DEFAULT 1,
    UNIQUE(materia_id, clave),
    FOREIGN KEY (materia_id) REFERENCES materias_juridicas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS requisitos_documentales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    materia_id INTEGER NOT NULL,
    nombre TEXT NOT NULL,
    descripcion TEXT NOT NULL DEFAULT '',
    categoria TEXT NOT NULL CHECK(categoria IN ('general', 'condicional', 'revision_juridica')),
    condicion_pregunta_clave TEXT DEFAULT '',
    condicion_valor_esperado TEXT DEFAULT '',
    orden INTEGER NOT NULL DEFAULT 1,
    activo INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (materia_id) REFERENCES materias_juridicas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS estados_solicitud (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL UNIQUE,
    color TEXT NOT NULL DEFAULT 'slate',
    orden INTEGER NOT NULL DEFAULT 1,
    activo INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS configuracion_reglas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    clave TEXT NOT NULL UNIQUE,
    valor_json TEXT NOT NULL,
    descripcion TEXT NOT NULL DEFAULT '',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS solicitudes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    numero_solicitud TEXT NOT NULL UNIQUE,
    codigo_verificacion TEXT NOT NULL,
    usuario_id INTEGER NOT NULL,
    materia_id INTEGER NOT NULL,
    estado TEXT NOT NULL DEFAULT 'Pendiente',
    procedimiento_seleccionado TEXT DEFAULT '',
    respuestas_condicionales_json TEXT NOT NULL DEFAULT '{}',
    checklist_generado_json TEXT NOT NULL DEFAULT '{}',
    motivo_rechazo TEXT DEFAULT '',
    observaciones_solicitante TEXT DEFAULT '',
    observaciones_internas TEXT DEFAULT '',
    es_demo INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (materia_id) REFERENCES materias_juridicas(id)
);

CREATE TABLE IF NOT EXISTS evaluaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    solicitud_id INTEGER NOT NULL UNIQUE,
    situacion_laboral TEXT NOT NULL,
    tipo_actividad_laboral TEXT NOT NULL,
    ingresos_mensuales REAL NOT NULL,
    afiliacion_iess TEXT NOT NULL,
    otras_fuentes_ingresos TEXT NOT NULL,
    numero_dependientes INTEGER NOT NULL DEFAULT 0,
    observaciones_economicas TEXT DEFAULT '',
    resultado TEXT NOT NULL,
    codigo_resultado TEXT NOT NULL,
    explicacion TEXT NOT NULL,
    detalle_reglas_json TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (solicitud_id) REFERENCES solicitudes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS documentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    solicitud_id INTEGER NOT NULL,
    tipo_documento TEXT NOT NULL,
    etiqueta_documento TEXT NOT NULL,
    nombre_original TEXT NOT NULL,
    nombre_archivo_seguro TEXT NOT NULL UNIQUE,
    tamano_bytes INTEGER NOT NULL,
    mime_type TEXT NOT NULL DEFAULT 'application/pdf',
    es_legible INTEGER NOT NULL DEFAULT 1,
    detalle_legibilidad TEXT DEFAULT '',
    estado_revision TEXT NOT NULL DEFAULT 'Recibido'
        CHECK(estado_revision IN ('Recibido', 'En revisión', 'Aprobado', 'Ilegible', 'Incorrecto')),
    observacion TEXT DEFAULT '',
    es_privado INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (solicitud_id) REFERENCES solicitudes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS citas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    solicitud_id INTEGER NOT NULL,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL,
    lugar TEXT NOT NULL DEFAULT 'Consultorio Jurídico Gratuito UEES - Av. 9 de Octubre Nro. 1318 entre Quito y Machala, piso 2, oficina 1',
    observaciones TEXT DEFAULT '',
    instrucciones TEXT DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'Programada',
    created_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (solicitud_id) REFERENCES solicitudes(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES administradores(id)
);

CREATE TABLE IF NOT EXISTS historial_cambios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    solicitud_id INTEGER NOT NULL,
    admin_id INTEGER,
    actor TEXT NOT NULL,
    accion TEXT NOT NULL,
    estado_anterior TEXT DEFAULT '',
    estado_nuevo TEXT DEFAULT '',
    detalle TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (solicitud_id) REFERENCES solicitudes(id) ON DELETE CASCADE,
    FOREIGN KEY (admin_id) REFERENCES administradores(id)
);
"""


def _crear_pdf_ejemplo(ruta: Path, titulo: str, cuerpo: str) -> int:
    """Crea un PDF mínimo válido para los expedientes ficticios de demostración."""
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    ruta.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(ruta), pagesize=letter)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(60, 740, "PRE-LEX UEES · Documento Ficticio de Demostración")
    c.setFont("Helvetica-Bold", 12)
    c.drawString(60, 710, titulo)
    c.setFont("Helvetica", 10)
    c.drawString(60, 680, cuerpo)
    c.drawString(
        60,
        655,
        "Uso exclusivo para pruebas académicas del Consultorio Jurídico Gratuito UEES.",
    )
    c.save()
    return ruta.stat().st_size


def init_db(db_path: str | None = None, upload_dir: str | None = None) -> None:
    """Inicializa el esquema SQLite y carga datos iniciales si está vacío."""
    conn = get_db_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        seed_initial_data(conn, upload_dir=upload_dir)
    finally:
        conn.close()


def seed_initial_data(conn: sqlite3.Connection, upload_dir: str | None = None) -> None:
    """Inserta configuración inicial, materias, reglas, admin demo y casos ficticios."""
    # 1. Administrador de demostración
    existing_admin = conn.execute(
        "SELECT id FROM administradores WHERE username = ?", ("admin",)
    ).fetchone()
    if not existing_admin:
        demo_pw = os.environ.get("ADMIN_DEMO_PASSWORD", "Admin123!")
        conn.execute(
            """
            INSERT INTO administradores (username, password_hash, nombre_completo, rol, activo)
            VALUES (?, ?, ?, ?, 1)
            """,
            (
                "admin",
                generate_password_hash(demo_pw, method="pbkdf2:sha256"),
                "Coordinación Demo - Consultorio Jurídico UEES",
                "administrador",
            ),
        )

    # 2. Estados configurables
    estados = [
        ("pendiente", "Pendiente", "amber", 1),
        ("en_revision", "En revisión", "blue", 2),
        ("documentacion_incompleta", "Documentación incompleta", "orange", 3),
        ("aprobada", "Aprobada", "emerald", 4),
        ("cita_programada", "Cita programada", "wine", 5),
        ("rechazada", "Rechazada", "rose", 6),
    ]
    for codigo, nombre, color, orden in estados:
        conn.execute(
            """
            INSERT OR IGNORE INTO estados_solicitud (codigo, nombre, color, orden, activo)
            VALUES (?, ?, ?, ?, 1)
            """,
            (codigo, nombre, color, orden),
        )

    # 3. Reglas configurables (2 SBU = $970)
    conn.execute(
        """
        INSERT OR IGNORE INTO configuracion_reglas (clave, valor_json, descripcion)
        VALUES (?, ?, ?)
        """,
        (
            "preevaluacion_socioeconomica",
            json.dumps(Config.DEFAULT_PREEVALUATION_RULES, ensure_ascii=False),
            "Criterios socioeconómicos de demostración (Cantón Guayaquil, Tarqui/Ximena, hasta 2 SBU $970).",
        ),
    )

    # 4. Materias jurídicas: 10 causas patrocinables por UEES según los documentos adjuntos + materias no competentes
    materias = [
        # Causas patrocinables en UEES (Familia)
        (
            "alimentos",
            "Demanda de Alimentos",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Demanda para fijación o reclamo de pensión alimenticia a favor de hijas o hijos.",
            [],
            1,
        ),
        (
            "demandado_alimentos",
            "Demandado por Alimentos",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Asesoría y contestación si recibió una citación de demanda de alimentos (dentro de los 10 días posteriores a la citación).",
            [],
            2,
        ),
        (
            "regimen_visitas",
            "Demanda de Régimen de Visitas",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Fijación de días y horarios para visitar y compartir con sus hijas o hijos.",
            [],
            3,
        ),
        (
            "tenencia_patria_potestad",
            "Demanda de Tenencia / Privación de Patria Potestad",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Demanda o modificación de tenencia, o privación de patria potestad de menores.",
            [],
            4,
        ),
        (
            "divorcio_litigioso",
            "Demanda Divorcio Litigioso",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Divorcio por causal cuando uno de los cónyuges no está de acuerdo o existe conflicto.",
            [],
            5,
        ),
        (
            "divorcio_mutuo",
            "Divorcio por Mutuo Consentimiento / Disolución de Unión de Hecho",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Divorcio o disolución de unión de hecho cuando ambas partes están de acuerdo.",
            [],
            6,
        ),
        (
            "curador_especial",
            "Curador Especial",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Designación de curador especial para protección y representación de menores.",
            [],
            7,
        ),
        (
            "union_hecho_postmortem",
            "Declaratoria de Unión de Hecho Post-Mortem",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Reconocimiento judicial de la unión de hecho tras el fallecimiento de la pareja.",
            [],
            8,
        ),
        (
            "recuperacion_menor",
            "Recuperación de Menor",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Demanda para recuperar la custodia y retorno de un hijo o hija menor de edad.",
            [],
            9,
        ),
        (
            "cesion_patria_potestad",
            "Demanda de Cesión de Patria Potestad",
            "Familia, Mujer, Niñez y Adolescencia",
            1,
            "Trámite de cesión de patria potestad entre las partes con acuerdo.",
            [],
            10,
        ),
        # No competentes (muestran mensaje formal + directorio de consultorios en Guayaquil)
        ("violencia_intrafamiliar", "Violencia Intrafamiliar", "Violencia Intrafamiliar", 0, "Delitos, contravenciones y medidas de violencia intrafamiliar.", [], 20),
        ("laboral", "Laboral", "Laboral", 0, "Despido intempestivo, visto bueno, liquidaciones, actas de finiquito.", [], 21),
        ("civil", "Civil", "Civil", 0, "Contratos, deudas, prescripción, amparos posesorios, herencias.", [], 22),
        ("inquilinato", "Inquilinato", "Inquilinato", 0, "Desahucios, terminación de contrato de arriendo, cánones.", [], 23),
        ("penal", "Penal", "Penal", 0, "Delitos, contravenciones y patrocinio penal.", [], 24),
        ("movilidad_humana", "Movilidad Humana", "Movilidad Humana", 0, "Refugio, regularización migratoria, deportación.", [], 25),
        ("garantias_jurisdiccionales", "Garantías Jurisdiccionales / Constitucional", "Garantías Jurisdiccionales", 0, "Acción de protección, habeas corpus, medidas cautelares.", [], 26),
        ("administrativo", "Administrativo", "Administrativo", 0, "Actos administrativos, trámites notariales o registrales.", [], 27),
        ("tierras", "Tierras", "Tierras", 0, "Linderos, servidumbres, SIG Tierras MAGAP.", [], 28),
        ("ejecucion_pena", "Ejecución de la Pena", "Ejecución de la Pena", 0, "Beneficios penitenciarios.", [], 29),
    ]

    for cod, nom, area, comp, desc, procs, orden in materias:
        conn.execute(
            """
            INSERT OR IGNORE INTO materias_juridicas
            (codigo, nombre, area_general, es_competencia_familia, descripcion, procedimientos_json, activa, orden)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (cod, nom, area, comp, desc, json.dumps(procs, ensure_ascii=False), orden),
        )

    materia_ids = {
        row["codigo"]: row["id"]
        for row in conn.execute("SELECT id, codigo FROM materias_juridicas").fetchall()
    }

    # 5. Preguntas condicionales por cada causa patrocinable
    count_preguntas = conn.execute("SELECT COUNT(*) AS c FROM preguntas_condicionales").fetchone()["c"]
    if count_preguntas == 0:
        preguntas = [
            # Demanda Divorcio Litigioso
            ("divorcio_litigioso", "existen_hijos_menores", "¿Existen hijos menores de edad dentro del matrimonio?", "select", ["Sí", "No"], 1),
            ("divorcio_litigioso", "hijos_fuera_compromiso", "¿Existen hijos fuera del compromiso?", "select", ["No", "Sí"], 2),
            ("divorcio_litigioso", "conoce_domicilio", "¿Conoce el domicilio exacto del demandado/a?", "select", ["Sí", "No"], 3),
            ("divorcio_litigioso", "alimentos_fijados", "¿Ya tiene fijada una pensión de alimentos para sus hijos?", "select", ["No", "Sí"], 4),

            # Divorcio por Mutuo Consentimiento / Disolución de Unión de Hecho
            ("divorcio_mutuo", "existen_hijos_menores", "¿Existen hijos menores de edad?", "select", ["Sí", "No"], 1),
            ("divorcio_mutuo", "adquirieron_bienes", "¿Adquirieron bienes durante el matrimonio o unión de hecho?", "select", ["No", "Sí"], 2),
            ("divorcio_mutuo", "alimentos_fijados", "¿Ya tiene fijados los alimentos y los hijos viven con usted?", "select", ["No", "Sí"], 3),

            # Curador Especial
            ("curador_especial", "tiene_curador_insinuadores", "¿Cuenta ya con un familiar para curador y dos familiares como insinuadores?", "select", ["Sí", "Aún por definir"], 1),

            # Demandado por Alimentos
            ("demandado_alimentos", "tiene_otros_hijos", "¿Tiene otros hijos dependientes (cargas familiares)?", "select", ["Sí", "No"], 1),
            ("demandado_alimentos", "trabaja_dependencia", "¿Labora bajo relación de dependencia?", "select", ["Sí", "No"], 2),

            # Demanda de Régimen de Visitas
            ("regimen_visitas", "conoce_domicilio", "¿Conoce el domicilio exacto del demandado/a?", "select", ["Sí", "No"], 1),

            # Demanda de Tenencia / Privación de Patria Potestad
            ("tenencia_patria_potestad", "conoce_domicilio", "¿Conoce el domicilio exacto del demandado/a?", "select", ["Sí", "No"], 1),
            ("tenencia_patria_potestad", "es_modificacion", "¿Se trata de una modificación de tenencia ya existente?", "select", ["No", "Sí"], 2),

            # Declaratoria de Unión de Hecho Post-Mortem
            ("union_hecho_postmortem", "existen_hijos", "¿Existen hijos de la pareja?", "select", ["Sí", "No"], 1),
            ("union_hecho_postmortem", "conoce_domicilio", "¿Conoce el domicilio exacto del demandado/a o herederos?", "select", ["Sí", "No"], 2),
            ("union_hecho_postmortem", "existen_menores_tenencia", "¿Existen hijos menores de edad bajo su tenencia?", "select", ["Sí", "No"], 3),

            # Demanda de Alimentos
            ("alimentos", "conoce_domicilio", "¿Conoce el domicilio exacto del demandado/a?", "select", ["Sí", "No"], 1),
            ("alimentos", "tiene_info_demandado", "¿Cuenta con información adicional del demandado (cédula, cuentas, IESS, bienes o vehículo)?", "select", ["Sí", "No"], 2),

            # Recuperación de Menor
            ("recuperacion_menor", "conoce_domicilio", "¿Conoce el domicilio exacto donde se encuentra el demandado/a?", "select", ["Sí", "No"], 1),

            # Demanda de Cesión de Patria Potestad
            ("cesion_patria_potestad", "acuerdo_partes", "¿Ambas partes cuentan con sus documentos vigentes?", "select", ["Sí", "En recopilación"], 1),
        ]
        for cod, clave, preg, tipo, opts, orden in preguntas:
            conn.execute(
                """
                INSERT INTO preguntas_condicionales (materia_id, clave, pregunta, tipo_respuesta, opciones_json, orden, activa)
                VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                (materia_ids[cod], clave, preg, tipo, json.dumps(opts, ensure_ascii=False), orden),
            )

    # 6. Requisitos documentales exactos según los documentos adjuntos de UEES
    count_reqs = conn.execute("SELECT COUNT(*) AS c FROM requisitos_documentales").fetchone()["c"]
    if count_reqs == 0:
        reqs = [
            # 1. REQUISITOS PARA DEMANDA DIVORCIO LITIGIOSO
            ("divorcio_litigioso", "Copia de cédula y certificado de votación, a colores, de la parte actora", "Documento vigente y legible a colores.", "general", "", "", 1),
            ("divorcio_litigioso", "Acta de Matrimonio actualizada (original)", "Emitida por el Registro Civil.", "general", "", "", 2),
            ("divorcio_litigioso", "Partida de Nacimiento de hijos actualizada (original)", "Original actualizada del Registro Civil.", "condicional", "existen_hijos_menores", "Sí", 3),
            ("divorcio_litigioso", "Partida de nacimiento de hijos fuera del compromiso actualizada (original)", "Requerida si existen hijos fuera del compromiso.", "condicional", "hijos_fuera_compromiso", "Sí", 4),
            ("divorcio_litigioso", "Dirección completa y exacta del demandado/a, croquis, foto de la casa y foto del demandado", "Calle principal, secundaria, manzana, villa, parroquia y referencias con nombres.", "condicional", "conoce_domicilio", "Sí", 5),
            ("divorcio_litigioso", "Averiguación en Registro Civil, Consejo Nacional Electoral y certificado del Ministerio de Relaciones Exteriores", "Obligatorio antes de publicaciones por la prensa cuando se desconoce domicilio.", "revision_juridica", "conoce_domicilio", "No", 6),
            ("divorcio_litigioso", "Copias de cédulas de tres testigos que hayan presenciado el hecho", "Anotar en las copias: teléfono, ocupación y dirección.", "general", "", "", 7),
            ("divorcio_litigioso", "Copia de cuenta bancaria", "Requerida si no tiene fijados los alimentos y los hijos viven con usted.", "condicional", "alimentos_fijados", "No", 8),
            ("divorcio_litigioso", "Copia de cédula del Curador Ad-Litem y de 2 insinuadores (familiares)", "Requerido en caso de existir menores de edad.", "condicional", "existen_hijos_menores", "Sí", 9),

            # 2. REQUISITOS PARA DIVORCIO POR MUTUO CONSENTIMIENTO / DISOLUCIÓN DE UNIÓN DE HECHO
            ("divorcio_mutuo", "Copias de cédula y certificado de votación a colores de ambos cónyuges", "Copias a color de las dos partes.", "general", "", "", 1),
            ("divorcio_mutuo", "Acta de Matrimonio actualizada (original) o Acta de registro de unión de hecho actualizada (original)", "Según corresponda a divorcio o disolución de unión de hecho.", "general", "", "", 2),
            ("divorcio_mutuo", "Partida de Nacimiento de hijos actualizada (original)", "Original emitida por el Registro Civil.", "condicional", "existen_hijos_menores", "Sí", 3),
            ("divorcio_mutuo", "Documentos que acrediten los bienes adquiridos", "Escrituras o matrículas si adquirieron bienes.", "condicional", "adquirieron_bienes", "Sí", 4),
            ("divorcio_mutuo", "Certificado bancario a su nombre (de cualquier entidad bancaria)", "Necesario si no tiene fijado los alimentos y los hijos viven con usted.", "condicional", "alimentos_fijados", "No", 5),
            ("divorcio_mutuo", "Copia de cédula del Curador Ad-Litem y de 2 insinuadores (familiares)", "Anotar en las copias: teléfono, ocupación y dirección.", "condicional", "existen_hijos_menores", "Sí", 6),

            # 3. REQUISITOS CURADOR ESPECIAL
            ("curador_especial", "1 Copia de cédula y certificado de votación de la parte actora (a colores)", "Copia a colores vigente.", "general", "", "", 1),
            ("curador_especial", "1 Copia de cédula de curador y copias de cédulas de 2 insinuadores (familiares)", "Anotar en las copias: cédula, teléfono, ocupación y dirección del curador e insinuadores.", "general", "", "", 2),
            ("curador_especial", "Partida de nacimiento de hijo actualizada y original", "Emitida por el Registro Civil.", "general", "", "", 3),
            ("curador_especial", "Certificado de no poseer bienes del Registro de la Propiedad de los menores (plan habitacional municipal)", "Revisión jurídica y registral previa.", "revision_juridica", "", "", 4),

            # 4. REQUISITOS PARA DEMANDADO POR ALIMENTOS
            ("demandado_alimentos", "Copia de cédula y certificado de votación, a colores", "Documento del solicitante demandado.", "general", "", "", 1),
            ("demandado_alimentos", "Partida de nacimiento de otros hijos dependientes (cargas familiares)", "Para acreditar cargas familiares adicionales.", "condicional", "tiene_otros_hijos", "Sí", 2),
            ("demandado_alimentos", "Certificado del IESS (afiliado, no registra afiliación o cesante)", "Descargado del portal del IESS.", "general", "", "", 3),
            ("demandado_alimentos", "Últimos 6 roles de pago", "Requerido en caso de laborar bajo relación de dependencia.", "condicional", "trabaja_dependencia", "Sí", 4),
            ("demandado_alimentos", "Copia de la demanda (IMPORTANTE: NO deben transcurrir 10 días después de la citación)", "Revisión urgente del plazo legal tras la citación.", "revision_juridica", "", "", 5),

            # 5. REQUISITOS PARA DEMANDA DE RÉGIMEN DE VISITAS
            ("regimen_visitas", "Copia de cédula y certificado de votación, a colores, de la parte actora", "Copia vigente a colores.", "general", "", "", 1),
            ("regimen_visitas", "Partida de Nacimiento de hijos actualizada (original)", "Emitida por el Registro Civil.", "general", "", "", 2),
            ("regimen_visitas", "Dirección completa y exacta del demandado/a, croquis, foto de la casa y foto del demandado", "Calle principal, secundaria, manzana, villa, parroquia y referencias.", "condicional", "conoce_domicilio", "Sí", 3),
            ("regimen_visitas", "Averiguación en Registro Civil, Consejo Nacional Electoral y certificado del Ministerio de Relaciones Exteriores", "Obligatorio antes de publicaciones por la prensa si desconoce domicilio.", "revision_juridica", "conoce_domicilio", "No", 4),
            ("regimen_visitas", "Horario determinado de días que solicite las visitas", "Propuesta clara de días y horas.", "general", "", "", 5),
            ("regimen_visitas", "Copias de cédulas de tres testigos que hayan presenciado el hecho que se demanda", "Anotar en las mismas: teléfono, ocupación y dirección.", "general", "", "", 6),

            # 6. REQUISITOS PARA DEMANDA DE TENENCIA / PRIVACIÓN DE PATRIA POTESTAD
            ("tenencia_patria_potestad", "Copia de cédula y certificado de votación, a colores, de la parte actora", "Copia vigente a colores.", "general", "", "", 1),
            ("tenencia_patria_potestad", "Partida de Nacimiento de hijos actualizada (original y copia)", "Emitida por el Registro Civil.", "general", "", "", 2),
            ("tenencia_patria_potestad", "Dirección completa y exacta del demandado/a, croquis, foto de la casa y foto del demandado", "Calle principal, secundaria, manzana, villa, parroquia y referencias.", "condicional", "conoce_domicilio", "Sí", 3),
            ("tenencia_patria_potestad", "Averiguación en Registro Civil, Consejo Nacional Electoral y certificado del Ministerio de Relaciones Exteriores", "Obligatorio antes de publicaciones por la prensa si desconoce domicilio.", "revision_juridica", "conoce_domicilio", "No", 4),
            ("tenencia_patria_potestad", "Copias de cédulas de tres testigos que hayan presenciado el hecho que se demanda", "Anotar teléfono, ocupación y dirección.", "general", "", "", 5),
            ("tenencia_patria_potestad", "Fotos de convivencia familiar con los menores", "Respaldo fotográfico del entorno familiar.", "general", "", "", 6),
            ("tenencia_patria_potestad", "Pruebas que pueda agregar (antecedentes de violencia, maltrato, abandono de hogar)", "Valoración probatoria por abogado/a del consultorio.", "revision_juridica", "", "", 7),
            ("tenencia_patria_potestad", "Copia de la resolución previa", "Requerida en caso de que sea modificación de tenencia.", "condicional", "es_modificacion", "Sí", 8),

            # 7. REQUISITOS PARA DECLARATORIA DE UNIÓN DE HECHO POST-MORTEM
            ("union_hecho_postmortem", "Copia de cédula y certificado de votación de la actora", "Copia vigente legible.", "general", "", "", 1),
            ("union_hecho_postmortem", "Partida de Nacimiento de hijos actualizada (original)", "Si existen hijos en común.", "condicional", "existen_hijos", "Sí", 2),
            ("union_hecho_postmortem", "Certificado de defunción actualizado (original)", "Emitido por el Registro Civil.", "general", "", "", 3),
            ("union_hecho_postmortem", "Dirección completa y exacta del demandado/a, croquis, foto de la casa y foto del demandado", "Calle principal, secundaria, manzana, villa, parroquia y referencias.", "condicional", "conoce_domicilio", "Sí", 4),
            ("union_hecho_postmortem", "Averiguación en Registro Civil, Consejo Nacional Electoral y certificado del Ministerio de Relaciones Exteriores", "Antes de hacer publicaciones de la prensa si desconoce domicilio.", "revision_juridica", "conoce_domicilio", "No", 5),
            ("union_hecho_postmortem", "Copias de cédulas de tres testigos que hayan presenciado el hecho que se demanda", "Anotar teléfono, ocupación y dirección.", "general", "", "", 6),
            ("union_hecho_postmortem", "Fotos de convivencia familiar u otros documentos que prueben la unión de hecho", "Respaldos de convivencia pública y notoria.", "general", "", "", 7),
            ("union_hecho_postmortem", "Copia de cédula de un Curador Ad-Litem y de 2 insinuadores (familiares)", "Si existen menores bajo su tenencia; anotar teléfono, ocupación y dirección.", "condicional", "existen_menores_tenencia", "Sí", 8),
            ("union_hecho_postmortem", "Certificado de datos personales emitido por el Registro Civil del difunto/a actualizado (original)", "Documento original del Registro Civil.", "general", "", "", 9),

            # 8. REQUISITOS PARA DEMANDA DE ALIMENTOS
            ("alimentos", "Copia de cédula y certificado de votación, a colores, de la parte actora", "Documento vigente a colores.", "general", "", "", 1),
            ("alimentos", "Partida de Nacimiento de hijos actualizada (original)", "Emitida por el Registro Civil.", "general", "", "", 2),
            ("alimentos", "Dirección completa y exacta del demandado/a, croquis, foto de la casa y foto del demandado", "Calle principal, secundaria, manzana, villa, parroquia y referencias.", "condicional", "conoce_domicilio", "Sí", 3),
            ("alimentos", "Averiguación en Registro Civil, Consejo Nacional Electoral y certificado del Ministerio de Relaciones Exteriores", "Obligatorio si desconoce el domicilio del demandado antes de citación por prensa.", "revision_juridica", "conoce_domicilio", "No", 4),
            ("alimentos", "Facturas de gastos de los niños, certificado de estudios, etc.", "Respaldos de alimentación, educación, salud y vestimenta.", "general", "", "", 5),
            ("alimentos", "Certificado de cuenta bancaria (original)", "Para el depósito de la pensión alimenticia.", "general", "", "", 6),
            ("alimentos", "Información del demandado (No. cédula, cuentas bancarias, afiliación IESS, certificado ATM vehículo, Registro Propiedad, SRI, etc.)", "Opcional pero útil para acreditar capacidad económica del demandado.", "condicional", "tiene_info_demandado", "Sí", 7),

            # 9. REQUISITOS PARA RECUPERACIÓN DE MENOR
            ("recuperacion_menor", "Copia de cédula y certificado de votación, a colores, de la parte actora", "Documento vigente a colores.", "general", "", "", 1),
            ("recuperacion_menor", "Partida de nacimiento de hijos actualizada y original", "Emitida por el Registro Civil.", "general", "", "", 2),
            ("recuperacion_menor", "Dirección completa y exacta del demandado/a, croquis, foto de la casa y foto del demandado", "Calle principal, secundaria, manzana, villa, parroquia y referencias.", "condicional", "conoce_domicilio", "Sí", 3),
            ("recuperacion_menor", "Averiguación en Registro Civil, Consejo Nacional Electoral y certificado del Ministerio de Relaciones Exteriores", "Antes de publicaciones por la prensa si desconoce el lugar donde vive.", "revision_juridica", "conoce_domicilio", "No", 4),

            # 10. REQUISITOS PARA DEMANDA DE CESIÓN DE PATRIA POTESTAD
            ("cesion_patria_potestad", "Copias de cédulas y certificados de votación (a color) de las partes", "Copias vigentes a color de ambos progenitores/partes.", "general", "", "", 1),
            ("cesion_patria_potestad", "Partida de Nacimiento de hijos actualizada (original)", "Emitida por el Registro Civil.", "general", "", "", 2),
        ]
        for cod, nom, desc, cat, cclave, cval, orden in reqs:
            conn.execute(
                """
                INSERT INTO requisitos_documentales
                (materia_id, nombre, descripcion, categoria, condicion_pregunta_clave, condicion_valor_esperado, orden, activo)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (materia_ids[cod], nom, desc, cat, cclave, cval, orden),
            )

    # 7. Casos ficticios de demostración
    count_sol = conn.execute("SELECT COUNT(*) AS c FROM solicitudes").fetchone()["c"]
    if count_sol == 0:
        _seed_demo_solicitudes(conn, materia_ids, upload_dir=upload_dir)

    conn.commit()


def _seed_demo_solicitudes(conn: sqlite3.Connection, materia_ids: dict, upload_dir: str | None = None) -> None:
    """Crea 3 solicitudes ficticias realistas para demostración del sistema."""
    admin_row = conn.execute("SELECT id FROM administradores WHERE username = 'admin'").fetchone()
    admin_id = admin_row["id"] if admin_row else None
    up_dir = Path(upload_dir or Config.UPLOAD_FOLDER)
    up_dir.mkdir(parents=True, exist_ok=True)

    demos = [
        {
            "numero": "PRELEX-2026-0001",
            "verificacion": "UEES26",
            "usuario": (
                "María Elena Cedeño Mora",
                "0912345675",
                31,
                "Guayaquil",
                "Coop. Juan Montalvo Mz 14 Solar 8",
                "Tarqui",
                "0991122334",
            ),
            "materia": "alimentos",
            "estado": "Cita programada",
            "respuestas": {"conoce_domicilio": "Sí", "tiene_info_demandado": "Sí"},
            "eval": ("Subempleado / Trabajo ocasional", "Comercio informal de alimentos", 360.0, "No", "Ninguna", 2, "Ingresos variables por ventas diarias.", "Preevaluación favorable", "favorable", "Cumple preliminarmente con los criterios configurados: reside en Guayaquil, parroquia Tarqui, y sus ingresos ($360.00) son menores al límite de 2 SBU ($970.00)."),
            "obs_internas": "Caso ficticio demo: documentación completa y verificada.",
            "docs": [
                ("cedula", "Cédula de identidad escaneada", "cedula_maria_demo.pdf", "Aprobado", ""),
                ("planilla_servicios", "Planilla de servicios básicos", "planilla_tarqui_demo.pdf", "Aprobado", ""),
                ("certificacion_laboral", "Certificación laboral o carta del empleador", "cert_lab_maria_demo.pdf", "Aprobado", ""),
                ("certificado_iess", "Certificado del IESS", "iess_maria_demo.pdf", "Aprobado", ""),
                ("carta_recomendacion_1", "Certificado de honorabilidad / Carta #1", "recomendacion1_demo.pdf", "Aprobado", ""),
                ("carta_recomendacion_2", "Certificado de honorabilidad / Carta #2", "recomendacion2_demo.pdf", "Aprobado", ""),
            ],
            "cita": ("2026-12-18", "09:30", "Consultorio Jurídico Gratuito UEES - Av. 9 de Octubre Nro. 1318", "Traer ficha digital impresa, sobre manila y partidas originales.", "Asistir 15 minutos antes con su cédula original y las partidas de nacimiento."),
        },
        {
            "numero": "PRELEX-2026-0002",
            "verificacion": "LEX482",
            "usuario": (
                "Carlos Alberto Paredes Vera",
                "0923456784",
                39,
                "Guayaquil",
                "Guasmo Sur Cooperativa Unión de Bananeros Mz 42",
                "Ximena",
                "0987654321",
            ),
            "materia": "divorcio_mutuo",
            "estado": "Documentación incompleta",
            "respuestas": {"existen_hijos_menores": "Sí", "adquirieron_bienes": "No", "alimentos_fijados": "No"},
            "eval": ("Empleado dependiente", "Auxiliar de bodega", 620.0, "Sí", "Ninguna", 1, "Percibe salario inferior a 2 SBU.", "Preevaluación favorable", "favorable", "Cumple preliminarmente con los criterios configurados: reside en Guayaquil, parroquia Ximena, e ingresos ($620.00) <= 2 SBU ($970.00)."),
            "obs_internas": "Falta reemplazar certificado de honorabilidad #2 por documento legible.",
            "docs": [
                ("cedula", "Cédula de identidad escaneada", "cedula_carlos_demo.pdf", "Aprobado", ""),
                ("planilla_servicios", "Planilla de servicios básicos", "planilla_carlos_demo.pdf", "Aprobado", ""),
                ("certificacion_laboral", "Certificación laboral o carta del empleador", "cert_carlos_demo.pdf", "Aprobado", ""),
                ("certificado_iess", "Certificado del IESS", "iess_carlos_demo.pdf", "Aprobado", ""),
                ("carta_recomendacion_1", "Certificado de honorabilidad / Carta #1", "rec1_carlos_demo.pdf", "Aprobado", ""),
                ("carta_recomendacion_2", "Certificado de honorabilidad / Carta #2", "rec2_carlos_demo.pdf", "Ilegible", "El documento escaneado está borroso; por favor cargue una versión más nítida."),
            ],
            "cita": None,
        },
        {
            "numero": "PRELEX-2026-0003",
            "verificacion": "GYE093",
            "usuario": (
                "Lucía Fernanda Zambrano Quijije",
                "0934567892",
                28,
                "Guayaquil",
                "Calle 29 y Portete",
                "Febres Cordero",
                "0995544332",
            ),
            "materia": "tenencia_patria_potestad",
            "estado": "En revisión",
            "respuestas": {"conoce_domicilio": "Sí", "es_modificacion": "No"},
            "eval": ("Desempleado", "Sin empleo fijo actualmente", 220.0, "No", "Bono de Desarrollo Humano", 2, "Recibe apoyo eventual de familiares.", "Requiere revisión adicional", "revision_adicional", "Reside en Guayaquil fuera de las parroquias priorizadas (Tarqui, Ximena); requiere verificación adicional."),
            "obs_internas": "Verificar sectorización y vulnerabilidad socioeconómica.",
            "docs": [
                ("cedula", "Cédula de identidad escaneada", "cedula_lucia_demo.pdf", "En revisión", ""),
                ("planilla_servicios", "Planilla de servicios básicos", "planilla_lucia_demo.pdf", "Recibido", ""),
                ("certificado_iess", "Certificado del IESS", "iess_lucia_demo.pdf", "Recibido", ""),
                ("carta_recomendacion_1", "Certificado de honorabilidad / Carta #1", "rec1_lucia_demo.pdf", "Recibido", ""),
                ("carta_recomendacion_2", "Certificado de honorabilidad / Carta #2", "rec2_lucia_demo.pdf", "Recibido", ""),
            ],
            "cita": None,
        },
    ]

    from backend.models.rules_engine import generar_checklist

    for d in demos:
        u = d["usuario"]
        cur_u = conn.execute(
            """
            INSERT INTO usuarios (nombres_apellidos, cedula, edad, canton, direccion, parroquia, telefono, acepta_privacidad)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """,
            u,
        )
        usuario_id = cur_u.lastrowid
        mat_id = materia_ids[d["materia"]]
        checklist = generar_checklist(conn, mat_id, d["respuestas"])

        cur_s = conn.execute(
            """
            INSERT INTO solicitudes
            (numero_solicitud, codigo_verificacion, usuario_id, materia_id, estado, procedimiento_seleccionado,
             respuestas_condicionales_json, checklist_generado_json, observaciones_internas, es_demo)
            VALUES (?, ?, ?, ?, ?, '', ?, ?, ?, 1)
            """,
            (
                d["numero"],
                d["verificacion"],
                usuario_id,
                mat_id,
                d["estado"],
                json.dumps(d["respuestas"], ensure_ascii=False),
                json.dumps(checklist, ensure_ascii=False),
                d["obs_internas"],
            ),
        )
        solicitud_id = cur_s.lastrowid

        ev = d["eval"]
        conn.execute(
            """
            INSERT INTO evaluaciones
            (solicitud_id, situacion_laboral, tipo_actividad_laboral, ingresos_mensuales, afiliacion_iess,
             otras_fuentes_ingresos, numero_dependientes, observaciones_economicas, resultado, codigo_resultado,
             explicacion, detalle_reglas_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                solicitud_id,
                ev[0],
                ev[1],
                ev[2],
                ev[3],
                ev[4],
                ev[5],
                ev[6],
                ev[7],
                ev[8],
                ev[9],
                json.dumps(Config.DEFAULT_PREEVALUATION_RULES, ensure_ascii=False),
            ),
        )

        for tipo_doc, etiqueta, nombre_orig, estado_rev, obs in d["docs"]:
            seguro = f"demo_{d['numero'].lower()}_{tipo_doc}.pdf"
            tam = _crear_pdf_ejemplo(
                up_dir / seguro,
                f"{etiqueta} - {u[0]}",
                f"Solicitud {d['numero']} | Cédula ficticia: {u[1]} | Estado inicial: {estado_rev}",
            )
            conn.execute(
                """
                INSERT INTO documentos
                (solicitud_id, tipo_documento, etiqueta_documento, nombre_original, nombre_archivo_seguro,
                 tamano_bytes, mime_type, es_legible, detalle_legibilidad, estado_revision, observacion, es_privado)
                VALUES (?, ?, ?, ?, ?, ?, 'application/pdf', 1, 'PDF válido y legible (1 pág.)', ?, ?, 1)
                """,
                (solicitud_id, tipo_doc, etiqueta, nombre_orig, seguro, tam, estado_rev, obs),
            )

        if d["cita"]:
            c = d["cita"]
            conn.execute(
                """
                INSERT INTO citas (solicitud_id, fecha, hora, lugar, observaciones, instrucciones, estado, created_by)
                VALUES (?, ?, ?, ?, ?, ?, 'Programada', ?)
                """,
                (solicitud_id, c[0], c[1], c[2], c[3], c[4], admin_id),
            )

        conn.execute(
            """
            INSERT INTO historial_cambios (solicitud_id, admin_id, actor, accion, estado_anterior, estado_nuevo, detalle)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                solicitud_id,
                admin_id,
                "Sistema (Carga Demo)",
                "Registro inicial de demostración",
                "",
                d["estado"],
                f"Expediente ficticio {d['numero']} generado para demostración académica.",
            ),
        )
