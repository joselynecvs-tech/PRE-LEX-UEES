export default function Footer({ navigate }) {
  return (
    <footer className="mt-12 border-t border-stone-200 bg-white py-8 text-sm text-stone-600">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div className="space-y-1">
          <p className="font-bold text-wine-800">
            PRE-LEX UEES · Simulador Académico de Preevaluación Socioeconómica y Documental
          </p>
          <p className="text-xs text-stone-500">
            Consultorio Jurídico Gratuito de la Universidad de Especialidades Espíritu Santo (UEES) · Guayaquil, Ecuador.
            La preevaluación preliminar no constituye admisión definitiva; esta depende de la revisión humana del consultorio.
          </p>
        </div>
        <div className="flex flex-wrap gap-4 text-xs font-semibold text-wine-800">
          <button type="button" onClick={() => navigate("inicio")} className="hover:underline">
            Inicio
          </button>
          <button type="button" onClick={() => navigate("solicitud")} className="hover:underline">
            Nueva Solicitud
          </button>
          <button type="button" onClick={() => navigate("consulta")} className="hover:underline">
            Consultar Estado
          </button>
          <button type="button" onClick={() => navigate("admin")} className="hover:underline">
            Administración
          </button>
        </div>
      </div>
    </footer>
  );
}
