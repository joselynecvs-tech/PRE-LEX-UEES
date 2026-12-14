const ADMIN_TOKEN_KEY = "prelex_admin_token";

export function getAdminToken() {
  return localStorage.getItem(ADMIN_TOKEN_KEY) || "";
}

export function setAdminToken(token) {
  if (token) {
    localStorage.setItem(ADMIN_TOKEN_KEY, token);
  } else {
    localStorage.removeItem(ADMIN_TOKEN_KEY);
  }
}

async function request(url, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.admin) {
    const token = getAdminToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }
  const resp = await fetch(url, {
    credentials: "include",
    ...options,
    headers,
  });

  if (options.rawResponse) {
    if (!resp.ok) {
      let msg = "Error en la descarga.";
      try {
        const j = await resp.json();
        msg = j.error || msg;
      } catch {}
      throw new Error(msg);
    }
    return resp;
  }

  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const err = new Error(data.error || "Ocurrió un error al procesar la solicitud.");
    err.status = resp.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  getPublicConfig: () => request("/api/public/config"),
  preevaluar: (payload) =>
    request("/api/public/preevaluar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getChecklist: (materiaId, respuestasCondicionales) =>
    request("/api/public/checklist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        materia_id: materiaId,
        respuestas_condicionales: respuestasCondicionales,
      }),
    }),
  uploadStagingPdf: (tipoDocumento, file) => {
    const form = new FormData();
    form.append("tipo_documento", tipoDocumento);
    form.append("archivo", file);
    return request("/api/public/documentos/staging", {
      method: "POST",
      body: form,
    });
  },
  crearSolicitud: (payload) =>
    request("/api/public/solicitudes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  consultarEstado: (numeroSolicitud, verificacion) =>
    request("/api/public/consulta", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        numero_solicitud: numeroSolicitud,
        verificacion,
      }),
    }),
  reemplazarDocumentoPublico: (numeroSolicitud, docId, token, file) => {
    const form = new FormData();
    form.append("archivo", file);
    return request(
      `/api/public/solicitudes/${encodeURIComponent(numeroSolicitud)}/documentos/${docId}/reemplazar?token=${encodeURIComponent(token)}`,
      { method: "POST", body: form }
    );
  },
  recomendarConsultorios: (materiaId, codigoMateria, nombreMateria) =>
    request("/api/public/recomendar-consultorios", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        materia_id: materiaId,
        codigo_materia: codigoMateria,
        nombre_materia: nombreMateria,
      }),
    }),
  descargarFichaPublicaPdf: async (numeroSolicitud, token) => {
    const resp = await request(
      `/api/public/solicitudes/${encodeURIComponent(numeroSolicitud)}/ficha-pdf?token=${encodeURIComponent(token)}`,
      { rawResponse: true }
    );
    return resp.blob();
  },

  // Admin API
  adminLogin: async (username, password) => {
    const res = await request("/api/admin/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    setAdminToken(res.token);
    return res;
  },
  adminLogout: async () => {
    try {
      await request("/api/admin/logout", { method: "POST", admin: true });
    } finally {
      setAdminToken("");
    }
  },
  adminMe: () => request("/api/admin/me", { admin: true }),
  adminDashboard: () => request("/api/admin/dashboard", { admin: true }),
  adminSolicitudes: (q = "", estado = "Todos") => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (estado && estado !== "Todos") params.set("estado", estado);
    return request(`/api/admin/solicitudes?${params.toString()}`, { admin: true });
  },
  adminDetalleSolicitud: (id) => request(`/api/admin/solicitudes/${id}`, { admin: true }),
  adminRevisarDocumento: (docId, estadoRevision, observacion) =>
    request(`/api/admin/documentos/${docId}`, {
      method: "PATCH",
      admin: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ estado_revision: estadoRevision, observacion }),
    }),
  adminActualizarAdmision: (solId, payload) =>
    request(`/api/admin/solicitudes/${solId}/admision`, {
      method: "PATCH",
      admin: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  adminRegistrarCita: (solId, payload) =>
    request(`/api/admin/solicitudes/${solId}/cita`, {
      method: "POST",
      admin: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  adminDescargarDocBlob: async (docId) => {
    const resp = await request(`/api/admin/documentos/${docId}/descargar?inline=1`, {
      admin: true,
      rawResponse: true,
    });
    return resp.blob();
  },
  adminDescargarFichaBlob: async (solId) => {
    const resp = await request(`/api/admin/solicitudes/${solId}/ficha-pdf`, {
      admin: true,
      rawResponse: true,
    });
    return resp.blob();
  },
  adminGetConfig: () => request("/api/admin/configuracion", { admin: true }),
  adminSaveReglas: (payload) =>
    request("/api/admin/configuracion/reglas", {
      method: "PUT",
      admin: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  adminUpdateMateria: (id, payload) =>
    request(`/api/admin/configuracion/materias/${id}`, {
      method: "PUT",
      admin: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  adminCrearPregunta: (payload) =>
    request("/api/admin/configuracion/preguntas", {
      method: "POST",
      admin: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  adminEliminarPregunta: (id) =>
    request(`/api/admin/configuracion/preguntas/${id}`, {
      method: "DELETE",
      admin: true,
    }),
  adminCrearRequisito: (payload) =>
    request("/api/admin/configuracion/requisitos", {
      method: "POST",
      admin: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  adminEliminarRequisito: (id) =>
    request(`/api/admin/configuracion/requisitos/${id}`, {
      method: "DELETE",
      admin: true,
    }),
  adminCrearEstado: (payload) =>
    request("/api/admin/configuracion/estados", {
      method: "POST",
      admin: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  adminLimpiarNoSeed: () =>
    request("/api/admin/demo/limpiar-no-seed", { method: "POST", admin: true }),
  adminReiniciarBd: () =>
    request("/api/admin/demo/reiniciar-bd", { method: "POST", admin: true }),
};

export function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
