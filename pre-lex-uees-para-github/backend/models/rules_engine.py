import json
from backend.config import Config


def obtener_reglas_preevaluacion(conn) -> dict:
    """Obtiene las reglas configurables de preevaluación desde SQLite."""
    row = conn.execute(
        "SELECT valor_json FROM configuracion_reglas WHERE clave = ?",
        ("preevaluacion_socioeconomica",),
    ).fetchone()
    if not row:
        return dict(Config.DEFAULT_PREEVALUATION_RULES)
    try:
        reglas = json.loads(row["valor_json"])
        merged = dict(Config.DEFAULT_PREEVALUATION_RULES)
        merged.update(reglas)
        return merged
    except Exception:
        return dict(Config.DEFAULT_PREEVALUATION_RULES)


def evaluar_socioeconomico(datos: dict, reglas: dict) -> dict:
    """
    Motor de reglas configurable de preevaluación socioeconómica.
    Criterios base configurados (simulación académica, modificables en Admin):
      - Cantón: Guayaquil
      - Parroquias priorizadas: Tarqui, Ximena
      - Límite monetario: <= Salario Básico Unificado ($482)
    """
    canton_req = str(reglas.get("canton_requerido", "Guayaquil")).strip()
    parroquias_req = [
        str(p).strip() for p in reglas.get("parroquias_priorizadas", ["Tarqui", "Ximena"])
    ]
    sbu = float(reglas.get("salario_basico_unificado", 970.0))
    margen = float(reglas.get("margen_revision_adicional", 80.0))
    evaluar_otras = bool(reglas.get("evaluar_otras_fuentes_revision", True))

    canton_user = str(datos.get("canton", "")).strip()
    parroquia_user = str(datos.get("parroquia", "")).strip()
    ingresos = float(datos.get("ingresos_mensuales", 0.0))
    otras_fuentes = str(datos.get("otras_fuentes_ingresos", "Ninguna")).strip()
    dependientes = int(datos.get("numero_dependientes", 0))

    cumple_canton = canton_user.lower() == canton_req.lower()
    cumple_parroquia = parroquia_user.lower() in [p.lower() for p in parroquias_req]
    cumple_ingreso = ingresos <= sbu
    en_margen_revision = sbu < ingresos <= (sbu + margen)
    tiene_otras_fuentes = otras_fuentes.lower() not in ("", "ninguna", "no")

    criterios_evaluados = [
        {
            "criterio": f"Residencia en el cantón {canton_req}",
            "valor_usuario": canton_user,
            "cumple": cumple_canton,
            "detalle": (
                f"Reside en {canton_req}."
                if cumple_canton
                else f"El cantón declarado ({canton_user}) no coincide con el configurado ({canton_req})."
            ),
        },
        {
            "criterio": f"Zona priorizada ({', '.join(parroquias_req)})",
            "valor_usuario": parroquia_user,
            "cumple": cumple_parroquia,
            "detalle": (
                f"La parroquia {parroquia_user} está dentro de las zonas de atención priorizada."
                if cumple_parroquia
                else f"La parroquia {parroquia_user} no figura en la lista priorizada ({', '.join(parroquias_req)})."
            ),
        },
        {
            "criterio": f"Ingresos mensuales <= 2 SBU (${sbu:.2f})",
            "valor_usuario": f"${ingresos:.2f}",
            "cumple": cumple_ingreso,
            "detalle": (
                f"Ingresos (${ingresos:.2f}) iguales o inferiores al límite configurado de 2 Salarios Básicos Unificados (${sbu:.2f})."
                if cumple_ingreso
                else f"Ingresos (${ingresos:.2f}) superan el límite configurado (${sbu:.2f})."
            ),
        },
    ]

    if not cumple_canton or (not cumple_ingreso and not en_margen_revision):
        resultado = "No cumple preliminarmente los criterios configurados"
        codigo = "no_cumple"
        razones = []
        if not cumple_canton:
            razones.append(f"el cantón declarado ({canton_user}) es distinto a {canton_req}")
        if not cumple_ingreso and not en_margen_revision:
            razones.append(
                f"los ingresos mensuales (${ingresos:.2f}) superan el límite configurado de 2 SBU (${sbu:.2f})"
            )
        explicacion = (
            "Según los parámetros vigentes de demostración, la solicitud no cumple preliminarmente porque "
            + " y ".join(razones)
            + "."
        )
    elif cumple_canton and cumple_parroquia and cumple_ingreso:
        if evaluar_otras and tiene_otras_fuentes and otras_fuentes.lower() not in (
            "bono de desarrollo humano",
        ):
            resultado = "Requiere revisión adicional"
            codigo = "revision_adicional"
            explicacion = (
                f"Cumple con residencia en {canton_req} ({parroquia_user}) e ingresos base <= ${sbu:.2f}, "
                f"pero declaró otras fuentes de ingresos ({otras_fuentes}) que requieren verificación humana."
            )
        else:
            resultado = "Preevaluación favorable"
            codigo = "favorable"
            explicacion = (
                f"Cumple preliminarmente con los criterios configurados: reside en {canton_req}, "
                f"parroquia {parroquia_user}, y sus ingresos mensuales (${ingresos:.2f}) son iguales o "
                f"menores al límite de dos Salarios Básicos Unificados (${sbu:.2f})."
            )
    else:
        resultado = "Requiere revisión adicional"
        codigo = "revision_adicional"
        motivos = []
        if cumple_canton and not cumple_parroquia:
            motivos.append(
                f"reside en {canton_req} pero fuera de las parroquias priorizadas ({', '.join(parroquias_req)})"
            )
        if en_margen_revision:
            motivos.append(
                f"los ingresos (${ingresos:.2f}) exceden levemente el límite de 2 SBU (${sbu:.2f}) y cuentan con {dependientes} dependiente(s)"
            )
        explicacion = (
            "Su caso pasa a verificación por parte del equipo del consultorio porque "
            + (" y ".join(motivos) if motivos else "presenta condiciones mixtas")
            + "."
        )

    return {
        "resultado": resultado,
        "codigo": codigo,
        "explicacion": explicacion,
        "criterios_evaluados": criterios_evaluados,
        "parametros_aplicados": {
            "canton_requerido": canton_req,
            "parroquias_priorizadas": parroquias_req,
            "salario_basico_unificado": sbu,
            "margen_revision_adicional": margen,
        },
        "nota_simulacion": reglas.get(
            "nota_simulacion", Config.DEFAULT_PREEVALUATION_RULES["nota_simulacion"]
        ),
        "aviso_admision_humana": (
            "IMPORTANTE: Esta preevaluación es únicamente referencial y NO garantiza la admisión. "
            "La admisión definitiva depende exclusivamente de la revisión humana del Consultorio Jurídico Gratuito UEES."
        ),
    }


def generar_checklist(conn, materia_id: int, respuestas: dict | None = None) -> dict:
    """
    Genera el checklist personalizado diferenciando documentos:
      - general
      - condicional
      - revision_juridica
    """
    respuestas = respuestas or {}
    materia = conn.execute(
        "SELECT id, codigo, nombre, es_competencia_familia FROM materias_juridicas WHERE id = ?",
        (materia_id,),
    ).fetchone()
    if not materia:
        return {"generales": [], "condicionales": [], "revision_juridica": [], "todos": []}

    rows = conn.execute(
        """
        SELECT id, nombre, descripcion, categoria, condicion_pregunta_clave, condicion_valor_esperado, orden
        FROM requisitos_documentales
        WHERE materia_id = ? AND activo = 1
        ORDER BY orden ASC, id ASC
        """,
        (materia_id,),
    ).fetchall()

    generales = []
    condicionales = []
    revision_juridica = []

    for r in rows:
        clave = (r["condicion_pregunta_clave"] or "").strip()
        esperado = (r["condicion_valor_esperado"] or "").strip()

        aplica = True
        if clave:
            valor_usuario = str(respuestas.get(clave, "")).strip().lower()
            opciones_validas = [v.strip().lower() for v in esperado.split(",") if v.strip()]
            aplica = valor_usuario in opciones_validas if opciones_validas else bool(valor_usuario)

        if not aplica:
            continue

        item = {
            "id": r["id"],
            "nombre": r["nombre"],
            "descripcion": r["descripcion"] or "",
            "categoria": r["categoria"],
            "condicion_pregunta_clave": clave or None,
            "condicion_valor_esperado": esperado or None,
        }

        if r["categoria"] == "general":
            generales.append(item)
        elif r["categoria"] == "condicional":
            condicionales.append(item)
        else:
            revision_juridica.append(item)

    return {
        "materia": dict(materia),
        "generales": generales,
        "condicionales": condicionales,
        "revision_juridica": revision_juridica,
        "todos": generales + condicionales + revision_juridica,
    }
