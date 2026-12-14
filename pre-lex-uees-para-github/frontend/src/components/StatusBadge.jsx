const COLOR_MAP = {
  Pendiente: "bg-amber-100 text-amber-900 border-amber-300",
  "En revisión": "bg-sky-100 text-sky-900 border-sky-300",
  "Documentación incompleta": "bg-orange-100 text-orange-900 border-orange-300",
  Aprobada: "bg-emerald-100 text-emerald-900 border-emerald-300",
  "Cita programada": "bg-wine-100 text-wine-900 border-wine-300",
  Rechazada: "bg-rose-100 text-rose-900 border-rose-300",

  Recibido: "bg-slate-100 text-slate-800 border-slate-300",
  Aprobado: "bg-emerald-100 text-emerald-900 border-emerald-300",
  Ilegible: "bg-orange-100 text-orange-900 border-orange-300",
  Incorrecto: "bg-rose-100 text-rose-900 border-rose-300",

  favorable: "bg-emerald-100 text-emerald-900 border-emerald-300",
  revision_adicional: "bg-amber-100 text-amber-900 border-amber-300",
  no_cumple: "bg-rose-100 text-rose-900 border-rose-300",
};

export default function StatusBadge({ value, className = "" }) {
  const style =
    COLOR_MAP[value] || "bg-stone-100 text-stone-800 border-stone-300";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-3 py-1 text-xs font-bold ${style} ${className}`}
    >
      {value}
    </span>
  );
}
