# PRE-LEX UEES · Sistema de Preevaluación Socioeconómica y Documental

MVP funcional desarrollado para simular el proceso de **preevaluación socioeconómica, triaje jurídico, carga documental y admisión preliminar** del **Consultorio Jurídico Gratuito de la Universidad de Especialidades Espíritu Santo (UEES)** en Guayaquil, Ecuador.

> **Aviso Académico:** Esta aplicación es un simulador con fines académicos. Los parámetros socioeconómicos, credenciales de demostración y expedientes iniciales son ficticios y modificables desde el panel administrativo. La preevaluación preliminar **no garantiza la admisión definitiva**, la cual depende exclusivamente de la revisión humana del consultorio.

---

## Arquitectura y Estructura del Proyecto

- **Frontend:** React 18 + Vite + Tailwind CSS (`frontend/`) con diseño responsive mobile-first en paleta institucional **Vino y Blanco** e integración del logo oficial UEES.
- **Backend:** Python 3.12 + Flask (`backend/`, `app.py`) con API REST, autenticación administrativa firmada, validación estricta de PDFs (extensión, tamaño, cabecera `%PDF-` y legibilidad con `pypdf`), motor de reglas configurable y generación de PDFs con **ReportLab**.
- **Base de Datos:** SQLite (`backend/data/prelex_uees.db`) con 12 tablas relacionadas (`usuarios`, `solicitudes`, `evaluaciones`, `documentos`, `materias_juridicas`, `preguntas_condicionales`, `requisitos_documentales`, `citas`, `administradores`, `historial_cambios`, `configuracion_reglas`, `estados_solicitud`).
- **Almacenamiento privado:** Los archivos PDF subidos se guardan con nombres aleatorios seguros en `backend/private_uploads/` fuera de rutas estáticas públicas.

```text
pre-lex-uees/
├── app.py                   # Punto de entrada Flask / Gunicorn (Railway)
├── requirements.txt         # Dependencias Python
├── railway.json             # Configuración de despliegue Railway
├── nixpacks.toml            # Build de Python + React (Node 20) en Railway
├── Procfile                 # Comando web de producción
├── backend/
│   ├── __init__.py          # App factory y servido del build React
│   ├── config.py            # Configuración y reglas iniciales
│   ├── database.py          # Esquema SQLite y carga inicial ficticia
│   ├── models/
│   │   ├── validators.py    # Validación cédula EC, teléfono y PDFs
│   │   └── rules_engine.py  # Motor de preevaluación y checklist
│   ├── routes/
│   │   ├── public_routes.py # API pública, carga PDF, consulta y derivación
│   │   └── admin_routes.py  # API administrativa protegida
│   ├── services/
│   │   ├── auth_service.py  # Hash PBKDF2-SHA256 y tokens firmados
│   │   └── pdf_service.py   # Ficha Digital de Admisión y Ficha de Derivación PDF
│   ├── private_uploads/     # Documentos PDF privados
│   └── data/                # Base de datos SQLite
├── frontend/                # Aplicación React + Tailwind
└── tests/                   # Pruebas automatizadas con pytest
```

---

## Instalación y Ejecución Local

### 1. Instalar dependencias de Python (Backend)

Con Python 3.12 (`uv` o `python`):

```bash
cd pre-lex-uees
uv venv .venv
# En Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Instalar dependencias Python:
uv pip install -r requirements.txt
```

*(Alternativa clásica con `python -m venv .venv && pip install -r requirements.txt`)*

### 2. Compilar el Frontend React (o correr Vite en desarrollo)

```bash
cd frontend
npm install
npm run build
cd ..
```

### 3. Iniciar el Servidor Unificado (React + Flask API)

```bash
python app.py
```

Abre en tu navegador:
- **Dirección local:** `http://127.0.0.1:5000` (o `http://localhost:5000`)

### Credenciales Administrativas de Demostración

- **Ruta en la web:** Pestaña **Panel Administrativo**
- **Usuario:** `admin`
- **Contraseña:** `Admin123!`

> *(Uso exclusivo para la simulación).*

### Casos de Prueba Precargados (Consulta de Estado)

- `PRELEX-2026-0001` / Código: `UEES26` (Estado: *Cita programada*)
- `PRELEX-2026-0002` / Código: `LEX482` (Estado: *Documentación incompleta* — permite probar reemplazo de PDF)
- `PRELEX-2026-0003` / Código: `GYE093` (Estado: *En revisión*)

---

## Pruebas Automatizadas (`pytest`)

```bash
pytest -v
```

Verifica: flujo completo de solicitud, los 3 resultados de preevaluación (Guayaquil, Tarqui/Ximena, SBU `$482`), validación estricta de PDFs, checklists diferenciados por materia, derivación en PDF para materias ajenas a Familia, autenticación administrativa, revisión documental, citas, persistencia al reiniciar la app, generación de Ficha PDF y control de privacidad entre solicitantes.

---

## Reiniciar la Base de Datos de Pruebas

1. **Desde el Panel Administrativo:** Ingresa a **Configuración → Gestión y Eliminación de Datos de Demostración** y haz clic en **"Reiniciar Base de Datos Demo"**.
2. **Desde la terminal:** Detén el servidor, elimina `backend/data/prelex_uees.db` (y los archivos en `backend/private_uploads/` excepto `.gitkeep`) y vuelve a iniciar `python app.py`.

---

## Despliegue en Railway

El proyecto incluye `railway.json`, `nixpacks.toml` y `Procfile` listos para Railway:

1. Sube la carpeta `pre-lex-uees` a un repositorio en GitHub.
2. En **Railway**, selecciona **New Project → Deploy from GitHub repo** (si `pre-lex-uees` está en una subcarpeta, configura **Root Directory** como `pre-lex-uees`).
3. Define la variable de entorno `SECRET_KEY` en **Variables**.
4. Railway instalará Python 3.12 + Node 20, compilará React (`npm run build`), iniciará Gunicorn en `$PORT` y verificará `/api/health`.
5. Genera el dominio público en **Settings → Networking → Generate Domain**.
