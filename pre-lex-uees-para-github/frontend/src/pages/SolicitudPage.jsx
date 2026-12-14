import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Building2,
  CheckCircle2,
  Clock,
  Compass,
  Download,
  FileCheck2,
  FileWarning,
  HelpCircle,
  Mail,
  MapPin,
  Phone,
  RefreshCw,
  Send,
  ShieldAlert,
  UploadCloud,
} from "lucide-react";
import { api, triggerBlobDownload } from "../api/client";
import StatusBadge from "../components/StatusBadge";
import StepIndicator from "../components/StepIndicator";

const PARROQUIAS_GUAYAQUIL = [
  "Tarqui",
  "Ximena",
  "Febres Cordero",
  "Letamendi",
  "García Moreno",
  "Urdaneta",
  "Sucre",
  "9 de Octubre",
  "Roca",
  "Rocafuerte",
  "Carbo",
  "Bolívar",
  "Ayacucho",
  "Olmedo",
  "Pascuales",
  "Chongón",
  "Posorja",
  "Otra parroquia",
];

const SITUACIONES_NO_TRABAJA = [
  "Desempleado",
  "Trabajador del hogar no remunerado",
  "Jubilado / Pensionista",
];

const DOC_SLOTS = [
  {
    key: "cedula",
    titulo: "Cédula de identidad escaneada",
    requerido: true,
    ayuda: "Copia legible de ambos lados en un archivo PDF.",
  },
  {
    key: "planilla_servicios",
    titulo: "Planilla de servicios básicos (luz, agua o teléfono)",
    requerido: true,
    ayuda: "Si la planilla está a nombre de otra persona, incluya en el PDF una carta firmada que acredite su domicilio allí.",
  },
  {
    key: "certificacion_laboral",
    titulo: "Certificación laboral o carta del empleador",
    requerido: "condicional_trabajo",
    ayuda: "Obligatorio para quien trabaja; opcional si actualmente no trabaja.",
  },
  {
    key: "certificado_iess",
    titulo: "Certificado del IESS",
    requerido: true,
    ayuda: "Historial o certificado del IESS (afiliado, no registra afiliación o cesante) en PDF.",
  },
  {
    key: "carta_recomendacion_1",
    titulo: "Certificado de honorabilidad / Carta de recomendación #1",
    requerido: true,
    ayuda: "Debe incluir firma, número de cédula y teléfono de quien la emite (familiar o amistad).",
  },
  {
    key: "carta_recomendacion_2",
    titulo: "Certificado de honorabilidad / Carta de recomendación #2",
    requerido: true,
    ayuda: "Debe incluir firma, número de cédula y teléfono de quien la emite (familiar o amistad).",
  },
];

const TRIAJE_ARBOL = [
  {
    id: "familia_grupo",
    titulo: "Hijos, pensión de alimentos, visitas, tenencia o divorcio",
    descripcion: "Asuntos familiares, manutención, patria potestad, curador especial o unión de hecho.",
    opciones: [
      {
        texto: "El papá o mamá de mi hijo no me pasa dinero para mantenerlo (demanda de pensión alimenticia)",
        codigo_materia: "alimentos",
      },
      {
        texto: "Me demandaron por pensión de alimentos y recibí una citación judicial",
        codigo_materia: "demandado_alimentos",
      },
      {
        texto: "No me dejan ver a mi hijo o necesito fijar días y horarios de visitas",
        codigo_materia: "regimen_visitas",
      },
      {
        texto: "Quiero solicitar la tenencia de mi hijo o pedir la privación de patria potestad",
        codigo_materia: "tenencia_patria_potestad",
      },
      {
        texto: "Necesito recuperar a mi hijo menor de edad que está retenido con la otra parte",
        codigo_materia: "recuperacion_menor",
      },
      {
        texto: "Nos queremos divorciar (o disolver la unión de hecho) y ambos estamos de acuerdo",
        codigo_materia: "divorcio_mutuo",
      },
      {
        texto: "Me quiero divorciar pero mi pareja no está de acuerdo o existe conflicto",
        codigo_materia: "divorcio_litigioso",
      },
      {
        texto: "Necesito designar un curador especial para representar o proteger a un menor",
        codigo_materia: "curador_especial",
      },
      {
        texto: "Necesito declarar la unión de hecho después del fallecimiento de mi pareja",
        codigo_materia: "union_hecho_postmortem",
      },
      {
        texto: "Queremos realizar una cesión de patria potestad de mutuo acuerdo",
        codigo_materia: "cesion_patria_potestad",
      },
    ],
  },
  {
    id: "violencia_penal",
    titulo: "Violencia intrafamiliar, agresiones, robos o denuncias",
    descripcion: "Violencia en el hogar, boleta de auxilio, delitos o contravenciones.",
    opciones: [
      {
        texto: "Sufro violencia física, psicológica o sexual dentro del hogar",
        codigo_materia: "violencia_intrafamiliar",
      },
      {
        texto: "Me robaron, estafaron o existe un proceso penal / denuncia fiscal",
        codigo_materia: "penal",
      },
    ],
  },
  {
    id: "trabajo_grupo",
    titulo: "Despido del trabajo o falta de pago de sueldos",
    descripcion: "Me botaron sin liquidación, no me pagan décimos o tengo conflicto laboral.",
    opciones: [
      {
        texto: "Me despidieron intempestivamente, no me liquidaron o me deben sueldos",
        codigo_materia: "laboral",
      },
    ],
  },
  {
    id: "arriendo_grupo",
    titulo: "Problemas de alquiler / arriendo de vivienda o local",
    descripcion: "Desalojo, desahucio o incumplimiento de contrato de arriendo.",
    opciones: [
      {
        texto: "Quieren desalojarme, no me devuelven la garantía o el inquilino no paga",
        codigo_materia: "inquilinato",
      },
    ],
  },
  {
    id: "otros_no_familia",
    titulo: "Deudas, contratos, movilidad humana, tierras o trámites públicos",
    descripcion: "Letras de cambio, escrituras, refugio, linderos o reclamos al Estado.",
    opciones: [
      {
        texto: "Deudas, pagarés, contratos civiles, prescripción o herencias",
        codigo_materia: "civil",
      },
      {
        texto: "Refugio, visa, deportación o regularización migratoria",
        codigo_materia: "movilidad_humana",
      },
      {
        texto: "Acción de protección, habeas corpus o garantías constitucionales",
        codigo_materia: "garantias_jurisdiccionales",
      },
      {
        texto: "Trámites o reclamos administrativos ante entidades públicas",
        codigo_materia: "administrativo",
      },
      {
        texto: "Conflictos de terrenos rurales, linderos o servidumbres",
        codigo_materia: "tierras",
      },
    ],
  },
];

const INITIAL_FORM = {
  nombres_apellidos: "",
  cedula: "",
  edad: "",
  canton: "Guayaquil",
  direccion: "",
  parroquia: "Tarqui",
  telefono: "",
  situacion_laboral: "Subempleado / Trabajo ocasional",
  tipo_actividad_laboral: "",
  ingresos_mensuales: "",
  afiliacion_iess: "No",
  otras_fuentes_ingresos: "Ninguna",
  numero_dependientes: "0",
  observaciones_economicas: "",
  acepta_privacidad: false,
};

export default function SolicitudPage({ config, onGoConsulta }) {
  const [step, setStep] = useState(1);
  const [form, setForm] = useState(INITIAL_FORM);
  const [errores, setErrores] = useState({});
  const [globalError, setGlobalError] = useState("");
  const [loading, setLoading] = useState(false);

  // Step 2: Preevaluación
  const [preeval, setPreeval] = useState(null);

  // Step 3: Documentos PDF staged (TODOS obligatorios)
  const [stagedDocs, setStagedDocs] = useState({});
  const [uploadingKey, setUploadingKey] = useState("");

  // Step 4: Materia jurídica, triaje, preguntas, checklist o recomendación CJG Guayaquil
  const [modoTriaje, setModoTriaje] = useState("triaje");
  const [triajeGrupo, setTriajeGrupo] = useState(null);
  const [selectedMateria, setSelectedMateria] = useState(null);
  const [respuestas, setRespuestas] = useState({});
  const [checklist, setChecklist] = useState(null);
  const [recomendacion, setRecomendacion] = useState(null);

  // Step 5: Confirmación
  const [confirmacion, setConfirmacion] = useState(null);

  const materiasFamilia = (config?.materias || []).filter(
    (m) => m.es_competencia_familia === 1
  );
  const materiasNoFamilia = (config?.materias || []).filter(
    (m) => m.es_competencia_familia === 0
  );

  const updateField = (k, v) => {
    setForm((prev) => ({ ...prev, [k]: v }));
    if (errores[k]) {
      setErrores((prev) => {
        const copy = { ...prev };
        delete copy[k];
        return copy;
      });
    }
  };

  const llenarEjemploFicticio = () => {
    setForm({
      nombres_apellidos: "Rosa Angélica Quintero Peñafiel",
      cedula: "0912345675",
      edad: "34",
      canton: "Guayaquil",
      direccion: "Cooperativa Balerio Estacio Bloque 4 Mz 12",
      parroquia: "Tarqui",
      telefono: "0994567890",
      situacion_laboral: "Independiente / Informal",
      tipo_actividad_laboral: "Costura y arreglos de ropa a domicilio",
      ingresos_mensuales: "650",
      afiliacion_iess: "No",
      otras_fuentes_ingresos: "Ninguna",
      numero_dependientes: "2",
      observaciones_economicas:
        "Ingresos inestables; madre cabeza de hogar con dos hijos en edad escolar.",
      acepta_privacidad: true,
    });
    setErrores({});
    setGlobalError("");
  };

  // Paso 1 -> Paso 2 (Validar y Preevaluar en backend)
  const ejecutarPreevaluacion = async (e) => {
    e.preventDefault();
    setLoading(true);
    setGlobalError("");
    setErrores({});
    try {
      const payload = {
        ...form,
        edad: Number(form.edad),
        ingresos_mensuales: Number(form.ingresos_mensuales),
        numero_dependientes: Number(form.numero_dependientes),
      };
      const res = await api.preevaluar(payload);
      setPreeval(res.preevaluacion);
      setStep(2);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      if (err.data?.errores) {
        setErrores(err.data.errores);
        setGlobalError("Revise los campos marcados antes de continuar.");
      } else {
        setGlobalError(err.message);
      }
    } finally {
      setLoading(false);
    }
  };

  // Paso 3: Subir PDF
  const handleFileUpload = async (slotKey, file) => {
    if (!file) return;
    setUploadingKey(slotKey);
    setGlobalError("");
    try {
      const res = await api.uploadStagingPdf(slotKey, file);
      setStagedDocs((prev) => ({ ...prev, [slotKey]: res }));
    } catch (err) {
      setGlobalError(err.message);
    } finally {
      setUploadingKey("");
    }
  };

  const trabaja = !SITUACIONES_NO_TRABAJA.includes(form.situacion_laboral);
  const slotsObligatorios = DOC_SLOTS.filter(
    (s) => s.requerido === true || (s.requerido === "condicional_trabajo" && trabaja)
  );
  const puedeAvanzarDocumentos = slotsObligatorios.every((s) =>
    Boolean(stagedDocs[s.key])
  );
  const totalObligatoriosCargados = slotsObligatorios.filter((s) =>
    Boolean(stagedDocs[s.key])
  ).length;

  // Seleccionar materia (competente o incompatible)
  const seleccionarMateria = (mat) => {
    setSelectedMateria(mat);
    setGlobalError("");
    if (mat.es_competencia_familia) {
      setRecomendacion(null);
      const pregs = config?.preguntas_por_materia?.[String(mat.id)] || [];
      const defaults = {};
      pregs.forEach((p) => {
        if (p.opciones?.length) defaults[p.clave] = p.opciones[0];
      });
      setRespuestas(defaults);
    } else {
      setChecklist(null);
      api
        .recomendarConsultorios(mat.id, mat.codigo, mat.nombre)
        .then(setRecomendacion)
        .catch(() => setRecomendacion(null));
    }
  };

  useEffect(() => {
    if (step === 4 && selectedMateria?.es_competencia_familia) {
      api
        .getChecklist(selectedMateria.id, respuestas)
        .then((res) => setChecklist(res.checklist))
        .catch(() => {});
    }
  }, [step, selectedMateria, respuestas]);

  // Paso 4 -> Paso 5 (Enviar solicitud real)
  const enviarSolicitud = async () => {
    if (!selectedMateria?.es_competencia_familia) return;
    setLoading(true);
    setGlobalError("");
    try {
      const stagedTokens = Object.values(stagedDocs).map((d) => d.file_token);
      const res = await api.crearSolicitud({
        ...form,
        edad: Number(form.edad),
        ingresos_mensuales: Number(form.ingresos_mensuales),
        numero_dependientes: Number(form.numero_dependientes),
        materia_id: selectedMateria.id,
        respuestas_condicionales: respuestas,
        staged_files: stagedTokens,
      });
      setConfirmacion(res);
      setStep(5);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setGlobalError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const descargarFichaConfirmacion = async () => {
    if (!confirmacion) return;
    try {
      const blob = await api.descargarFichaPublicaPdf(
        confirmacion.numero_solicitud,
        confirmacion.access_token
      );
      triggerBlobDownload(blob, `Ficha_Admision_${confirmacion.numero_solicitud}.pdf`);
    } catch (err) {
      setGlobalError(err.message);
    }
  };

  return (
    <div className="mx-auto max-w-4xl">
      <StepIndicator currentStep={step} />

      {globalError && (
        <div className="mb-5 flex items-start gap-2.5 rounded-2xl border border-rose-300 bg-rose-50 p-4 text-sm font-medium text-rose-900">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-700" />
          <span>{globalError}</span>
        </div>
      )}

      {/* PASO 1: FORMULARIO SOCIOECONÓMICO */}
      {step === 1 && (
        <form
          onSubmit={ejecutarPreevaluacion}
          className="space-y-6 rounded-3xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8"
        >
          <div className="flex flex-col justify-between gap-3 border-b border-stone-100 pb-4 sm:flex-row sm:items-center">
            <div>
              <h1 className="text-2xl font-extrabold text-stone-900">
                1. Evaluación Socioeconómica Inicial
              </h1>
              <p className="mt-1 text-sm text-stone-600">
                Completa tus datos personales y situación económica actual. Todos los campos marcados son obligatorios.
              </p>
            </div>
            <button
              type="button"
              onClick={llenarEjemploFicticio}
              className="self-start rounded-xl border border-wine-200 bg-wine-50 px-3.5 py-2 text-xs font-bold text-wine-800 hover:bg-wine-100"
            >
              Autocompletar ejemplo ficticio
            </button>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="label-field">Nombres y apellidos completos *</label>
              <input
                type="text"
                className="input-field"
                placeholder="Ej. María Fernanda López Vera"
                value={form.nombres_apellidos}
                onChange={(e) => updateField("nombres_apellidos", e.target.value)}
              />
              {errores.nombres_apellidos && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.nombres_apellidos}</p>
              )}
            </div>

            <div>
              <label className="label-field">Número de cédula (10 dígitos) *</label>
              <input
                type="text"
                maxLength={10}
                className="input-field"
                placeholder="Ej. 0912345675"
                value={form.cedula}
                onChange={(e) => updateField("cedula", e.target.value.replace(/\D/g, ""))}
              />
              {errores.cedula && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.cedula}</p>
              )}
            </div>

            <div>
              <label className="label-field">Edad *</label>
              <input
                type="number"
                min={18}
                max={110}
                className="input-field"
                placeholder="Ej. 32"
                value={form.edad}
                onChange={(e) => updateField("edad", e.target.value)}
              />
              {errores.edad && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.edad}</p>
              )}
            </div>

            <div>
              <label className="label-field">Cantón de residencia *</label>
              <select
                className="input-field"
                value={form.canton}
                onChange={(e) => updateField("canton", e.target.value)}
              >
                <option value="Guayaquil">Guayaquil</option>
                <option value="Samborondón">Samborondón</option>
                <option value="Durán">Durán</option>
                <option value="Daule">Daule</option>
                <option value="Otro cantón">Otro cantón</option>
              </select>
              {errores.canton && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.canton}</p>
              )}
            </div>

            <div>
              <label className="label-field">Sector o parroquia de residencia *</label>
              {form.canton === "Guayaquil" ? (
                <select
                  className="input-field"
                  value={form.parroquia}
                  onChange={(e) => updateField("parroquia", e.target.value)}
                >
                  {PARROQUIAS_GUAYAQUIL.map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="text"
                  className="input-field"
                  placeholder="Escriba su sector o parroquia"
                  value={form.parroquia}
                  onChange={(e) => updateField("parroquia", e.target.value)}
                />
              )}
              {errores.parroquia && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.parroquia}</p>
              )}
            </div>

            <div className="sm:col-span-2">
              <label className="label-field">Dirección domiciliaria exacta *</label>
              <input
                type="text"
                className="input-field"
                placeholder="Ej. Cooperativa, manzana, solar o calles principales"
                value={form.direccion}
                onChange={(e) => updateField("direccion", e.target.value)}
              />
              {errores.direccion && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.direccion}</p>
              )}
            </div>

            <div>
              <label className="label-field">Número de teléfono *</label>
              <input
                type="tel"
                className="input-field"
                placeholder="Ej. 0991234567"
                value={form.telefono}
                onChange={(e) => updateField("telefono", e.target.value)}
              />
              {errores.telefono && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.telefono}</p>
              )}
            </div>

            <div>
              <label className="label-field">Situación laboral *</label>
              <select
                className="input-field"
                value={form.situacion_laboral}
                onChange={(e) => updateField("situacion_laboral", e.target.value)}
              >
                <option value="Empleado dependiente">Empleado dependiente</option>
                <option value="Independiente / Informal">Independiente / Informal</option>
                <option value="Subempleado / Trabajo ocasional">Subempleado / Trabajo ocasional</option>
                <option value="Desempleado">Desempleado</option>
                <option value="Trabajador del hogar no remunerado">Trabajador del hogar no remunerado</option>
                <option value="Jubilado / Pensionista">Jubilado / Pensionista</option>
              </select>
            </div>

            <div>
              <label className="label-field">Tipo de actividad laboral / oficio *</label>
              <input
                type="text"
                className="input-field"
                placeholder="Ej. Comercio informal, ayudante, sin actividad"
                value={form.tipo_actividad_laboral}
                onChange={(e) => updateField("tipo_actividad_laboral", e.target.value)}
              />
              {errores.tipo_actividad_laboral && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.tipo_actividad_laboral}</p>
              )}
            </div>

            <div>
              <label className="label-field">Ingresos mensuales aproximados (USD) *</label>
              <input
                type="number"
                min={0}
                step="0.01"
                className="input-field"
                placeholder="Ej. 650"
                value={form.ingresos_mensuales}
                onChange={(e) => updateField("ingresos_mensuales", e.target.value)}
              />
              {errores.ingresos_mensuales && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.ingresos_mensuales}</p>
              )}
            </div>

            <div>
              <label className="label-field">Afiliación al IESS *</label>
              <select
                className="input-field"
                value={form.afiliacion_iess}
                onChange={(e) => updateField("afiliacion_iess", e.target.value)}
              >
                <option value="No">No</option>
                <option value="Sí">Sí (General)</option>
                <option value="Seguro Social Campesino">Seguro Social Campesino</option>
                <option value="Afiliación Voluntaria">Afiliación Voluntaria</option>
              </select>
            </div>

            <div>
              <label className="label-field">Otras fuentes de ingresos *</label>
              <select
                className="input-field"
                value={form.otras_fuentes_ingresos}
                onChange={(e) => updateField("otras_fuentes_ingresos", e.target.value)}
              >
                <option value="Ninguna">Ninguna</option>
                <option value="Bono de Desarrollo Humano">Bono de Desarrollo Humano</option>
                <option value="Apoyo familiar ocasional">Apoyo familiar ocasional</option>
                <option value="Remesas">Remesas</option>
                <option value="Arriendos / Otros">Arriendos / Otros</option>
              </select>
            </div>

            <div>
              <label className="label-field">Número de personas económicamente dependientes *</label>
              <input
                type="number"
                min={0}
                max={30}
                className="input-field"
                value={form.numero_dependientes}
                onChange={(e) => updateField("numero_dependientes", e.target.value)}
              />
              {errores.numero_dependientes && (
                <p className="mt-1 text-xs font-semibold text-rose-600">{errores.numero_dependientes}</p>
              )}
            </div>

            <div className="sm:col-span-2">
              <label className="label-field">Observaciones sobre su situación económica</label>
              <textarea
                rows={3}
                className="input-field"
                placeholder="Describa brevemente gastos prioritarios, deudas, enfermedades o situación familiar..."
                value={form.observaciones_economicas}
                onChange={(e) => updateField("observaciones_economicas", e.target.value)}
              />
            </div>

            <div className="sm:col-span-2 rounded-2xl border border-stone-200 bg-stone-50 p-4">
              <label className="flex cursor-pointer items-start gap-3 text-sm text-stone-700">
                <input
                  type="checkbox"
                  checked={form.acepta_privacidad}
                  onChange={(e) => updateField("acepta_privacidad", e.target.checked)}
                  className="mt-1 h-5 w-5 rounded border-stone-300 text-wine-800 focus:ring-wine-600"
                />
                <span>
                  <strong>Consentimiento informado y privacidad:</strong> Declaro que la información proporcionada
                  corresponde a fines de simulación académica / preevaluación socioeconómica en{" "}
                  <strong>PRE-LEX UEES</strong> y autorizo su revisión reservada por parte del personal del Consultorio Jurídico.
                </span>
              </label>
              {errores.acepta_privacidad && (
                <p className="mt-1.5 text-xs font-semibold text-rose-600">{errores.acepta_privacidad}</p>
              )}
            </div>
          </div>

          <div className="flex justify-end pt-2">
            <button type="submit" disabled={loading} className="btn-wine w-full sm:w-auto">
              {loading ? "Evaluando..." : "Calcular Preevaluación Preliminar"}
              <ArrowRight className="h-5 w-5" />
            </button>
          </div>
        </form>
      )}

      {/* PASO 2: RESULTADO DE PREEVALUACIÓN */}
      {step === 2 && preeval && (
        <div className="space-y-6 rounded-3xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-wine-700">
              Resultado del Motor de Reglas Configurable
            </span>
            <h2 className="mt-1 text-2xl font-extrabold text-stone-900">
              2. Resultado de Preevaluación Socioeconómica
            </h2>
          </div>

          <div
            className={`rounded-2xl border-2 p-5 ${
              preeval.codigo === "favorable"
                ? "border-emerald-300 bg-emerald-50"
                : preeval.codigo === "revision_adicional"
                ? "border-amber-300 bg-amber-50"
                : "border-rose-300 bg-rose-50"
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xl font-extrabold text-stone-900">
                {preeval.resultado}
              </span>
            </div>
            <p className="mt-2 text-sm leading-relaxed text-stone-800">
              {preeval.explicacion}
            </p>
          </div>

          {/* Criterios evaluados */}
          <div className="space-y-2.5">
            <h3 className="text-sm font-bold uppercase tracking-wide text-stone-600">
              Criterios evaluados
            </h3>
            {preeval.criterios_evaluados.map((c, idx) => (
              <div
                key={idx}
                className="flex flex-col justify-between gap-2 rounded-xl border border-stone-200 p-3.5 sm:flex-row sm:items-center"
              >
                <div>
                  <div className="font-bold text-stone-900">{c.criterio}</div>
                  <div className="text-xs text-stone-600">{c.detalle}</div>
                </div>
                <span
                  className={`self-start rounded-full px-3 py-1 text-xs font-bold sm:self-center ${
                    c.cumple
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-rose-100 text-rose-800"
                  }`}
                >
                  {c.cumple ? "Cumple" : "No cumple"} ({c.valor_usuario})
                </span>
              </div>
            ))}
          </div>

          <div className="rounded-2xl border border-stone-200 bg-stone-50 p-4 text-xs text-stone-700 space-y-1.5">
            <p className="font-bold text-wine-800">{preeval.aviso_admision_humana}</p>
            <p>{preeval.nota_simulacion}</p>
          </div>

          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:justify-between">
            <button
              type="button"
              onClick={() => setStep(1)}
              className="btn-outline-wine"
            >
              <ArrowLeft className="h-4 w-4" />
              Corregir mis datos
            </button>
            <button
              type="button"
              onClick={() => {
                setStep(3);
                window.scrollTo({ top: 0, behavior: "smooth" });
              }}
              className="btn-wine"
            >
              Continuar a Carga de Documentos (PDF)
              <ArrowRight className="h-5 w-5" />
            </button>
          </div>
        </div>
      )}

      {/* PASO 3: CARGA DE DOCUMENTOS PDF */}
      {step === 3 && (
        <div className="space-y-6 rounded-3xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
          <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
            <div>
              <h2 className="text-2xl font-extrabold text-stone-900">
                3. Carga de Documentos Socioeconómicos (Solo PDF)
              </h2>
              <p className="mt-1 text-sm text-stone-600">
                Adjunta tus documentos en formato <strong>.pdf</strong> (máximo{" "}
                {config?.max_upload_mb ?? 5} MB por archivo). La{" "}
                <strong>certificación laboral</strong> es obligatoria si trabajas y opcional si no trabajas; los demás documentos son obligatorios para todos.
              </p>
            </div>
            <span className="self-start rounded-full bg-wine-100 px-3.5 py-1.5 text-xs font-extrabold text-wine-900">
              {totalObligatoriosCargados} / {slotsObligatorios.length} obligatorios
            </span>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {DOC_SLOTS.map((slot) => {
              const cargado = stagedDocs[slot.key];
              const subiendo = uploadingKey === slot.key;
              const esObligatorio =
                slot.requerido === true || (slot.requerido === "condicional_trabajo" && trabaja);
              return (
                <div
                  key={slot.key}
                  className={`flex flex-col justify-between rounded-2xl border p-4 transition ${
                    cargado
                      ? "border-emerald-300 bg-emerald-50/50"
                      : esObligatorio
                      ? "border-wine-200 bg-wine-50/30"
                      : "border-stone-200 bg-white"
                  }`}
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="text-sm font-bold text-stone-900">
                        {slot.titulo}
                      </h3>
                      <span
                        className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                          esObligatorio
                            ? "bg-wine-100 text-wine-800"
                            : "bg-stone-100 text-stone-600"
                        }`}
                      >
                        {slot.requerido === "condicional_trabajo"
                          ? trabaja
                            ? "Obligatorio (trabaja)"
                            : "Opcional (no trabaja)"
                          : "Obligatorio"}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-stone-600">{slot.ayuda}</p>
                  </div>

                  <div className="mt-4">
                    {cargado ? (
                      <div className="space-y-2 rounded-xl border border-emerald-200 bg-white p-3 text-xs">
                        <div className="flex items-center gap-1.5 font-bold text-emerald-800">
                          <FileCheck2 className="h-4 w-4 shrink-0" />
                          <span className="truncate">{cargado.nombre_original}</span>
                        </div>
                        <div className="text-stone-600">
                          Estado: <strong className="text-emerald-700">{cargado.detalle_legibilidad}</strong> ·{" "}
                          {(cargado.tamano_bytes / 1024).toFixed(1)} KB
                        </div>
                        <label className="inline-flex cursor-pointer items-center gap-1.5 font-bold text-wine-800 hover:underline">
                          <RefreshCw className="h-3.5 w-3.5" />
                          Reemplazar PDF
                          <input
                            type="file"
                            accept="application/pdf,.pdf"
                            className="hidden"
                            onChange={(e) => handleFileUpload(slot.key, e.target.files?.[0])}
                          />
                        </label>
                      </div>
                    ) : (
                      <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-stone-300 bg-white px-4 py-3 text-sm font-bold text-wine-800 transition hover:border-wine-600 hover:bg-wine-50">
                        <UploadCloud className="h-5 w-5" />
                        {subiendo ? "Validando PDF..." : "Seleccionar PDF"}
                        <input
                          type="file"
                          accept="application/pdf,.pdf"
                          className="hidden"
                          disabled={subiendo}
                          onChange={(e) => handleFileUpload(slot.key, e.target.files?.[0])}
                        />
                      </label>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {!puedeAvanzarDocumentos && (
            <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs font-semibold text-amber-900">
              <FileWarning className="h-4 w-4 shrink-0" />
              Para continuar debes subir los {slotsObligatorios.length} documentos obligatorios en PDF
              {trabaja ? " (incluyendo la certificación laboral porque indicaste que trabajas)" : ""}.
            </div>
          )}

          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:justify-between">
            <button type="button" onClick={() => setStep(2)} className="btn-outline-wine">
              <ArrowLeft className="h-4 w-4" />
              Volver
            </button>
            <button
              type="button"
              disabled={!puedeAvanzarDocumentos}
              onClick={() => {
                setStep(4);
                window.scrollTo({ top: 0, behavior: "smooth" });
              }}
              className="btn-wine"
            >
              Continuar a Materia Jurídica
              <ArrowRight className="h-5 w-5" />
            </button>
          </div>
        </div>
      )}

      {/* PASO 4: SELECCIÓN DE MATERIA / TRIAJE / CHECKLIST O RECOMENDACIÓN DE CONSULTORIOS */}
      {step === 4 && (
        <div className="space-y-6 rounded-3xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
          <div>
            <h2 className="text-2xl font-extrabold text-stone-900">
              4. Causa Jurídica y Checklist de Requisitos
            </h2>
            <p className="mt-1 text-sm text-stone-600">
              El Consultorio Jurídico Gratuito UEES patrocina exclusivamente causas específicas de{" "}
              <strong>Familia</strong>. Si no conoces el nombre legal de tu trámite, utiliza el{" "}
              <strong>Triaje guiado</strong>.
            </p>
          </div>

          {/* Selector de modo */}
          <div className="grid gap-3 sm:grid-cols-2">
            <button
              type="button"
              onClick={() => {
                setModoTriaje("triaje");
                setTriajeGrupo(null);
              }}
              className={`flex items-center gap-3 rounded-2xl border-2 p-4 text-left transition ${
                modoTriaje === "triaje"
                  ? "border-wine-800 bg-wine-50"
                  : "border-stone-200 hover:bg-stone-50"
              }`}
            >
              <Compass className="h-6 w-6 shrink-0 text-wine-800" />
              <div>
                <div className="font-bold text-stone-900">No sé qué causa legal elegir</div>
                <div className="text-xs text-stone-600">
                  Triaje guiado: traduce tu problema cotidiano a la causa exacta.
                </div>
              </div>
            </button>

            <button
              type="button"
              onClick={() => setModoTriaje("directo")}
              className={`flex items-center gap-3 rounded-2xl border-2 p-4 text-left transition ${
                modoTriaje === "directo"
                  ? "border-wine-800 bg-wine-50"
                  : "border-stone-200 hover:bg-stone-50"
              }`}
            >
              <HelpCircle className="h-6 w-6 shrink-0 text-wine-800" />
              <div>
                <div className="font-bold text-stone-900">Ya conozco la causa jurídica</div>
                <div className="text-xs text-stone-600">
                  Seleccionar directamente de la lista de causas.
                </div>
              </div>
            </button>
          </div>

          {/* Árbol de triaje ciudadano */}
          {modoTriaje === "triaje" && (
            <div className="space-y-4 rounded-2xl border border-stone-200 bg-stone-50 p-4 sm:p-5">
              {!triajeGrupo ? (
                <>
                  <h3 className="text-sm font-extrabold text-stone-900">
                    ¿Cuál describe mejor tu problema principal?
                  </h3>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {TRIAJE_ARBOL.map((g) => (
                      <button
                        key={g.id}
                        type="button"
                        onClick={() => setTriajeGrupo(g)}
                        className="rounded-xl border border-stone-200 bg-white p-4 text-left transition hover:border-wine-700 hover:shadow-sm"
                      >
                        <div className="font-bold text-wine-900">{g.titulo}</div>
                        <div className="mt-1 text-xs text-stone-600">{g.descripcion}</div>
                      </button>
                    ))}
                  </div>
                </>
              ) : (
                <>
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-extrabold text-stone-900">
                      Selecciona la situación exacta:
                    </h3>
                    <button
                      type="button"
                      onClick={() => setTriajeGrupo(null)}
                      className="text-xs font-bold text-wine-800 hover:underline"
                    >
                      Cambiar categoría
                    </button>
                  </div>
                  <div className="space-y-2">
                    {triajeGrupo.opciones.map((op, i) => {
                      const matObj = (config?.materias || []).find(
                        (m) => m.codigo === op.codigo_materia
                      );
                      const active = selectedMateria?.codigo === op.codigo_materia;
                      return (
                        <button
                          key={i}
                          type="button"
                          onClick={() => matObj && seleccionarMateria(matObj)}
                          className={`w-full rounded-xl border p-3.5 text-left text-sm transition ${
                            active
                              ? "border-wine-800 bg-wine-100/70 font-bold text-wine-950"
                              : "border-stone-200 bg-white hover:border-wine-500"
                          }`}
                        >
                          {op.texto}
                          {matObj && (
                            <span className="mt-1 block text-xs font-semibold text-wine-700">
                              → Causa identificada: {matObj.nombre} (
                              {matObj.es_competencia_familia
                                ? "Patrocinable en Consultorio UEES"
                                : "Fuera de competencia UEES · Ver consultorios recomendados"}
                              )
                            </span>
                          )}
                        </button>
                      );
                    })}
                  </div>
                </>
              )}
            </div>
          )}

          {/* Selección directa */}
          {modoTriaje === "directo" && (
            <div className="space-y-4">
              <div>
                <h3 className="mb-2 text-sm font-bold text-stone-800">
                  Causas patrocinables en el Consultorio Jurídico UEES:
                </h3>
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {materiasFamilia.map((m) => (
                    <button
                      key={m.id}
                      type="button"
                      onClick={() => seleccionarMateria(m)}
                      className={`rounded-xl border p-3.5 text-left transition ${
                        selectedMateria?.id === m.id
                          ? "border-wine-800 bg-wine-50 ring-2 ring-wine-200"
                          : "border-stone-200 hover:border-wine-400"
                      }`}
                    >
                      <div className="font-bold text-stone-900">{m.nombre}</div>
                      <div className="mt-0.5 text-xs text-stone-600">{m.descripcion}</div>
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-sm font-bold text-stone-700">
                  Otras áreas legales (no patrocinables en UEES · Muestra opciones recomendadas en Guayaquil):
                </h3>
                <div className="flex flex-wrap gap-2">
                  {materiasNoFamilia.map((m) => (
                    <button
                      key={m.id}
                      type="button"
                      onClick={() => seleccionarMateria(m)}
                      className={`rounded-xl border px-3.5 py-2 text-xs font-bold transition ${
                        selectedMateria?.id === m.id
                          ? "border-rose-700 bg-rose-50 text-rose-900"
                          : "border-stone-200 bg-stone-50 text-stone-700 hover:bg-stone-100"
                      }`}
                    >
                      {m.nombre}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* CASO A: CAUSA INCOMPATIBLE -> MENSAJE FORMAL + DIRECTORIO GUAYAQUIL (SIN FORMULARIO DE DERIVACIÓN) */}
          {selectedMateria && !selectedMateria.es_competencia_familia && (
            <div className="space-y-5 rounded-2xl border-2 border-wine-300 bg-wine-50/70 p-5 sm:p-6">
              <div className="flex items-start gap-3">
                <ShieldAlert className="mt-0.5 h-7 w-7 shrink-0 text-wine-800" />
                <div>
                  <h3 className="text-lg font-extrabold text-wine-950">
                    Aviso de Competencia · Causa: {selectedMateria.nombre}
                  </h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-stone-800">
                    {recomendacion?.mensaje_formal ||
                      `Estimado/a usuario/a, le informamos de manera formal y cordial que el Consultorio Jurídico Gratuito de la UEES no es competente para asesorar ni patrocinar causas de ${selectedMateria.nombre}, por lo que no es posible continuar con su trámite en nuestra institución.`}
                  </p>
                  {recomendacion?.nota_adicional && (
                    <p className="mt-2 rounded-xl bg-amber-50 p-3 text-xs font-semibold text-amber-900 border border-amber-200">
                      {recomendacion.nota_adicional}
                    </p>
                  )}
                </div>
              </div>

              {recomendacion?.consultorios?.length > 0 && (
                <div className="space-y-3">
                  <h4 className="flex items-center gap-2 text-sm font-extrabold uppercase tracking-wide text-wine-900">
                    <Building2 className="h-4 w-4" />
                    Consultorios Jurídicos Gratuitos recomendados en Guayaquil
                  </h4>
                  <div className="grid gap-3 md:grid-cols-2">
                    {recomendacion.consultorios.map((cjg, idx) => (
                      <div
                        key={cjg.id}
                        className={`rounded-2xl border bg-white p-4 shadow-sm ${
                          idx === 0 ? "border-wine-500 ring-2 ring-wine-100" : "border-stone-200"
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <h5 className="text-sm font-extrabold text-wine-950">
                            {cjg.nombre}
                          </h5>
                          {idx === 0 && (
                            <span className="shrink-0 rounded-full bg-wine-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-wine-800">
                              Opción sugerida
                            </span>
                          )}
                        </div>
                        <div className="mt-2.5 space-y-1.5 text-xs text-stone-700">
                          <p className="flex items-start gap-1.5">
                            <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-wine-700" />
                            <span>{cjg.direccion} ({cjg.canton})</span>
                          </p>
                          <p className="flex items-start gap-1.5">
                            <Phone className="mt-0.5 h-3.5 w-3.5 shrink-0 text-wine-700" />
                            <span>{cjg.telefonos}</span>
                          </p>
                          <p className="flex items-start gap-1.5">
                            <Mail className="mt-0.5 h-3.5 w-3.5 shrink-0 text-wine-700" />
                            <span className="break-all">{cjg.correos}</span>
                          </p>
                          <p className="flex items-start gap-1.5">
                            <Clock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-wine-700" />
                            <span>{cjg.horario}</span>
                          </p>
                        </div>
                        <div className="mt-3 flex flex-wrap gap-1">
                          {cjg.lineas.map((lin) => (
                            <span
                              key={lin}
                              className="rounded-md bg-stone-100 px-2 py-0.5 text-[10px] font-semibold text-stone-700"
                            >
                              {lin}
                            </span>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* CASO B: CAUSA PATROCINABLE EN UEES -> PREGUNTAS + CHECKLIST */}
          {selectedMateria && selectedMateria.es_competencia_familia === 1 && (
            <div className="space-y-5 border-t border-stone-200 pt-5">
              <div className="rounded-2xl bg-wine-50 p-4">
                <div className="text-xs font-bold uppercase text-wine-700">
                  Causa Seleccionada (Patrocinable en Consultorio UEES)
                </div>
                <div className="text-lg font-extrabold text-wine-950">
                  {selectedMateria.nombre}
                </div>
              </div>

              {/* Preguntas condicionales */}
              {(config?.preguntas_por_materia?.[String(selectedMateria.id)] || []).length > 0 && (
                <div className="space-y-3 rounded-2xl border border-stone-200 p-4">
                  <h3 className="text-sm font-extrabold text-stone-900">
                    Preguntas para generar tus requisitos específicos
                  </h3>
                  <div className="grid gap-4 sm:grid-cols-2">
                    {config.preguntas_por_materia[String(selectedMateria.id)].map((preg) => (
                      <div key={preg.id}>
                        <label className="label-field">{preg.pregunta}</label>
                        <select
                          className="input-field"
                          value={respuestas[preg.clave] || ""}
                          onChange={(e) =>
                            setRespuestas((prev) => ({
                              ...prev,
                              [preg.clave]: e.target.value,
                            }))
                          }
                        >
                          {preg.opciones.map((op) => (
                            <option key={op} value={op}>
                              {op}
                            </option>
                          ))}
                        </select>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Checklist generado */}
              {checklist && (
                <div className="space-y-4 rounded-2xl border border-wine-200 bg-white p-5">
                  <h3 className="text-base font-extrabold text-wine-900">
                    Checklist Documental Personalizado · {selectedMateria.nombre}
                  </h3>

                  <div className="space-y-3">
                    {checklist.generales.length > 0 && (
                      <div>
                        <span className="inline-block rounded-lg bg-stone-100 px-2.5 py-1 text-xs font-bold text-stone-800">
                          Documentos Generales
                        </span>
                        <ul className="mt-2 space-y-1.5 text-sm">
                          {checklist.generales.map((r) => (
                            <li key={r.id} className="rounded-xl bg-stone-50 px-3 py-2">
                              <strong>{r.nombre}</strong>
                              {r.descripcion && (
                                <span className="block text-xs text-stone-600">{r.descripcion}</span>
                              )}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {checklist.condicionales.length > 0 && (
                      <div>
                        <span className="inline-block rounded-lg bg-sky-100 px-2.5 py-1 text-xs font-bold text-sky-900">
                          Documentos Condicionales (según tus respuestas)
                        </span>
                        <ul className="mt-2 space-y-1.5 text-sm">
                          {checklist.condicionales.map((r) => (
                            <li key={r.id} className="rounded-xl bg-sky-50/70 px-3 py-2">
                              <strong>{r.nombre}</strong>
                              {r.descripcion && (
                                <span className="block text-xs text-stone-600">{r.descripcion}</span>
                              )}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {checklist.revision_juridica.length > 0 && (
                      <div>
                        <span className="inline-block rounded-lg bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-900">
                          Requiere Revisión Jurídica del Consultorio
                        </span>
                        <ul className="mt-2 space-y-1.5 text-sm">
                          {checklist.revision_juridica.map((r) => (
                            <li key={r.id} className="rounded-xl bg-amber-50/70 px-3 py-2">
                              <strong>{r.nombre}</strong>
                              {r.descripcion && (
                                <span className="block text-xs text-stone-600">{r.descripcion}</span>
                              )}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}

          <div className="flex flex-col-reverse gap-3 pt-2 sm:flex-row sm:justify-between">
            <button type="button" onClick={() => setStep(3)} className="btn-outline-wine">
              <ArrowLeft className="h-4 w-4" />
              Volver a Documentos
            </button>

            {selectedMateria?.es_competencia_familia === 1 && (
              <button
                type="button"
                disabled={loading}
                onClick={enviarSolicitud}
                className="btn-wine"
              >
                <Send className="h-5 w-5" />
                {loading ? "Enviando solicitud..." : "Enviar Solicitud al Consultorio"}
              </button>
            )}
          </div>
        </div>
      )}

      {/* PASO 5: CONFIRMACIÓN DE ENVÍO */}
      {step === 5 && confirmacion && (
        <div className="space-y-6 rounded-3xl border border-emerald-200 bg-white p-6 text-center shadow-sm sm:p-10">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
            <CheckCircle2 className="h-9 w-9" />
          </div>

          <div>
            <h2 className="text-2xl font-extrabold text-stone-900 sm:text-3xl">
              ¡Solicitud Registrada Exitosamente!
            </h2>
            <p className="mt-2 text-sm text-stone-600 sm:text-base">
              Guarda tu número de solicitud y tu código de verificación para consultar el avance y revisar
              cuando se programe tu cita presencial.
            </p>
          </div>

          <div className="mx-auto grid max-w-xl gap-4 rounded-2xl border border-wine-200 bg-wine-50 p-5 sm:grid-cols-3">
            <div>
              <span className="block text-xs font-semibold text-stone-600">Número de Solicitud</span>
              <strong className="mt-1 block text-lg font-extrabold text-wine-900">
                {confirmacion.numero_solicitud}
              </strong>
            </div>
            <div>
              <span className="block text-xs font-semibold text-stone-600">Código de Verificación</span>
              <strong className="mt-1 block text-lg font-extrabold text-wine-900">
                {confirmacion.codigo_verificacion}
              </strong>
            </div>
            <div>
              <span className="block text-xs font-semibold text-stone-600">Estado Inicial</span>
              <div className="mt-1">
                <StatusBadge value={confirmacion.detalle.solicitud.estado} />
              </div>
            </div>
          </div>

          <div className="flex flex-col justify-center gap-3 sm:flex-row">
            <button
              type="button"
              onClick={descargarFichaConfirmacion}
              className="btn-wine"
            >
              <Download className="h-5 w-5" />
              Descargar Ficha Digital de Admisión (PDF)
            </button>

            <button
              type="button"
              onClick={() =>
                onGoConsulta({
                  numero: confirmacion.numero_solicitud,
                  verificacion: confirmacion.codigo_verificacion,
                })
              }
              className="btn-outline-wine"
            >
              Consultar Estado de mi Solicitud
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
