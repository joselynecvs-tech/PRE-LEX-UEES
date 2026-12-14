import { useEffect, useState } from "react";
import {
  CalendarPlus,
  CheckCircle2,
  Download,
  Eye,
  FileText,
  LayoutDashboard,
  LogOut,
  Plus,
  RefreshCw,
  Search,
  Settings,
  Sliders,
  Trash2,
  Users,
} from "lucide-react";
import { api, triggerBlobDownload } from "../api/client";
import StatusBadge from "../components/StatusBadge";

export default function AdminPanelPage({ admin, onLogout, onConfigChanged }) {
  const [tab, setTab] = useState("dashboard");
  const [dashboard, setDashboard] = useState(null);
  const [solicitudes, setSolicitudes] = useState([]);
  const [q, setQ] = useState("");
  const [estadoFiltro, setEstadoFiltro] = useState("Todos");
  const [selectedDetalle, setSelectedDetalle] = useState(null);

  // Revisión / Admisión / Cita
  const [docEdits, setDocEdits] = useState({});
  const [admisionForm, setAdmisionForm] = useState({
    estado: "En revisión",
    motivo_rechazo: "",
    observaciones_solicitante: "",
    observaciones_internas: "",
  });
  const [citaForm, setCitaForm] = useState({
    fecha: "",
    hora: "09:30",
    lugar: "Consultorio Jurídico Gratuito UEES - Módulo de Atención Guayaquil",
    observaciones: "",
    instrucciones: "Traer ficha digital impresa y documentos originales.",
  });

  // Configuración
  const [cfgAdmin, setCfgAdmin] = useState(null);
  const [reglasForm, setReglasForm] = useState(null);
  const [derivForm, setDerivForm] = useState(null);
  const [newPreg, setNewPreg] = useState({
    materia_id: "",
    clave: "",
    pregunta: "",
    opciones: "Sí, No",
  });
  const [newReq, setNewReq] = useState({
    materia_id: "",
    nombre: "",
    descripcion: "",
    categoria: "general",
    condicion_pregunta_clave: "",
    condicion_valor_esperado: "",
  });
  const [newEstado, setNewEstado] = useState("");

  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const cargarDashboard = async () => {
    const res = await api.adminDashboard();
    setDashboard(res);
  };

  const cargarSolicitudes = async (search = q, est = estadoFiltro) => {
    const res = await api.adminSolicitudes(search, est);
    setSolicitudes(res.solicitudes || []);
  };

  const cargarConfiguracion = async () => {
    const res = await api.adminGetConfig();
    setCfgAdmin(res);
    const pr = res.reglas?.preevaluacion_socioeconomica?.valor;
    if (pr) {
      setReglasForm({
        ...pr,
        parroquias_texto: (pr.parroquias_priorizadas || []).join(", "),
      });
    }
    if (res.reglas?.derivacion_institucional?.valor) {
      setDerivForm(res.reglas.derivacion_institucional.valor);
    }
    const fam = (res.materias || []).filter((m) => m.es_competencia_familia === 1);
    if (fam.length && !newPreg.materia_id) {
      setNewPreg((p) => ({ ...p, materia_id: String(fam[0].id) }));
      setNewReq((r) => ({ ...r, materia_id: String(fam[0].id) }));
    }
  };

  useEffect(() => {
    cargarDashboard().catch((e) => setErr(e.message));
    cargarSolicitudes().catch((e) => setErr(e.message));
    cargarConfiguracion().catch((e) => setErr(e.message));
  }, []);

  const abrirExpediente = async (id) => {
    setErr("");
    setMsg("");
    try {
      const res = await api.adminDetalleSolicitud(id);
      const det = res.detalle;
      setSelectedDetalle(det);
      const edits = {};
      (det.documentos || []).forEach((d) => {
        edits[d.id] = {
          estado_revision: d.estado_revision,
          observacion: d.observacion || "",
        };
      });
      setDocEdits(edits);
      setAdmisionForm({
        estado: det.solicitud.estado || "En revisión",
        motivo_rechazo: det.solicitud.motivo_rechazo || "",
        observaciones_solicitante: det.solicitud.observaciones_solicitante || "",
        observaciones_internas: det.solicitud.observaciones_internas || "",
      });
      if (det.cita) {
        setCitaForm({
          fecha: det.cita.fecha || "",
          hora: det.cita.hora || "09:30",
          lugar: det.cita.lugar || "",
          observaciones: det.cita.observaciones || "",
          instrucciones: det.cita.instrucciones || "",
        });
      }
      setTab("solicitudes");
    } catch (e) {
      setErr(e.message);
    }
  };

  const guardarDocumento = async (docId) => {
    setErr("");
    setMsg("");
    try {
      const edit = docEdits[docId];
      await api.adminRevisarDocumento(docId, edit.estado_revision, edit.observacion);
      setMsg("Estado del documento actualizado.");
      await abrirExpediente(selectedDetalle.solicitud.id);
      await cargarSolicitudes();
      await cargarDashboard();
    } catch (e) {
      setErr(e.message);
    }
  };

  const verODescargarDoc = async (doc, descargar = false) => {
    try {
      const blob = await api.adminDescargarDocBlob(doc.id);
      if (descargar) {
        triggerBlobDownload(blob, doc.nombre_original);
      } else {
        const url = URL.createObjectURL(blob);
        window.open(url, "_blank", "noopener,noreferrer");
      }
    } catch (e) {
      setErr(e.message);
    }
  };

  const guardarAdmision = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      await api.adminActualizarAdmision(selectedDetalle.solicitud.id, admisionForm);
      setMsg("Resolución administrativa guardada.");
      await abrirExpediente(selectedDetalle.solicitud.id);
      await cargarSolicitudes();
      await cargarDashboard();
    } catch (e) {
      setErr(e.message);
    }
  };

  const guardarCita = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      await api.adminRegistrarCita(selectedDetalle.solicitud.id, citaForm);
      setMsg("Cita presencial registrada y asociada a la solicitud.");
      await abrirExpediente(selectedDetalle.solicitud.id);
      await cargarSolicitudes();
      await cargarDashboard();
    } catch (e) {
      setErr(e.message);
    }
  };

  const descargarFichaAdmin = async (sol) => {
    try {
      const blob = await api.adminDescargarFichaBlob(sol.id);
      triggerBlobDownload(blob, `Ficha_Admision_${sol.numero_solicitud}.pdf`);
    } catch (e) {
      setErr(e.message);
    }
  };

  const guardarReglasConfig = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      await api.adminSaveReglas({
        preevaluacion_socioeconomica: {
          canton_requerido: reglasForm.canton_requerido,
          parroquias_priorizadas: reglasForm.parroquias_texto
            .split(",")
            .map((p) => p.trim())
            .filter(Boolean),
          salario_basico_unificado: Number(reglasForm.salario_basico_unificado),
          margen_revision_adicional: Number(reglasForm.margen_revision_adicional),
          evaluar_otras_fuentes_revision: reglasForm.evaluar_otras_fuentes_revision,
          nota_simulacion: reglasForm.nota_simulacion,
        },
        derivacion_institucional: derivForm,
      });
      setMsg("Parámetros de preevaluación y derivación actualizados.");
      await cargarConfiguracion();
      onConfigChanged?.();
    } catch (e) {
      setErr(e.message);
    }
  };

  const agregarPregunta = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      await api.adminCrearPregunta({
        ...newPreg,
        materia_id: Number(newPreg.materia_id),
      });
      setNewPreg((p) => ({ ...p, clave: "", pregunta: "" }));
      setMsg("Pregunta condicional agregada.");
      await cargarConfiguracion();
      onConfigChanged?.();
    } catch (e) {
      setErr(e.message);
    }
  };

  const agregarRequisito = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      await api.adminCrearRequisito({
        ...newReq,
        materia_id: Number(newReq.materia_id),
      });
      setNewReq((r) => ({
        ...r,
        nombre: "",
        descripcion: "",
        condicion_pregunta_clave: "",
        condicion_valor_esperado: "",
      }));
      setMsg("Requisito documental agregado.");
      await cargarConfiguracion();
      onConfigChanged?.();
    } catch (e) {
      setErr(e.message);
    }
  };

  const actualizarMateria = async (mat) => {
    try {
      await api.adminUpdateMateria(mat.id, mat);
      setMsg(`Materia "${mat.nombre}" actualizada.`);
      await cargarConfiguracion();
      onConfigChanged?.();
    } catch (e) {
      setErr(e.message);
    }
  };

  const limpiarDemo = async (total) => {
    setErr("");
    setMsg("");
    try {
      const res = total
        ? await api.adminReiniciarBd()
        : await api.adminLimpiarNoSeed();
      setMsg(res.mensaje);
      setSelectedDetalle(null);
      await cargarDashboard();
      await cargarSolicitudes();
      await cargarConfiguracion();
      onConfigChanged?.();
    } catch (e) {
      setErr(e.message);
    }
  };

  return (
    <div className="space-y-6">
      {/* Cabecera Admin */}
      <div className="flex flex-col justify-between gap-4 rounded-3xl border border-stone-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-wine-700">
            Panel Administrativo · Consultorio Jurídico UEES
          </span>
          <h1 className="text-xl font-extrabold text-stone-900 sm:text-2xl">
            {admin.nombre_completo}
          </h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setTab("dashboard")}
            className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2.5 text-sm font-bold ${
              tab === "dashboard"
                ? "bg-wine-800 text-white"
                : "bg-stone-100 text-stone-700 hover:bg-stone-200"
            }`}
          >
            <LayoutDashboard className="h-4 w-4" />
            Dashboard
          </button>
          <button
            type="button"
            onClick={() => setTab("solicitudes")}
            className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2.5 text-sm font-bold ${
              tab === "solicitudes"
                ? "bg-wine-800 text-white"
                : "bg-stone-100 text-stone-700 hover:bg-stone-200"
            }`}
          >
            <Users className="h-4 w-4" />
            Solicitudes
          </button>
          <button
            type="button"
            onClick={() => setTab("configuracion")}
            className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2.5 text-sm font-bold ${
              tab === "configuracion"
                ? "bg-wine-800 text-white"
                : "bg-stone-100 text-stone-700 hover:bg-stone-200"
            }`}
          >
            <Settings className="h-4 w-4" />
            Configuración
          </button>
          <button
            type="button"
            onClick={onLogout}
            className="inline-flex items-center gap-1.5 rounded-xl border border-stone-300 px-3.5 py-2.5 text-sm font-bold text-stone-700 hover:bg-stone-50"
          >
            <LogOut className="h-4 w-4" />
            Salir
          </button>
        </div>
      </div>

      {msg && (
        <div className="flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 p-3.5 text-sm font-semibold text-emerald-900">
          <CheckCircle2 className="h-5 w-5 shrink-0" />
          {msg}
        </div>
      )}
      {err && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-3.5 text-sm font-semibold text-rose-900">
          {err}
        </div>
      )}

      {/* A. DASHBOARD */}
      {tab === "dashboard" && dashboard && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {[
              { label: "Total Solicitudes", val: dashboard.metricas.total, cls: "border-wine-200 bg-wine-50 text-wine-900" },
              { label: "Pendientes", val: dashboard.metricas.pendientes, cls: "border-amber-200 bg-amber-50 text-amber-900" },
              { label: "En Revisión", val: dashboard.metricas.en_revision, cls: "border-sky-200 bg-sky-50 text-sky-900" },
              { label: "Aprobadas / Citas", val: dashboard.metricas.aprobadas, cls: "border-emerald-200 bg-emerald-50 text-emerald-900" },
              { label: "Doc. Incompleta", val: dashboard.metricas.documentacion_incompleta, cls: "border-orange-200 bg-orange-50 text-orange-900" },
            ].map((card) => (
              <div key={card.label} className={`rounded-2xl border p-5 shadow-sm ${card.cls}`}>
                <div className="text-xs font-bold uppercase tracking-wide opacity-80">
                  {card.label}
                </div>
                <div className="mt-2 text-3xl font-extrabold">{card.val}</div>
              </div>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-extrabold text-stone-900">
                Solicitudes Recientes
              </h2>
              <div className="mt-4 divide-y divide-stone-100">
                {dashboard.recientes.map((r) => (
                  <div key={r.id} className="flex items-center justify-between gap-3 py-3">
                    <div>
                      <div className="font-bold text-stone-900">
                        {r.numero_solicitud} · {r.nombres_apellidos}
                      </div>
                      <div className="text-xs text-stone-500">
                        {r.materia} · {r.preevaluacion}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge value={r.estado} />
                      <button
                        type="button"
                        onClick={() => abrirExpediente(r.id)}
                        className="rounded-lg bg-wine-50 px-2.5 py-1.5 text-xs font-bold text-wine-800 hover:bg-wine-100"
                      >
                        Revisar
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-extrabold text-stone-900">
                Distribución por Materia y Preevaluación
              </h2>
              <div className="mt-4 space-y-2 text-sm">
                {dashboard.por_materia.map((m) => (
                  <div key={m.materia} className="flex justify-between rounded-xl bg-stone-50 px-3 py-2">
                    <span className="font-semibold text-stone-800">{m.materia}</span>
                    <span className="font-extrabold text-wine-800">{m.cantidad}</span>
                  </div>
                ))}
              </div>
              <div className="mt-4 border-t border-stone-100 pt-4 space-y-2 text-sm">
                {dashboard.por_preevaluacion.map((ev) => (
                  <div key={ev.resultado} className="flex justify-between px-1">
                    <span className="text-stone-600">{ev.resultado}</span>
                    <span className="font-bold text-stone-900">{ev.cantidad}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* B, C, D, E. GESTIÓN DE SOLICITUDES */}
      {tab === "solicitudes" && (
        <div className="space-y-6">
          <div className="rounded-3xl border border-stone-200 bg-white p-5 shadow-sm">
            <div className="flex flex-col gap-3 sm:flex-row">
              <div className="relative flex-1">
                <Search className="absolute left-3.5 top-3.5 h-5 w-5 text-stone-400" />
                <input
                  type="text"
                  className="input-field pl-11"
                  placeholder="Buscar por nombre, cédula o número (PRELEX-2026-...)"
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                />
              </div>
              <select
                className="input-field sm:w-56"
                value={estadoFiltro}
                onChange={(e) => {
                  setEstadoFiltro(e.target.value);
                  cargarSolicitudes(q, e.target.value);
                }}
              >
                <option value="Todos">Todos los estados</option>
                {(cfgAdmin?.estados || []).map((e) => (
                  <option key={e.codigo} value={e.nombre}>
                    {e.nombre}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => cargarSolicitudes()}
                className="btn-wine py-3"
              >
                Buscar
              </button>
            </div>

            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-stone-200 text-xs uppercase text-stone-500">
                    <th className="py-3 pr-3">Solicitud</th>
                    <th className="py-3 pr-3">Solicitante</th>
                    <th className="py-3 pr-3">Sector / Ingresos</th>
                    <th className="py-3 pr-3">Materia</th>
                    <th className="py-3 pr-3">Estado</th>
                    <th className="py-3">Acción</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-stone-100">
                  {solicitudes.map((s) => (
                    <tr key={s.id} className="hover:bg-wine-50/40">
                      <td className="py-3 pr-3 font-bold text-wine-900">
                        {s.numero_solicitud}
                        <span className="block text-[11px] font-normal text-stone-500">
                          PIN: {s.codigo_verificacion}
                        </span>
                      </td>
                      <td className="py-3 pr-3">
                        <div className="font-semibold text-stone-900">{s.nombres_apellidos}</div>
                        <div className="text-xs text-stone-500">CI: {s.cedula}</div>
                      </td>
                      <td className="py-3 pr-3 text-xs text-stone-700">
                        {s.canton} / {s.parroquia}
                        <span className="block font-bold">${Number(s.ingresos_mensuales || 0).toFixed(2)} USD</span>
                      </td>
                      <td className="py-3 pr-3 text-xs font-semibold text-stone-800">
                        {s.materia_nombre}
                      </td>
                      <td className="py-3 pr-3">
                        <StatusBadge value={s.estado} />
                      </td>
                      <td className="py-3">
                        <button
                          type="button"
                          onClick={() => abrirExpediente(s.id)}
                          className="rounded-xl bg-wine-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-wine-900"
                        >
                          Gestionar
                        </button>
                      </td>
                    </tr>
                  ))}
                  {solicitudes.length === 0 && (
                    <tr>
                      <td colSpan={6} className="py-8 text-center text-stone-500">
                        No se encontraron solicitudes con ese criterio.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* DETALLE EXPEDIENTE SELECCIONADO */}
          {selectedDetalle && (
            <div className="space-y-6 rounded-3xl border-2 border-wine-200 bg-white p-6 shadow-md">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 pb-4">
                <div>
                  <span className="text-xs font-bold uppercase text-wine-700">
                    Expediente Completo
                  </span>
                  <h2 className="text-2xl font-extrabold text-stone-900">
                    {selectedDetalle.solicitud.numero_solicitud} ·{" "}
                    {selectedDetalle.usuario.nombres_apellidos}
                  </h2>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge value={selectedDetalle.solicitud.estado} />
                  <button
                    type="button"
                    onClick={() => descargarFichaAdmin(selectedDetalle.solicitud)}
                    className="btn-outline-wine py-2 px-3.5 text-xs"
                  >
                    <Download className="h-4 w-4" />
                    Ficha PDF
                  </button>
                </div>
              </div>

              {/* Info socioeconómica */}
              <div className="grid gap-4 rounded-2xl bg-stone-50 p-4 text-sm sm:grid-cols-3">
                <div>
                  <span className="text-xs text-stone-500">Cédula / Edad / Teléfono</span>
                  <div className="font-bold">
                    {selectedDetalle.usuario.cedula} · {selectedDetalle.usuario.edad} años ·{" "}
                    {selectedDetalle.usuario.telefono}
                  </div>
                </div>
                <div>
                  <span className="text-xs text-stone-500">Domicilio</span>
                  <div className="font-bold">
                    {selectedDetalle.usuario.canton} / {selectedDetalle.usuario.parroquia} —{" "}
                    {selectedDetalle.usuario.direccion}
                  </div>
                </div>
                <div>
                  <span className="text-xs text-stone-500">Situación e Ingresos</span>
                  <div className="font-bold">
                    {selectedDetalle.evaluacion.situacion_laboral} · $
                    {Number(selectedDetalle.evaluacion.ingresos_mensuales || 0).toFixed(2)} USD ·
                    IESS: {selectedDetalle.evaluacion.afiliacion_iess}
                  </div>
                </div>
                <div className="sm:col-span-3">
                  <span className="text-xs text-stone-500">Preevaluación Automática:</span>{" "}
                  <strong className="text-wine-900">
                    {selectedDetalle.evaluacion.resultado}
                  </strong>{" "}
                  — {selectedDetalle.evaluacion.explicacion}
                </div>
              </div>

              {/* C. REVISIÓN DOCUMENTAL */}
              <div className="space-y-3">
                <h3 className="text-base font-extrabold text-stone-900">
                  Revisión Documental (PDFs Privados)
                </h3>
                <div className="space-y-3">
                  {selectedDetalle.documentos.map((doc) => {
                    const ed = docEdits[doc.id] || {
                      estado_revision: doc.estado_revision,
                      observacion: doc.observacion || "",
                    };
                    return (
                      <div
                        key={doc.id}
                        className="grid gap-3 rounded-2xl border border-stone-200 p-4 lg:grid-cols-12 lg:items-center"
                      >
                        <div className="lg:col-span-4">
                          <div className="flex items-center gap-2 font-bold text-stone-900">
                            <FileText className="h-4 w-4 text-wine-700" />
                            {doc.etiqueta_documento}
                          </div>
                          <div className="text-xs text-stone-500">
                            {doc.nombre_original} ({(doc.tamano_bytes / 1024).toFixed(1)} KB)
                          </div>
                          <div className="mt-2 flex gap-2">
                            <button
                              type="button"
                              onClick={() => verODescargarDoc(doc, false)}
                              className="inline-flex items-center gap-1 rounded-lg bg-stone-100 px-2.5 py-1 text-xs font-bold text-stone-800 hover:bg-stone-200"
                            >
                              <Eye className="h-3.5 w-3.5" />
                              Ver PDF
                            </button>
                            <button
                              type="button"
                              onClick={() => verODescargarDoc(doc, true)}
                              className="inline-flex items-center gap-1 rounded-lg bg-stone-100 px-2.5 py-1 text-xs font-bold text-stone-800 hover:bg-stone-200"
                            >
                              <Download className="h-3.5 w-3.5" />
                              Descargar
                            </button>
                          </div>
                        </div>

                        <div className="lg:col-span-3">
                          <select
                            className="input-field py-2 text-sm"
                            value={ed.estado_revision}
                            onChange={(e) =>
                              setDocEdits((prev) => ({
                                ...prev,
                                [doc.id]: { ...ed, estado_revision: e.target.value },
                              }))
                            }
                          >
                            {["Recibido", "En revisión", "Aprobado", "Ilegible", "Incorrecto"].map(
                              (opt) => (
                                <option key={opt} value={opt}>
                                  {opt}
                                </option>
                              )
                            )}
                          </select>
                        </div>

                        <div className="lg:col-span-3">
                          <input
                            type="text"
                            className="input-field py-2 text-sm"
                            placeholder="Observación o corrección..."
                            value={ed.observacion}
                            onChange={(e) =>
                              setDocEdits((prev) => ({
                                ...prev,
                                [doc.id]: { ...ed, observacion: e.target.value },
                              }))
                            }
                          />
                        </div>

                        <div className="lg:col-span-2">
                          <button
                            type="button"
                            onClick={() => guardarDocumento(doc.id)}
                            className="btn-wine w-full py-2 text-xs"
                          >
                            Guardar Doc
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* D. ADMISIÓN & E. GESTIÓN DE CITAS */}
              <div className="grid gap-6 lg:grid-cols-2">
                <form
                  onSubmit={guardarAdmision}
                  className="space-y-3 rounded-2xl border border-stone-200 p-4"
                >
                  <h3 className="text-base font-extrabold text-stone-900">
                    Decisión de Admisión y Observaciones
                  </h3>
                  <div>
                    <label className="label-field">Estado de la Solicitud</label>
                    <select
                      className="input-field"
                      value={admisionForm.estado}
                      onChange={(e) =>
                        setAdmisionForm({ ...admisionForm, estado: e.target.value })
                      }
                    >
                      {(cfgAdmin?.estados || []).map((est) => (
                        <option key={est.codigo} value={est.nombre}>
                          {est.nombre}
                        </option>
                      ))}
                    </select>
                  </div>
                  {admisionForm.estado === "Rechazada" && (
                    <div>
                      <label className="label-field">Motivo documentado de rechazo *</label>
                      <textarea
                        rows={2}
                        className="input-field"
                        value={admisionForm.motivo_rechazo}
                        onChange={(e) =>
                          setAdmisionForm({ ...admisionForm, motivo_rechazo: e.target.value })
                        }
                      />
                    </div>
                  )}
                  <div>
                    <label className="label-field">
                      Mensaje al solicitante (solicitud de información adicional)
                    </label>
                    <textarea
                      rows={2}
                      className="input-field"
                      value={admisionForm.observaciones_solicitante}
                      onChange={(e) =>
                        setAdmisionForm({
                          ...admisionForm,
                          observaciones_solicitante: e.target.value,
                        })
                      }
                    />
                  </div>
                  <div>
                    <label className="label-field">
                      Observaciones internas (solo personal del consultorio)
                    </label>
                    <textarea
                      rows={2}
                      className="input-field"
                      value={admisionForm.observaciones_internas}
                      onChange={(e) =>
                        setAdmisionForm({
                          ...admisionForm,
                          observaciones_internas: e.target.value,
                        })
                      }
                    />
                  </div>
                  <button type="submit" className="btn-wine w-full py-2.5 text-sm">
                    Guardar Resolución Administrativa
                  </button>
                </form>

                <form
                  onSubmit={guardarCita}
                  className="space-y-3 rounded-2xl border border-wine-200 bg-wine-50/40 p-4"
                >
                  <div className="flex items-center gap-2 text-wine-900">
                    <CalendarPlus className="h-5 w-5" />
                    <h3 className="text-base font-extrabold">
                      Programar Cita Presencial
                    </h3>
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div>
                      <label className="label-field">Fecha *</label>
                      <input
                        type="date"
                        className="input-field"
                        value={citaForm.fecha}
                        onChange={(e) => setCitaForm({ ...citaForm, fecha: e.target.value })}
                      />
                    </div>
                    <div>
                      <label className="label-field">Hora *</label>
                      <input
                        type="time"
                        className="input-field"
                        value={citaForm.hora}
                        onChange={(e) => setCitaForm({ ...citaForm, hora: e.target.value })}
                      />
                    </div>
                  </div>
                  <div>
                    <label className="label-field">Lugar de atención</label>
                    <input
                      type="text"
                      className="input-field"
                      value={citaForm.lugar}
                      onChange={(e) => setCitaForm({ ...citaForm, lugar: e.target.value })}
                    />
                  </div>
                  <div>
                    <label className="label-field">Instrucciones para la primera visita</label>
                    <textarea
                      rows={2}
                      className="input-field"
                      value={citaForm.instrucciones}
                      onChange={(e) =>
                        setCitaForm({ ...citaForm, instrucciones: e.target.value })
                      }
                    />
                  </div>
                  <div>
                    <label className="label-field">Observaciones adicionales</label>
                    <input
                      type="text"
                      className="input-field"
                      value={citaForm.observaciones}
                      onChange={(e) =>
                        setCitaForm({ ...citaForm, observaciones: e.target.value })
                      }
                    />
                  </div>
                  <button type="submit" className="btn-wine w-full py-2.5 text-sm">
                    Registrar Cita Presencial
                  </button>
                </form>
              </div>

              {/* Historial de cambios */}
              <div className="rounded-2xl border border-stone-200 p-4">
                <h3 className="text-sm font-extrabold text-stone-900">
                  Registro de Acciones Administrativas (Auditoría)
                </h3>
                <ul className="mt-2 space-y-1.5 text-xs text-stone-700">
                  {selectedDetalle.historial.map((h, i) => (
                    <li key={i} className="rounded-lg bg-stone-50 px-3 py-2">
                      <strong>{h.created_at}</strong> · <strong>{h.actor}</strong> ({h.accion}):{" "}
                      {h.detalle}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </div>
      )}

      {/* F. CONFIGURACIÓN Y REINICIO DEMO */}
      {tab === "configuracion" && cfgAdmin && reglasForm && (
        <div className="space-y-6">
          {/* Criterios de preevaluación */}
          <form
            onSubmit={guardarReglasConfig}
            className="space-y-4 rounded-3xl border border-stone-200 bg-white p-6 shadow-sm"
          >
            <div className="flex items-center gap-2 text-wine-900">
              <Sliders className="h-5 w-5" />
              <h2 className="text-lg font-extrabold">
                Criterios de Preevaluación Socioeconómica (Simulación Modificable)
              </h2>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label-field">Cantón requerido</label>
                <input
                  type="text"
                  className="input-field"
                  value={reglasForm.canton_requerido}
                  onChange={(e) =>
                    setReglasForm({ ...reglasForm, canton_requerido: e.target.value })
                  }
                />
              </div>
              <div>
                <label className="label-field">
                  Parroquias priorizadas (separadas por coma)
                </label>
                <input
                  type="text"
                  className="input-field"
                  value={reglasForm.parroquias_texto}
                  onChange={(e) =>
                    setReglasForm({ ...reglasForm, parroquias_texto: e.target.value })
                  }
                />
              </div>
              <div>
                <label className="label-field">
                  Límite monetario 2 SBU (USD)
                </label>
                <input
                  type="number"
                  step="0.01"
                  className="input-field"
                  value={reglasForm.salario_basico_unificado}
                  onChange={(e) =>
                    setReglasForm({
                      ...reglasForm,
                      salario_basico_unificado: e.target.value,
                    })
                  }
                />
              </div>
              <div>
                <label className="label-field">
                  Margen adicional para "Requiere revisión adicional" (USD)
                </label>
                <input
                  type="number"
                  step="0.01"
                  className="input-field"
                  value={reglasForm.margen_revision_adicional}
                  onChange={(e) =>
                    setReglasForm({
                      ...reglasForm,
                      margen_revision_adicional: e.target.value,
                    })
                  }
                />
              </div>
              <div className="sm:col-span-2">
                <label className="label-field">Nota de demostración visible</label>
                <input
                  type="text"
                  className="input-field"
                  value={reglasForm.nota_simulacion}
                  onChange={(e) =>
                    setReglasForm({ ...reglasForm, nota_simulacion: e.target.value })
                  }
                />
              </div>
            </div>

            {derivForm && (
              <div className="grid gap-4 border-t border-stone-100 pt-4 sm:grid-cols-2">
                <div>
                  <label className="label-field">Coordinador/a que deriva (Ficha Derivación)</label>
                  <input
                    type="text"
                    className="input-field"
                    value={derivForm.coordinador_deriva}
                    onChange={(e) =>
                      setDerivForm({ ...derivForm, coordinador_deriva: e.target.value })
                    }
                  />
                </div>
                <div>
                  <label className="label-field">Institución receptora por defecto</label>
                  <input
                    type="text"
                    className="input-field"
                    value={derivForm.institucion_receptora}
                    onChange={(e) =>
                      setDerivForm({ ...derivForm, institucion_receptora: e.target.value })
                    }
                  />
                </div>
              </div>
            )}

            <button type="submit" className="btn-wine py-2.5 text-sm">
              Guardar Reglas de Preevaluación y Derivación
            </button>
          </form>

          {/* Materias y Procedimientos */}
          <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-sm space-y-4">
            <h2 className="text-lg font-extrabold text-stone-900">
              Materias Jurídicas y Tipos de Procedimientos
            </h2>
            <div className="space-y-3">
              {cfgAdmin.materias
                .filter((m) => m.es_competencia_familia === 1)
                .map((mat) => (
                  <div
                    key={mat.id}
                    className="grid gap-3 rounded-2xl border border-stone-200 p-3.5 sm:grid-cols-12 sm:items-center"
                  >
                    <div className="sm:col-span-3 font-bold text-stone-900">{mat.nombre}</div>
                    <div className="sm:col-span-7">
                      <input
                        type="text"
                        className="input-field py-2 text-xs"
                        value={(mat.procedimientos || []).join(", ")}
                        onChange={(e) => {
                          const procs = e.target.value.split(",").map((x) => x.trim());
                          setCfgAdmin((prev) => ({
                            ...prev,
                            materias: prev.materias.map((x) =>
                              x.id === mat.id ? { ...x, procedimientos: procs } : x
                            ),
                          }));
                        }}
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <button
                        type="button"
                        onClick={() => actualizarMateria(mat)}
                        className="btn-outline-wine w-full py-2 text-xs"
                      >
                        Guardar
                      </button>
                    </div>
                  </div>
                ))}
            </div>
          </div>

          {/* Preguntas Condicionales y Requisitos Documentales */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="space-y-4 rounded-3xl border border-stone-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-extrabold text-stone-900">
                Preguntas Condicionales
              </h2>
              <form onSubmit={agregarPregunta} className="space-y-2.5 rounded-2xl bg-stone-50 p-4">
                <select
                  className="input-field py-2 text-sm"
                  value={newPreg.materia_id}
                  onChange={(e) => setNewPreg({ ...newPreg, materia_id: e.target.value })}
                >
                  {cfgAdmin.materias
                    .filter((m) => m.es_competencia_familia === 1)
                    .map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.nombre}
                      </option>
                    ))}
                </select>
                <input
                  type="text"
                  className="input-field py-2 text-sm"
                  placeholder="Clave única (ej. tiene_acuerdo)"
                  value={newPreg.clave}
                  onChange={(e) => setNewPreg({ ...newPreg, clave: e.target.value })}
                />
                <input
                  type="text"
                  className="input-field py-2 text-sm"
                  placeholder="Texto de la pregunta"
                  value={newPreg.pregunta}
                  onChange={(e) => setNewPreg({ ...newPreg, pregunta: e.target.value })}
                />
                <input
                  type="text"
                  className="input-field py-2 text-sm"
                  placeholder="Opciones separadas por coma"
                  value={newPreg.opciones}
                  onChange={(e) => setNewPreg({ ...newPreg, opciones: e.target.value })}
                />
                <button type="submit" className="btn-wine w-full py-2 text-xs">
                  <Plus className="h-4 w-4" />
                  Agregar Pregunta
                </button>
              </form>

              <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
                {cfgAdmin.preguntas.map((p) => (
                  <div
                    key={p.id}
                    className="flex items-center justify-between gap-2 rounded-xl border border-stone-200 p-2.5"
                  >
                    <div>
                      <strong className="text-stone-900">{p.pregunta}</strong>
                      <div className="text-stone-500">
                        Clave: <code>{p.clave}</code> · Opciones: {p.opciones.join(" / ")}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={async () => {
                        await api.adminEliminarPregunta(p.id);
                        await cargarConfiguracion();
                        onConfigChanged?.();
                      }}
                      className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-4 rounded-3xl border border-stone-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-extrabold text-stone-900">
                Requisitos Documentales por Materia
              </h2>
              <form onSubmit={agregarRequisito} className="space-y-2.5 rounded-2xl bg-stone-50 p-4">
                <select
                  className="input-field py-2 text-sm"
                  value={newReq.materia_id}
                  onChange={(e) => setNewReq({ ...newReq, materia_id: e.target.value })}
                >
                  {cfgAdmin.materias
                    .filter((m) => m.es_competencia_familia === 1)
                    .map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.nombre}
                      </option>
                    ))}
                </select>
                <input
                  type="text"
                  className="input-field py-2 text-sm"
                  placeholder="Nombre del requisito"
                  value={newReq.nombre}
                  onChange={(e) => setNewReq({ ...newReq, nombre: e.target.value })}
                />
                <select
                  className="input-field py-2 text-sm"
                  value={newReq.categoria}
                  onChange={(e) => setNewReq({ ...newReq, categoria: e.target.value })}
                >
                  <option value="general">Documento General</option>
                  <option value="condicional">Documento Condicional</option>
                  <option value="revision_juridica">Requiere Revisión Jurídica</option>
                </select>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="text"
                    className="input-field py-2 text-xs"
                    placeholder="Clave pregunta (si aplica)"
                    value={newReq.condicion_pregunta_clave}
                    onChange={(e) =>
                      setNewReq({ ...newReq, condicion_pregunta_clave: e.target.value })
                    }
                  />
                  <input
                    type="text"
                    className="input-field py-2 text-xs"
                    placeholder="Valor esperado (ej. Sí)"
                    value={newReq.condicion_valor_esperado}
                    onChange={(e) =>
                      setNewReq({ ...newReq, condicion_valor_esperado: e.target.value })
                    }
                  />
                </div>
                <button type="submit" className="btn-wine w-full py-2 text-xs">
                  <Plus className="h-4 w-4" />
                  Agregar Requisito
                </button>
              </form>

              <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
                {cfgAdmin.requisitos.map((r) => (
                  <div
                    key={r.id}
                    className="flex items-center justify-between gap-2 rounded-xl border border-stone-200 p-2.5"
                  >
                    <div>
                      <strong className="text-stone-900">{r.nombre}</strong>
                      <div className="text-stone-500">
                        Categoría: <strong>{r.categoria}</strong>
                        {r.condicion_pregunta_clave &&
                          ` · Si ${r.condicion_pregunta_clave} = ${r.condicion_valor_esperado}`}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={async () => {
                        await api.adminEliminarRequisito(r.id);
                        await cargarConfiguracion();
                        onConfigChanged?.();
                      }}
                      className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Estados + Limpieza de datos demo */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-sm space-y-3">
              <h2 className="text-base font-extrabold text-stone-900">
                Estados de Solicitud Configurables
              </h2>
              <div className="flex flex-wrap gap-2">
                {cfgAdmin.estados.map((est) => (
                  <StatusBadge key={est.id} value={est.nombre} />
                ))}
              </div>
              <div className="flex gap-2 pt-2">
                <input
                  type="text"
                  className="input-field py-2 text-sm"
                  placeholder="Nuevo estado (ej. En mediación)"
                  value={newEstado}
                  onChange={(e) => setNewEstado(e.target.value)}
                />
                <button
                  type="button"
                  onClick={async () => {
                    if (!newEstado.trim()) return;
                    await api.adminCrearEstado({ nombre: newEstado });
                    setNewEstado("");
                    await cargarConfiguracion();
                  }}
                  className="btn-outline-wine py-2 text-xs"
                >
                  Agregar
                </button>
              </div>
            </div>

            <div className="rounded-3xl border border-rose-200 bg-rose-50/60 p-6 shadow-sm space-y-3">
              <h2 className="text-base font-extrabold text-rose-950">
                Gestión y Eliminación de Datos de Demostración
              </h2>
              <p className="text-xs text-rose-900">
                Para mantener la privacidad o preparar una nueva presentación académica, puedes eliminar
                las solicitudes agregadas manualmente o reiniciar toda la base de datos de prueba.
              </p>
              <div className="flex flex-wrap gap-3 pt-1">
                <button
                  type="button"
                  onClick={() => limpiarDemo(false)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-rose-400 bg-white px-4 py-2.5 text-xs font-bold text-rose-800 hover:bg-rose-100"
                >
                  <Trash2 className="h-4 w-4" />
                  Eliminar solicitudes no semilla
                </button>
                <button
                  type="button"
                  onClick={() => limpiarDemo(true)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-rose-700 px-4 py-2.5 text-xs font-bold text-white hover:bg-rose-800"
                >
                  <RefreshCw className="h-4 w-4" />
                  Reiniciar Base de Datos Demo
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
