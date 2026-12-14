import { useState } from "react";
import {
  AlertCircle,
  Calendar,
  CheckCircle2,
  Download,
  FileText,
  Lock,
  Search,
  Upload,
} from "lucide-react";
import { api, triggerBlobDownload } from "../api/client";
import StatusBadge from "../components/StatusBadge";

export default function ConsultaPage({ initialTracking }) {
  const [numero, setNumero] = useState(initialTracking?.numero || "");
  const [verificacion, setVerificacion] = useState(initialTracking?.verificacion || "");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [resultado, setResultado] = useState(null);
  const [uploadingDocId, setUploadingDocId] = useState(null);
  const [msgOk, setMsgOk] = useState("");

  const consultar = async (numArg, verArg) => {
    const n = (numArg ?? numero).trim();
    const v = (verArg ?? verificacion).trim();
    if (!n || !v) {
      setError("Ingrese su número de solicitud y su cédula o código de verificación.");
      return;
    }
    setLoading(true);
    setError("");
    setMsgOk("");
    try {
      const res = await api.consultarEstado(n, v);
      setResultado(res);
    } catch (e) {
      setResultado(null);
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    consultar();
  };

  const cargarDemo = (n, v) => {
    setNumero(n);
    setVerificacion(v);
    consultar(n, v);
  };

  const descargarFicha = async () => {
    if (!resultado) return;
    try {
      const num = resultado.detalle.solicitud.numero_solicitud;
      const blob = await api.descargarFichaPublicaPdf(num, resultado.access_token);
      triggerBlobDownload(blob, `Ficha_Admision_${num}.pdf`);
    } catch (e) {
      setError(e.message);
    }
  };

  const descargarDocPropio = async (doc) => {
    if (!resultado) return;
    try {
      const num = resultado.detalle.solicitud.numero_solicitud;
      const url = `/api/public/solicitudes/${encodeURIComponent(num)}/documentos/${doc.id}?token=${encodeURIComponent(resultado.access_token)}`;
      const resp = await fetch(url);
      if (!resp.ok) throw new Error("No se pudo descargar el documento.");
      const blob = await resp.blob();
      triggerBlobDownload(blob, doc.nombre_original);
    } catch (e) {
      setError(e.message);
    }
  };

  const reemplazarDoc = async (docId, file) => {
    if (!file || !resultado) return;
    setUploadingDocId(docId);
    setError("");
    setMsgOk("");
    try {
      const num = resultado.detalle.solicitud.numero_solicitud;
      const res = await api.reemplazarDocumentoPublico(
        num,
        docId,
        resultado.access_token,
        file
      );
      setResultado({ ...resultado, detalle: res.detalle });
      setMsgOk("Documento corregido cargado con éxito. Pasó a revisión del consultorio.");
    } catch (e) {
      setError(e.message);
    } finally {
      setUploadingDocId(null);
    }
  };

  const det = resultado?.detalle;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex items-start gap-3">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-wine-100 text-wine-800">
            <Lock className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-2xl font-extrabold text-stone-900">
              Consulta Segura de Solicitud
            </h1>
            <p className="mt-1 text-sm text-stone-600">
              Para proteger tus datos y documentos privados, ingresa tu <strong>código de solicitud</strong> junto
              con tu <strong>número de cédula</strong> o <strong>código de verificación</strong>.
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="mt-6 grid gap-4 sm:grid-cols-3">
          <div>
            <label className="label-field">Código de Solicitud</label>
            <input
              type="text"
              className="input-field uppercase"
              placeholder="Ej. PRELEX-2026-0001"
              value={numero}
              onChange={(e) => setNumero(e.target.value)}
            />
          </div>
          <div>
            <label className="label-field">Cédula o Código de Verificación</label>
            <input
              type="text"
              className="input-field"
              placeholder="Ej. 0912345675 o UEES26"
              value={verificacion}
              onChange={(e) => setVerificacion(e.target.value)}
            />
          </div>
          <div className="flex items-end">
            <button type="submit" disabled={loading} className="btn-wine w-full py-3">
              <Search className="h-5 w-5" />
              {loading ? "Buscando..." : "Consultar"}
            </button>
          </div>
        </form>

        <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-stone-100 pt-4 text-xs text-stone-600">
          <span className="font-semibold">Probar casos ficticios demo:</span>
          <button
            type="button"
            onClick={() => cargarDemo("PRELEX-2026-0001", "UEES26")}
            className="rounded-lg bg-wine-50 px-2.5 py-1 font-semibold text-wine-800 hover:bg-wine-100"
          >
            PRELEX-2026-0001 (Cita programada)
          </button>
          <button
            type="button"
            onClick={() => cargarDemo("PRELEX-2026-0002", "LEX482")}
            className="rounded-lg bg-orange-50 px-2.5 py-1 font-semibold text-orange-800 hover:bg-orange-100"
          >
            PRELEX-2026-0002 (Doc. Ilegible para corregir)
          </button>
        </div>

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm font-medium text-rose-900">
            <AlertCircle className="h-5 w-5 shrink-0" />
            {error}
          </div>
        )}
        {msgOk && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-sm font-medium text-emerald-900">
            <CheckCircle2 className="h-5 w-5 shrink-0" />
            {msgOk}
          </div>
        )}
      </div>

      {det && (
        <div className="space-y-6">
          {/* Resumen estado y descarga PDF */}
          <div className="rounded-3xl border border-wine-200 bg-white p-6 shadow-sm">
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-wine-700">
                  Expediente {det.solicitud.numero_solicitud}
                </div>
                <h2 className="mt-1 text-xl font-extrabold text-stone-900">
                  {det.usuario.nombres_apellidos}
                </h2>
                <p className="text-sm text-stone-600">
                  Causa / Materia: <strong>{det.materia.nombre}</strong>
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-3">
                <StatusBadge value={det.solicitud.estado} className="px-4 py-1.5 text-sm" />
                <button
                  type="button"
                  onClick={descargarFicha}
                  className="btn-wine py-2.5 px-4 text-sm"
                >
                  <Download className="h-4 w-4" />
                  Descargar Ficha Digital (PDF)
                </button>
              </div>
            </div>

            {det.solicitud.observaciones_solicitante && (
              <div className="mt-4 rounded-xl border border-sky-200 bg-sky-50 p-3.5 text-sm text-sky-950">
                <strong>Comunicado del Consultorio:</strong> {det.solicitud.observaciones_solicitante}
              </div>
            )}

            {det.solicitud.motivo_rechazo && (
              <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-950">
                <strong>Motivo registrado de no admisión:</strong> {det.solicitud.motivo_rechazo}
              </div>
            )}
          </div>

          {/* Cita presencial */}
          {det.cita && (
            <div className="rounded-3xl border-2 border-wine-700 bg-wine-50 p-6 shadow-sm">
              <div className="flex items-center gap-2 text-wine-900">
                <Calendar className="h-6 w-6" />
                <h3 className="text-lg font-extrabold">Cita Presencial Programada</h3>
              </div>
              <div className="mt-3 grid gap-3 text-sm sm:grid-cols-3">
                <div className="rounded-xl bg-white p-3">
                  <span className="block text-xs text-stone-500">Fecha y Hora</span>
                  <strong className="text-base text-wine-900">
                    {det.cita.fecha} · {det.cita.hora}
                  </strong>
                </div>
                <div className="rounded-xl bg-white p-3 sm:col-span-2">
                  <span className="block text-xs text-stone-500">Lugar</span>
                  <strong className="text-stone-900">{det.cita.lugar}</strong>
                </div>
              </div>
              {(det.cita.instrucciones || det.cita.observaciones) && (
                <div className="mt-3 rounded-xl bg-white p-3.5 text-sm text-stone-700">
                  {det.cita.instrucciones && (
                    <p>
                      <strong>Instrucciones:</strong> {det.cita.instrucciones}
                    </p>
                  )}
                  {det.cita.observaciones && (
                    <p className="mt-1">
                      <strong>Observaciones:</strong> {det.cita.observaciones}
                    </p>
                  )}
                  <p className="mt-2 text-xs font-semibold text-wine-800">
                    Recuerde descargar y llevar su Ficha Digital de Admisión el día de su cita.
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Documentos cargados y posibilidad de corregir */}
          <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-sm">
            <h3 className="text-lg font-extrabold text-stone-900">
              Estado de Documentos Cargados
            </h3>
            <div className="mt-4 divide-y divide-stone-100">
              {det.documentos.map((doc) => {
                const requiereCorreccion =
                  doc.estado_revision === "Ilegible" || doc.estado_revision === "Incorrecto";
                return (
                  <div
                    key={doc.id}
                    className="flex flex-col justify-between gap-3 py-3.5 sm:flex-row sm:items-center"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <FileText className="h-4 w-4 text-wine-700" />
                        <span className="font-bold text-stone-900">
                          {doc.etiqueta_documento}
                        </span>
                        <StatusBadge value={doc.estado_revision} />
                      </div>
                      <p className="mt-0.5 text-xs text-stone-500">
                        Archivo: {doc.nombre_original} ({(doc.tamano_bytes / 1024).toFixed(1)} KB)
                      </p>
                      {doc.observacion && (
                        <p className="mt-1 text-xs font-medium text-orange-800">
                          Observación: {doc.observacion}
                        </p>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => descargarDocPropio(doc)}
                        className="rounded-xl border border-stone-300 px-3 py-2 text-xs font-bold text-stone-700 hover:bg-stone-50"
                      >
                        Ver / Descargar
                      </button>
                      {requiereCorreccion && (
                        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-wine-800 px-3.5 py-2 text-xs font-bold text-white hover:bg-wine-900">
                          <Upload className="h-3.5 w-3.5" />
                          {uploadingDocId === doc.id
                            ? "Subiendo..."
                            : "Subir PDF corregido"}
                          <input
                            type="file"
                            accept="application/pdf,.pdf"
                            className="hidden"
                            onChange={(e) =>
                              reemplazarDoc(doc.id, e.target.files?.[0])
                            }
                          />
                        </label>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Checklist personalizado + Preevaluación */}
          <div className="grid gap-6 md:grid-cols-2">
            <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-sm">
              <h3 className="text-base font-extrabold text-stone-900">
                Resultado de Preevaluación
              </h3>
              <div className="mt-2">
                <StatusBadge value={det.evaluacion.resultado} />
              </div>
              <p className="mt-2 text-sm text-stone-700">{det.evaluacion.explicacion}</p>
              <p className="mt-2 text-xs text-stone-500">
                Ingresos declarados: ${Number(det.evaluacion.ingresos_mensuales || 0).toFixed(2)} USD ·
                Dependientes: {det.evaluacion.numero_dependientes}
              </p>
            </div>

            <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-sm">
              <h3 className="text-base font-extrabold text-stone-900">
                Checklist de Requisitos Generado
              </h3>
              <ul className="mt-3 space-y-2 text-sm">
                {(det.checklist?.todos || []).map((req) => (
                  <li key={req.id} className="rounded-xl bg-stone-50 p-2.5">
                    <div className="font-semibold text-stone-900">{req.nombre}</div>
                    <div className="text-xs text-wine-700 font-semibold">
                      {req.categoria === "general"
                        ? "Documento General"
                        : req.categoria === "condicional"
                        ? "Documento Condicional"
                        : "Requiere Revisión Jurídica"}
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
