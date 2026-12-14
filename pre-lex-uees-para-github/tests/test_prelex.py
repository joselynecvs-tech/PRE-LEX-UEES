import io
import json
from reportlab.pdfgen import canvas
from backend import create_app


def make_pdf_bytes(text: str = "Documento PDF de prueba") -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.save()
    return buf.getvalue()


def valid_socio_payload(**overrides):
    base = {
        "nombres_apellidos": "Ana Sofía Merchán Lindao",
        "cedula": "0912345675",
        "edad": 29,
        "canton": "Guayaquil",
        "direccion": "Av. Francisco de Orellana Km 5",
        "parroquia": "Tarqui",
        "telefono": "0998765432",
        "situacion_laboral": "Subempleado",
        "tipo_actividad_laboral": "Ventas ambulantes",
        "ingresos_mensuales": 420.0,
        "afiliacion_iess": "No",
        "otras_fuentes_ingresos": "Ninguna",
        "numero_dependientes": 2,
        "observaciones_economicas": "Madre soltera con dos hijos.",
        "acepta_privacidad": True,
    }
    base.update(overrides)
    return base


def test_preevaluacion_tres_resultados(client):
    # 1. Favorable (Guayaquil, Tarqui, <= 970 = 2 SBU)
    r1 = client.post("/api/public/preevaluar", json=valid_socio_payload(ingresos_mensuales=950.0))
    assert r1.status_code == 200
    assert r1.get_json()["preevaluacion"]["resultado"] == "Preevaluación favorable"

    # 2. Requiere revisión adicional (Guayaquil, otra parroquia)
    r2 = client.post(
        "/api/public/preevaluar",
        json=valid_socio_payload(parroquia="Letamendi", ingresos_mensuales=600),
    )
    assert r2.status_code == 200
    assert r2.get_json()["preevaluacion"]["resultado"] == "Requiere revisión adicional"

    # 3. No cumple preliminarmente (ingresos > límite 2 SBU + margen o fuera de Guayaquil)
    r3 = client.post(
        "/api/public/preevaluar",
        json=valid_socio_payload(canton="Durán", ingresos_mensuales=1250),
    )
    assert r3.status_code == 200
    assert (
        r3.get_json()["preevaluacion"]["resultado"]
        == "No cumple preliminarmente los criterios configurados"
    )


def test_validacion_pdf_y_extensiones(client):
    bad = client.post(
        "/api/public/documentos/staging",
        data={
            "tipo_documento": "cedula",
            "archivo": (io.BytesIO(b"no soy pdf"), "archivo.txt"),
        },
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400

    fake_pdf = client.post(
        "/api/public/documentos/staging",
        data={
            "tipo_documento": "cedula",
            "archivo": (io.BytesIO(b"texto falso"), "falso.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert fake_pdf.status_code == 400


def test_checklist_diferente_por_materia_y_respuestas(client):
    cfg = client.get("/api/public/config").get_json()
    materias = {m["codigo"]: m["id"] for m in cfg["materias"]}

    chk_div_hijos = client.post(
        "/api/public/checklist",
        json={
            "materia_id": materias["divorcio_mutuo"],
            "respuestas_condicionales": {
                "existen_hijos_menores": "Sí",
                "adquirieron_bienes": "Sí",
                "alimentos_fijados": "No",
            },
        },
    ).get_json()["checklist"]

    chk_alimentos = client.post(
        "/api/public/checklist",
        json={
            "materia_id": materias["alimentos"],
            "respuestas_condicionales": {
                "conoce_domicilio": "No",
                "tiene_info_demandado": "Sí",
            },
        },
    ).get_json()["checklist"]

    nombres_div = {i["nombre"] for i in chk_div_hijos["todos"]}
    nombres_alim = {i["nombre"] for i in chk_alimentos["todos"]}
    assert nombres_div != nombres_alim
    assert len(chk_div_hijos["generales"]) > 0
    assert len(chk_div_hijos["condicionales"]) > 0
    assert len(chk_alimentos["revision_juridica"]) > 0


def test_flujo_completo_solicitud_admin_pdf_persistencia_y_privacidad(tmp_path):
    db_file = tmp_path / "persist.db"
    upload_dir = tmp_path / "uploads"
    app1 = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(db_file),
            "UPLOAD_FOLDER": str(upload_dir),
            "SECRET_KEY": "persist-secret",
        }
    )
    c1 = app1.test_client()

    # Subir los 6 PDFs (sin rol de pagos; certificación laboral obligatoria para quien trabaja)
    tokens = []
    for tipo in (
        "cedula",
        "planilla_servicios",
        "certificacion_laboral",
        "certificado_iess",
        "carta_recomendacion_1",
        "carta_recomendacion_2",
    ):
        up = c1.post(
            "/api/public/documentos/staging",
            data={
                "tipo_documento": tipo,
                "archivo": (io.BytesIO(make_pdf_bytes(f"PDF {tipo}")), f"{tipo}.pdf"),
            },
            content_type="multipart/form-data",
        )
        assert up.status_code == 200
        tokens.append(up.get_json()["file_token"])

    cfg = c1.get("/api/public/config").get_json()
    alimentos_id = next(m["id"] for m in cfg["materias"] if m["codigo"] == "alimentos")

    # Validar que si falta algún documento obligatorio no permite enviar
    res_incompleto = c1.post(
        "/api/public/solicitudes",
        json=valid_socio_payload(
            cedula="0923456784",
            materia_id=alimentos_id,
            staged_files=tokens[:3],
        ),
    )
    assert res_incompleto.status_code == 400

    payload = valid_socio_payload(
        cedula="0923456784",
        materia_id=alimentos_id,
        respuestas_condicionales={"conoce_domicilio": "Sí"},
        staged_files=tokens,
    )
    res_crear = c1.post("/api/public/solicitudes", json=payload)
    assert res_crear.status_code == 201
    creada = res_crear.get_json()
    numero = creada["numero_solicitud"]
    verif = creada["codigo_verificacion"]
    sol_id = creada["detalle"]["solicitud"]["id"]
    doc_id = creada["detalle"]["documentos"][0]["id"]

    # Privacidad: otro usuario sin token o con token ajeno NO puede ver documentos privados
    unauth = c1.get(f"/api/public/solicitudes/{numero}/documentos/{doc_id}")
    assert unauth.status_code == 403

    otro_consulta = c1.post(
        "/api/public/consulta",
        json={"numero_solicitud": "PRELEX-2026-0001", "verificacion": "UEES26"},
    ).get_json()
    token_ajeno = otro_consulta["access_token"]
    cross = c1.get(
        f"/api/public/solicitudes/{numero}/documentos/{doc_id}?token={token_ajeno}"
    )
    assert cross.status_code == 403

    # Admin login
    login = c1.post("/api/admin/login", json={"username": "admin", "password": "Admin123!"})
    assert login.status_code == 200
    admin_tok = login.get_json()["token"]
    headers = {"Authorization": f"Bearer {admin_tok}"}

    # Admin revisa documento y actualiza estado + cita
    rev_doc = c1.patch(
        f"/api/admin/documentos/{doc_id}",
        json={"estado_revision": "Aprobado", "observacion": "Documento claro y completo"},
        headers=headers,
    )
    assert rev_doc.status_code == 200

    adm = c1.patch(
        f"/api/admin/solicitudes/{sol_id}/admision",
        json={"estado": "Aprobada", "observaciones_solicitante": "Aprobado para patrocinio."},
        headers=headers,
    )
    assert adm.status_code == 200

    cita = c1.post(
        f"/api/admin/solicitudes/{sol_id}/cita",
        json={"fecha": "2026-12-22", "hora": "10:00", "instrucciones": "Traer originales."},
        headers=headers,
    )
    assert cita.status_code == 201

    # Reiniciar la aplicación con la misma BD para probar persistencia
    app2 = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(db_file),
            "UPLOAD_FOLDER": str(upload_dir),
            "SECRET_KEY": "persist-secret",
        }
    )
    c2 = app2.test_client()

    consulta = c2.post(
        "/api/public/consulta",
        json={"numero_solicitud": numero, "verificacion": verif},
    )
    assert consulta.status_code == 200
    datos_consulta = consulta.get_json()
    assert datos_consulta["detalle"]["solicitud"]["estado"] == "Cita programada"
    assert datos_consulta["detalle"]["cita"]["fecha"] == "2026-12-22"

    # Descargar Ficha Digital en PDF
    pdf_resp = c2.get(
        f"/api/public/solicitudes/{numero}/ficha-pdf?token={datos_consulta['access_token']}"
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.mimetype == "application/pdf"
    assert pdf_resp.data[:5] == b"%PDF-"


def test_materia_no_competente_y_recomendacion_guayaquil(client):
    cfg = client.get("/api/public/config").get_json()
    violencia_id = next(
        m["id"] for m in cfg["materias"] if m["codigo"] == "violencia_intrafamiliar"
    )

    tokens = []
    for tipo in (
        "cedula",
        "planilla_servicios",
        "certificacion_laboral",
        "certificado_iess",
        "carta_recomendacion_1",
        "carta_recomendacion_2",
    ):
        up = client.post(
            "/api/public/documentos/staging",
            data={
                "tipo_documento": tipo,
                "archivo": (io.BytesIO(make_pdf_bytes("PDF")), f"{tipo}.pdf"),
            },
            content_type="multipart/form-data",
        )
        tokens.append(up.get_json()["file_token"])

    # No permite continuar en el Consultorio con materia incompatible
    res = client.post(
        "/api/public/solicitudes",
        json=valid_socio_payload(materia_id=violencia_id, staged_files=tokens),
    )
    assert res.status_code == 400
    assert "recomendacion" in res.get_json()

    # Recomienda consultorios en Guayaquil (ej. ECOTEC para Violencia Intrafamiliar)
    rec = client.post(
        "/api/public/recomendar-consultorios",
        json={"materia_id": violencia_id},
    )
    assert rec.status_code == 200
    data = rec.get_json()
    nombres = [c["nombre"] for c in data["consultorios"]]
    assert any("ECOTEC" in n for n in nombres)


def test_spa_y_admin_dashboard_y_config(client):
    home = client.get("/")
    assert home.status_code == 200
    assert b"PRE-LEX UEES" in home.data

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    login = client.post("/api/admin/login", json={"username": "admin", "password": "Admin123!"})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.get_json()['token']}"}

    dash = client.get("/api/admin/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.get_json()["metricas"]["total"] >= 3

    upd = client.put(
        "/api/admin/configuracion/reglas",
        json={
            "preevaluacion_socioeconomica": {
                "canton_requerido": "Guayaquil",
                "parroquias_priorizadas": ["Tarqui", "Ximena"],
                "salario_basico_unificado": 500,
                "margen_revision_adicional": 80,
                "evaluar_otras_fuentes_revision": True,
                "nota_simulacion": "Prueba actualizada",
            }
        },
        headers=headers,
    )
    assert upd.status_code == 200

    # Verificar que $495 ahora es favorable tras modificar la regla en admin
    preeval = client.post(
        "/api/public/preevaluar",
        json=valid_socio_payload(ingresos_mensuales=495.0),
    )
    assert preeval.status_code == 200
    assert preeval.get_json()["preevaluacion"]["resultado"] == "Preevaluación favorable"

