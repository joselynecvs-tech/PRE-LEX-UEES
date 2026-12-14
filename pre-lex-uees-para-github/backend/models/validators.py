import os
import re
import unicodedata
import uuid
from io import BytesIO
from pypdf import PdfReader


def validar_cedula_ecuatoriana(cedula: str) -> tuple[bool, str]:
    """Valida una cédula de identidad ecuatoriana de 10 dígitos (algoritmo módulo 10)."""
    if not cedula or not isinstance(cedula, str):
        return False, "El número de cédula es obligatorio."
    limpia = cedula.strip()
    if not re.fullmatch(r"\d{10}", limpia):
        return False, "La cédula debe tener exactamente 10 dígitos numéricos."

    provincia = int(limpia[:2])
    tercer_digito = int(limpia[2])
    if not ((1 <= provincia <= 24) or provincia == 30):
        return False, "Los dos primeros dígitos de la cédula no corresponden a una provincia válida."
    if tercer_digito >= 6:
        return False, "El tercer dígito de la cédula no es válido para persona natural."

    coeficientes = [2, 1, 2, 1, 2, 1, 2, 1, 2]
    suma = 0
    for i in range(9):
        val = int(limpia[i]) * coeficientes[i]
        if val >= 10:
            val -= 9
        suma += val

    digito_verificador = (10 - (suma % 10)) % 10
    if digito_verificador != int(limpia[9]):
        return False, "El dígito verificador de la cédula ecuatoriana no coincide."

    return True, limpia


def validar_telefono_ecuador(telefono: str) -> tuple[bool, str]:
    """Valida formato de teléfono móvil (09XXXXXXXX) o convencional ecuatoriano (7 a 10 dígitos)."""
    if not telefono or not isinstance(telefono, str):
        return False, "El número de teléfono es obligatorio."
    limpio = re.sub(r"[\s\-()]+", "", telefono.strip())
    if not re.fullmatch(r"(?:\+593|0)?\d{8,10}", limpio):
        return False, "Ingrese un número telefónico válido de Ecuador (ej. 0991234567 o 042123456)."
    if len(limpio) < 9 or len(limpio) > 13:
        return False, "Longitud de número telefónico inválida."
    return True, limpio


def sanitizar_nombre_archivo(nombre: str) -> str:
    """Genera un nombre de archivo seguro sin caracteres peligrosos ni traversal."""
    base = os.path.basename(nombre or "documento.pdf")
    normalizado = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode("ascii")
    limpio = re.sub(r"[^A-Za-z0-9._-]", "_", normalizado)
    if not limpio.lower().endswith(".pdf"):
        limpio = f"{limpio}.pdf"
    return limpio[:100]


def generar_nombre_almacenamiento(tipo_documento: str) -> str:
    """Genera un identificador único seguro para guardar el PDF en almacenamiento privado."""
    prefijo = re.sub(r"[^a-z0-9_]", "", (tipo_documento or "doc").lower())[:25] or "doc"
    return f"{prefijo}_{uuid.uuid4().hex}.pdf"


def validar_pdf_archivo(
    filename: str, content_bytes: bytes, max_bytes: int
) -> tuple[bool, str, dict]:
    """Valida extensión .pdf, tamaño, firma %PDF- y legibilidad básica con pypdf."""
    if not filename or not filename.lower().endswith(".pdf"):
        return False, "Solo se permiten archivos con extensión .pdf.", {}

    if not content_bytes:
        return False, "El archivo PDF está vacío.", {}

    size = len(content_bytes)
    if size > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        return False, f"El archivo supera el tamaño máximo permitido ({max_mb:.1f} MB).", {}

    if not content_bytes[:8].lstrip().startswith(b"%PDF-"):
        return False, "El contenido del archivo no corresponde a un documento PDF válido.", {}

    paginas = 0
    legible = False
    detalle_legibilidad = "PDF válido"
    try:
        reader = PdfReader(BytesIO(content_bytes))
        paginas = len(reader.pages)
        legible = paginas > 0
        if not legible:
            detalle_legibilidad = "El PDF no contiene páginas legibles."
            return False, detalle_legibilidad, {}
        detalle_legibilidad = f"PDF válido y legible ({paginas} pág.)"
    except Exception:
        return False, "No fue posible leer la estructura del archivo PDF. Verifique que no esté dañado o protegido.", {}

    return True, detalle_legibilidad, {"paginas": paginas, "tamano_bytes": size, "legible": legible}


def validar_datos_socioeconomicos(data: dict) -> tuple[bool, dict, dict]:
    """Valida todos los campos obligatorios y formatos del formulario socioeconómico."""
    errores = {}
    limpio = {}

    nombres = str(data.get("nombres_apellidos", "")).strip()
    if len(nombres) < 5 or not re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s.'-]+", nombres):
        errores["nombres_apellidos"] = "Ingrese sus nombres y apellidos completos (solo letras)."
    else:
        limpio["nombres_apellidos"] = " ".join(nombres.split())

    ok_ced, res_ced = validar_cedula_ecuatoriana(str(data.get("cedula", "")))
    if not ok_ced:
        errores["cedula"] = res_ced
    else:
        limpio["cedula"] = res_ced

    try:
        edad = int(data.get("edad", 0))
        if edad < 18 or edad > 110:
            errores["edad"] = "La edad del solicitante debe estar entre 18 y 110 años."
        else:
            limpio["edad"] = edad
    except (TypeError, ValueError):
        errores["edad"] = "Ingrese una edad numérica válida."

    canton = str(data.get("canton", "")).strip()
    if not canton:
        errores["canton"] = "Seleccione su cantón de residencia."
    else:
        limpio["canton"] = canton

    direccion = str(data.get("direccion", "")).strip()
    if len(direccion) < 6:
        errores["direccion"] = "Ingrese su dirección domiciliaria detallada (mínimo 6 caracteres)."
    else:
        limpio["direccion"] = direccion

    parroquia = str(data.get("parroquia", "")).strip()
    if not parroquia:
        errores["parroquia"] = "Seleccione su sector o parroquia de residencia."
    else:
        limpio["parroquia"] = parroquia

    ok_tel, res_tel = validar_telefono_ecuador(str(data.get("telefono", "")))
    if not ok_tel:
        errores["telefono"] = res_tel
    else:
        limpio["telefono"] = res_tel

    situacion_laboral = str(data.get("situacion_laboral", "")).strip()
    if not situacion_laboral:
        errores["situacion_laboral"] = "Seleccione su situación laboral actual."
    else:
        limpio["situacion_laboral"] = situacion_laboral

    actividad_laboral = str(data.get("tipo_actividad_laboral", "")).strip()
    if len(actividad_laboral) < 3:
        errores["tipo_actividad_laboral"] = "Indique su ocupación o actividad laboral (o 'Ninguna' si no labora)."
    else:
        limpio["tipo_actividad_laboral"] = actividad_laboral

    try:
        ingresos = float(data.get("ingresos_mensuales", -1))
        if ingresos < 0 or ingresos > 100000:
            errores["ingresos_mensuales"] = "Ingrese un monto de ingresos mensuales válido (>= $0)."
        else:
            limpio["ingresos_mensuales"] = round(ingresos, 2)
    except (TypeError, ValueError):
        errores["ingresos_mensuales"] = "Los ingresos mensuales deben ser un número válido."

    afiliacion_iess = str(data.get("afiliacion_iess", "")).strip()
    if not afiliacion_iess:
        errores["afiliacion_iess"] = "Indique si cuenta con afiliación al IESS."
    else:
        limpio["afiliacion_iess"] = afiliacion_iess

    otras_fuentes = str(data.get("otras_fuentes_ingresos", "")).strip()
    if not otras_fuentes:
        errores["otras_fuentes_ingresos"] = "Indique si posee otras fuentes de ingresos (o seleccione Ninguna)."
    else:
        limpio["otras_fuentes_ingresos"] = otras_fuentes

    try:
        dependientes = int(data.get("numero_dependientes", -1))
        if dependientes < 0 or dependientes > 30:
            errores["numero_dependientes"] = "Ingrese un número válido de dependientes económicos (0 o más)."
        else:
            limpio["numero_dependientes"] = dependientes
    except (TypeError, ValueError):
        errores["numero_dependientes"] = "El número de dependientes debe ser un entero."

    observaciones = str(data.get("observaciones_economicas", "")).strip()
    limpio["observaciones_economicas"] = observaciones[:1000]

    acepta_privacidad = data.get("acepta_privacidad")
    if not acepta_privacidad:
        errores["acepta_privacidad"] = "Debe aceptar el aviso de privacidad y consentimiento para continuar."
    else:
        limpio["acepta_privacidad"] = True

    return len(errores) == 0, errores, limpio
