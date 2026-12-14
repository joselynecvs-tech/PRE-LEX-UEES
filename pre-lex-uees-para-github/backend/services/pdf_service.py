from datetime import datetime
from io import BytesIO
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

WINE = colors.HexColor("#6B122B")
WINE_LIGHT = colors.HexColor("#FBF5F7")
BORDER_GRAY = colors.HexColor("#D6D3D1")
TEXT_DARK = colors.HexColor("#1C1917")
TEXT_MUTED = colors.HexColor("#57534E")


def _estilos():
    base = getSampleStyleSheet()
    return {
        "h1": ParagraphStyle(
            "UeesH1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=15,
            textColor=colors.white,
            leading=18,
        ),
        "sub_white": ParagraphStyle(
            "UeesSubWhite",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            textColor=colors.HexColor("#FDE8EE"),
            leading=12,
        ),
        "section": ParagraphStyle(
            "UeesSection",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=WINE,
            spaceBefore=8,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "UeesBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            textColor=TEXT_DARK,
            leading=12,
        ),
        "small": ParagraphStyle(
            "UeesSmall",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=TEXT_MUTED,
            leading=10,
        ),
        "bold": ParagraphStyle(
            "UeesBold",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=TEXT_DARK,
            leading=12,
        ),
    }


def _header_banner(titulo: str, subtitulo: str, logo_path: str | None, st: dict):
    logo_cell = ""
    if logo_path and Path(logo_path).exists():
        logo_cell = Image(logo_path, width=2.0 * cm, height=2.0 * cm)
    else:
        logo_cell = Paragraph("<b>UEES</b>", st["h1"])

    text_cell = [
        Paragraph(titulo, st["h1"]),
        Spacer(1, 3),
        Paragraph(subtitulo, st["sub_white"]),
    ]
    tbl = Table([[logo_cell, text_cell]], colWidths=[2.5 * cm, 15.0 * cm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WINE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return tbl


def generar_ficha_admision_pdf(detalle: dict, logo_path: str | None = None) -> bytes:
    """Genera la Ficha Digital de Admisión en PDF con todos los datos del expediente."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.7 * cm,
        rightMargin=1.7 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
    )
    st = _estilos()
    story = []

    sol = detalle["solicitud"]
    usr = detalle["usuario"]
    ev = detalle["evaluacion"]
    mat = detalle["materia"]
    docs = detalle.get("documentos", [])
    checklist = detalle.get("checklist", {})
    cita = detalle.get("cita")

    story.append(
        _header_banner(
            "PRE-LEX UEES · FICHA DIGITAL DE ADMISIÓN",
            "Consultorio Jurídico Gratuito de la Universidad de Especialidades Espíritu Santo (Guayaquil, Ecuador)",
            logo_path,
            st,
        )
    )
    story.append(Spacer(1, 8))

    # Resumen principal
    meta_rows = [
        [
            Paragraph("<b>Número de Solicitud:</b>", st["body"]),
            Paragraph(f"<b>{sol['numero_solicitud']}</b>", st["bold"]),
            Paragraph("<b>Estado Actual:</b>", st["body"]),
            Paragraph(f"<b>{sol['estado']}</b>", st["bold"]),
        ],
        [
            Paragraph("<b>Código de Verificación:</b>", st["body"]),
            Paragraph(sol["codigo_verificacion"], st["body"]),
            Paragraph("<b>Fecha de Emisión:</b>", st["body"]),
            Paragraph(datetime.now().strftime("%d/%m/%Y %H:%M"), st["body"]),
        ],
    ]
    meta_tbl = Table(meta_rows, colWidths=[3.8 * cm, 4.9 * cm, 3.6 * cm, 5.2 * cm])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WINE_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.75, WINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(meta_tbl)
    story.append(Spacer(1, 6))

    # 1. Datos personales
    story.append(Paragraph("1. DATOS PERSONALES DEL SOLICITANTE", st["section"]))
    pers_rows = [
        [
            Paragraph("<b>Nombres y Apellidos:</b>", st["body"]),
            Paragraph(usr["nombres_apellidos"], st["body"]),
            Paragraph("<b>Cédula:</b>", st["body"]),
            Paragraph(usr["cedula"], st["body"]),
        ],
        [
            Paragraph("<b>Edad:</b>", st["body"]),
            Paragraph(f"{usr['edad']} años", st["body"]),
            Paragraph("<b>Teléfono:</b>", st["body"]),
            Paragraph(usr["telefono"], st["body"]),
        ],
        [
            Paragraph("<b>Cantón / Parroquia:</b>", st["body"]),
            Paragraph(f"{usr['canton']} / {usr['parroquia']}", st["body"]),
            Paragraph("<b>Dirección:</b>", st["body"]),
            Paragraph(usr["direccion"], st["body"]),
        ],
    ]
    pers_tbl = Table(pers_rows, colWidths=[3.7 * cm, 5.1 * cm, 2.7 * cm, 6.0 * cm])
    pers_tbl.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(pers_tbl)

    # 2. Información Socioeconómica y Preevaluación
    story.append(Paragraph("2. EVALUACIÓN SOCIOECONÓMICA PRELIMINAR", st["section"]))
    socio_rows = [
        [
            Paragraph("<b>Situación Laboral:</b>", st["body"]),
            Paragraph(ev["situacion_laboral"], st["body"]),
            Paragraph("<b>Actividad:</b>", st["body"]),
            Paragraph(ev["tipo_actividad_laboral"], st["body"]),
        ],
        [
            Paragraph("<b>Ingresos Mensuales:</b>", st["body"]),
            Paragraph(f"${float(ev['ingresos_mensuales']):.2f} USD", st["body"]),
            Paragraph("<b>Afiliación IESS:</b>", st["body"]),
            Paragraph(ev["afiliacion_iess"], st["body"]),
        ],
        [
            Paragraph("<b>Otras Fuentes:</b>", st["body"]),
            Paragraph(ev["otras_fuentes_ingresos"], st["body"]),
            Paragraph("<b>Dependientes:</b>", st["body"]),
            Paragraph(str(ev["numero_dependientes"]), st["body"]),
        ],
        [
            Paragraph("<b>Resultado Preevaluación:</b>", st["body"]),
            Paragraph(f"<b>{ev['resultado']}</b>", st["bold"]),
            Paragraph("<b>Observaciones:</b>", st["body"]),
            Paragraph(ev.get("observaciones_economicas") or "Ninguna", st["body"]),
        ],
    ]
    socio_tbl = Table(socio_rows, colWidths=[3.7 * cm, 5.1 * cm, 3.2 * cm, 5.5 * cm])
    socio_tbl.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(socio_tbl)
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            "<i>Nota: La preevaluación es referencial y NO garantiza la admisión definitiva, la cual depende de la revisión humana del Consultorio Jurídico.</i>",
            st["small"],
        )
    )

    # 3. Materia Jurídica y Checklist
    story.append(Paragraph("3. MATERIA JURÍDICA Y CHECKLIST DE REQUISITOS", st["section"]))
    story.append(
        Paragraph(
            f"<b>Causa / Materia Jurídica:</b> {mat['nombre']}",
            st["body"],
        )
    )
    story.append(Spacer(1, 4))

    req_rows = [[
        Paragraph("<b>Requisito Documental</b>", st["bold"]),
        Paragraph("<b>Clasificación</b>", st["bold"]),
        Paragraph("<b>Detalle</b>", st["bold"]),
    ]]
    cat_labels = {
        "general": "Documento General",
        "condicional": "Documento Condicional",
        "revision_juridica": "Requiere Revisión Jurídica",
    }
    todos_reqs = checklist.get("todos") or []
    if todos_reqs:
        for r in todos_reqs:
            req_rows.append(
                [
                    Paragraph(r["nombre"], st["body"]),
                    Paragraph(cat_labels.get(r["categoria"], r["categoria"]), st["body"]),
                    Paragraph(r.get("descripcion") or "-", st["small"]),
                ]
            )
    else:
        req_rows.append([Paragraph("Sin requisitos adicionales generados.", st["body"]), "", ""])

    req_tbl = Table(req_rows, colWidths=[6.8 * cm, 4.2 * cm, 6.5 * cm])
    req_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), WINE_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(req_tbl)

    # 4. Documentos Presentados y Pendientes
    story.append(Paragraph("4. DOCUMENTOS DE RESPALDO PRESENTADOS Y PENDIENTES", st["section"]))
    doc_rows = [[
        Paragraph("<b>Documento</b>", st["bold"]),
        Paragraph("<b>Archivo</b>", st["bold"]),
        Paragraph("<b>Estado de Revisión</b>", st["bold"]),
        Paragraph("<b>Observación</b>", st["bold"]),
    ]]
    pendientes = []
    if docs:
        for d in docs:
            doc_rows.append(
                [
                    Paragraph(d["etiqueta_documento"], st["body"]),
                    Paragraph(d["nombre_original"], st["small"]),
                    Paragraph(f"<b>{d['estado_revision']}</b>", st["body"]),
                    Paragraph(d.get("observacion") or "-", st["small"]),
                ]
            )
            if d["estado_revision"] in ("Ilegible", "Incorrecto"):
                pendientes.append(f"{d['etiqueta_documento']} ({d['estado_revision']})")
    else:
        doc_rows.append([Paragraph("No se adjuntaron documentos digitales.", st["body"]), "-", "-", "-"])

    doc_tbl = Table(doc_rows, colWidths=[4.8 * cm, 4.5 * cm, 3.2 * cm, 5.0 * cm])
    doc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), WINE_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(doc_tbl)

    tipos_cargados = {d["tipo_documento"] for d in docs}
    faltantes_obligatorios = []
    esperados = [
        ("cedula", "Cédula de identidad escaneada"),
        ("planilla_servicios", "Planilla de servicios básicos"),
        ("certificado_iess", "Certificado del IESS"),
        ("carta_recomendacion_1", "Certificado de honorabilidad / Carta #1"),
        ("carta_recomendacion_2", "Certificado de honorabilidad / Carta #2"),
    ]
    for clave_doc, etiq_doc in esperados:
        if clave_doc not in tipos_cargados:
            faltantes_obligatorios.append(f"{etiq_doc} (No adjuntado digitalmente)")

    if ev.get("situacion_laboral") not in (
        "Desempleado",
        "Trabajador del hogar no remunerado",
        "Jubilado / Pensionista",
    ) and "certificacion_laboral" not in tipos_cargados:
        faltantes_obligatorios.append("Certificación laboral o carta del empleador (Obligatorio si trabaja)")

    todos_pendientes = pendientes + faltantes_obligatorios
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            f"<b>Documentos pendientes o por corregir:</b> {', '.join(todos_pendientes) if todos_pendientes else 'Ninguno pendiente en esta etapa.'}",
            st["body"],
        )
    )

    # 5. Cita presencial
    story.append(Paragraph("5. CITA PRESENCIAL Y DISPOSICIÓN FINAL", st["section"]))
    if cita:
        cita_rows = [
            [
                Paragraph("<b>Fecha:</b>", st["body"]),
                Paragraph(cita["fecha"], st["bold"]),
                Paragraph("<b>Hora:</b>", st["body"]),
                Paragraph(cita["hora"], st["bold"]),
            ],
            [
                Paragraph("<b>Lugar:</b>", st["body"]),
                Paragraph(cita["lugar"], st["body"]),
                Paragraph("<b>Estado Cita:</b>", st["body"]),
                Paragraph(cita["estado"], st["body"]),
            ],
            [
                Paragraph("<b>Instrucciones:</b>", st["body"]),
                Paragraph(cita.get("instrucciones") or "Presentarse 15 minutos antes con originales.", st["body"]),
                Paragraph("<b>Observaciones:</b>", st["body"]),
                Paragraph(cita.get("observaciones") or "-", st["body"]),
            ],
        ]
        cita_tbl = Table(cita_rows, colWidths=[3.0 * cm, 6.0 * cm, 3.0 * cm, 5.5 * cm])
        cita_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), WINE_LIGHT),
                    ("BOX", (0, 0), (-1, -1), 0.75, WINE),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(cita_tbl)
    else:
        story.append(
            Paragraph(
                "Aún no se ha programado una cita presencial. Consulte el estado de su solicitud periódicamente con su código de seguimiento.",
                st["body"],
            )
        )

    if sol.get("motivo_rechazo"):
        story.append(Spacer(1, 5))
        story.append(
            Paragraph(
                f"<b>Motivo de rechazo registrado:</b> {sol['motivo_rechazo']}",
                st["body"],
            )
        )

    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "<b>IMPORTANTE PARA SU VISITA:</b> Presente esta Ficha Digital de Admisión (impresa o en su teléfono) el día de la cita acordada, con fines informativos, para acreditar que completó su preevaluación socioeconómica y generación de requisitos.",
            st["small"],
        )
    )

    doc.build(story)
    return buffer.getvalue()


def generar_ficha_derivacion_pdf(datos: dict, institucion_info: dict, logo_path: str | None = None) -> bytes:
    """Genera la Ficha Oficial de Derivación basada en el formato de Consultorios Jurídicos Gratuitos."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.7 * cm,
        rightMargin=1.7 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
    )
    st = _estilos()
    story = []

    story.append(
        _header_banner(
            "CONSULTORIOS JURÍDICOS GRATUITOS · FICHA DE DERIVACIÓN",
            "Red de Consultorios Jurídicos Gratuitos - Sistema de Derivación por Competencia Material",
            logo_path,
            st,
        )
    )
    story.append(Spacer(1, 8))

    fecha_hoy = datetime.now().strftime("%d DE %B DE %Y").upper()
    meses_es = {
        "JANUARY": "ENERO", "FEBRUARY": "FEBRERO", "MARCH": "MARZO", "APRIL": "ABRIL",
        "MAY": "MAYO", "JUNE": "JUNIO", "JULY": "JULIO", "AUGUST": "AGOSTO",
        "SEPTEMBER": "SEPTIEMBRE", "OCTOBER": "OCTUBRE", "NOVEMBER": "NOVIEMBRE", "DECEMBER": "DICIEMBRE",
    }
    for en, es in meses_es.items():
        fecha_hoy = fecha_hoy.replace(en, es)

    cabecera = [
        [Paragraph("<b>Institución a la que deriva:</b>", st["body"]), Paragraph(datos.get("institucion_receptora") or institucion_info.get("institucion_receptora", ""), st["body"])],
        [Paragraph("<b>Consultorio Jurídico Gratuito que deriva:</b>", st["body"]), Paragraph(institucion_info.get("consultorio_deriva", ""), st["body"])],
        [Paragraph("<b>Nombre del Coordinador que deriva:</b>", st["body"]), Paragraph(institucion_info.get("coordinador_deriva", ""), st["body"])],
        [Paragraph("<b>Ciudad y fecha:</b>", st["body"]), Paragraph(f"{institucion_info.get('ciudad', 'GUAYAQUIL')}, {fecha_hoy}", st["body"])],
    ]
    cab_tbl = Table(cabecera, colWidths=[6.2 * cm, 11.3 * cm])
    cab_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), WINE_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.75, WINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(cab_tbl)

    story.append(Paragraph("DATOS GENERALES DEL USUARIO", st["section"]))
    nivel = datos.get("nivel_instruccion", "No especificado")
    usr_rows = [
        [Paragraph("<b>Nombres y Apellidos:</b>", st["body"]), Paragraph(datos.get("nombres_apellidos", ""), st["body"]), Paragraph("<b>Cédula / Pasaporte:</b>", st["body"]), Paragraph(datos.get("cedula", ""), st["body"])],
        [Paragraph("<b>Género:</b>", st["body"]), Paragraph(datos.get("genero", ""), st["body"]), Paragraph("<b>Teléfonos:</b>", st["body"]), Paragraph(datos.get("telefono", ""), st["body"])],
        [Paragraph("<b>Dirección:</b>", st["body"]), Paragraph(datos.get("direccion", ""), st["body"]), Paragraph("<b>País de Origen:</b>", st["body"]), Paragraph(datos.get("pais_origen", "ECUADOR"), st["body"])],
        [Paragraph("<b>Nivel de Instrucción:</b>", st["body"]), Paragraph(nivel, st["body"]), Paragraph("<b>Materia Solicitada:</b>", st["body"]), Paragraph(f"<b>{datos.get('materia_nombre', '')}</b>", st["bold"])],
    ]
    usr_tbl = Table(usr_rows, colWidths=[3.8 * cm, 5.2 * cm, 3.6 * cm, 4.9 * cm])
    usr_tbl.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(usr_tbl)

    story.append(Paragraph("MATERIA Y SUBMATERIA IDENTIFICADA", st["section"]))
    story.append(
        Paragraph(
            f"[ X ] <b>{datos.get('materia_nombre', 'Materia no perteneciente a Familia')}</b> — Submateria / Detalle: {datos.get('submateria', 'General')}",
            st["body"],
        )
    )

    story.append(Paragraph("GENERALIDADES Y MOTIVOS DE LA DERIVACIÓN", st["section"]))
    motivo = datos.get("motivo_derivacion") or (
        f"El Consultorio Jurídico Gratuito UEES no es competente para patrocinar la materia solicitada "
        f"({datos.get('materia_nombre', 'Otra materia')}), dado que su ámbito autorizado corresponde "
        f"exclusivamente a materias de Familia, Mujer, Niñez y Adolescencia."
    )
    mot_tbl = Table([[Paragraph(motivo, st["body"])]], colWidths=[17.5 * cm])
    mot_tbl.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(mot_tbl)
    story.append(Spacer(1, 28))

    firma_tbl = Table(
        [[Paragraph("________________________________________<br/><b>Firma del responsable / Coordinación</b>", st["small"])]],
        colWidths=[17.5 * cm],
    )
    firma_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(firma_tbl)

    doc.build(story)
    return buffer.getvalue()
