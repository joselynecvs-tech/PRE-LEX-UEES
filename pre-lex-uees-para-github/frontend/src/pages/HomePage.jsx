import {
  ArrowRight,
  CheckCircle2,
  ClipboardList,
  FileSearch,
  FileUp,
  Info,
  Scale,
  ShieldCheck,
} from "lucide-react";

export default function HomePage({ navigate, config }) {
  const sbu = config?.reglas_preevaluacion?.salario_basico_unificado ?? 970;

  return (
    <div className="space-y-10">
      {/* Hero */}
      <section className="overflow-hidden rounded-3xl border border-wine-900/10 bg-white shadow-lg">
        <div className="grid gap-8 p-6 sm:p-10 lg:grid-cols-12 lg:items-center">
          <div className="space-y-5 lg:col-span-8">
            <div className="inline-flex items-center gap-2 rounded-full bg-wine-50 px-3.5 py-1.5 text-xs font-bold uppercase tracking-wide text-wine-800 ring-1 ring-wine-200">
              <Scale className="h-4 w-4" />
              Consultorio Jurídico Gratuito UEES · Guayaquil
            </div>

            <h1 className="text-3xl font-extrabold tracking-tight text-stone-900 sm:text-4xl lg:text-5xl">
              PRE-LEX <span className="text-wine-800">UEES</span>
            </h1>

            <p className="text-base leading-relaxed text-stone-700 sm:text-lg">
              Bienvenido al sistema de <strong>preevaluación socioeconómica y documental</strong> del
              Consultorio Jurídico Gratuito de la Universidad de Especialidades Espíritu Santo (UEES).
              Te ayudamos paso a paso, con un lenguaje claro y sin tecnicismos, a verificar si tu
              caso de <strong>Derecho de Familia</strong> puede recibir patrocinio jurídico gratuito y
              qué documentos necesitas preparar antes de tu cita.
            </p>

            {/* Aviso importante */}
            <div className="flex items-start gap-3 rounded-2xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
              <Info className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
              <div>
                <p className="font-bold">Aviso importante sobre la admisión</p>
                <p className="mt-0.5 leading-relaxed">
                  Esta preevaluación es únicamente referencial y <strong>no garantiza la admisión definitiva</strong>.
                  La aceptación final del patrocinio depende siempre de la revisión humana y verificación documental
                  realizada por el personal del Consultorio Jurídico Gratuito UEES.
                </p>
              </div>
            </div>

            <div className="flex flex-col gap-3 pt-2 sm:flex-row sm:items-center">
              <button
                type="button"
                onClick={() => navigate("solicitud")}
                className="btn-wine w-full py-4 text-base sm:w-auto sm:px-8 sm:text-lg"
              >
                SOLICITAR PATROCINIO GRATUITO
                <ArrowRight className="h-5 w-5" />
              </button>

              <button
                type="button"
                onClick={() => navigate("consulta")}
                className="btn-outline-wine w-full py-4 sm:w-auto"
              >
                <FileSearch className="h-5 w-5" />
                Consultar mi solicitud
              </button>
            </div>
          </div>

          <div className="flex flex-col items-center justify-center rounded-2xl bg-wine-800 p-8 text-center text-white lg:col-span-4">
            <img
              src="/uees-logo.png"
              alt="Universidad de Especialidades Espíritu Santo"
              className="h-32 w-32 rounded-2xl border-2 border-white/25 object-contain shadow-md"
            />
            <p className="mt-4 text-lg font-extrabold">Patrocinio Jurídico en Familia</p>
            <p className="mt-1 text-sm text-wine-100">
              Alimentos · Tenencia · Régimen de Visitas · Divorcios · Curador Especial · Recuperación de Menor
            </p>
            <div className="mt-4 w-full rounded-xl bg-wine-900/70 p-3 text-xs text-wine-100">
              Referencia de simulación vigente: Cantón Guayaquil (Parroquias priorizadas Tarqui y
              Ximena) · Ingreso límite: hasta 2 SBU (${Number(sbu).toFixed(0)} USD).
            </div>
          </div>
        </div>
      </section>

      {/* Procedimiento en 3 pasos */}
      <section className="space-y-5">
        <div className="text-center">
          <h2 className="text-2xl font-extrabold text-stone-900 sm:text-3xl">
            ¿Cómo funciona en 3 sencillos pasos?
          </h2>
          <p className="mt-1 text-sm text-stone-600 sm:text-base">
            No necesitas conocimientos legales previos. El sistema te guiará en cada pantalla.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-3">
          <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-wine-100 text-wine-800">
              <ClipboardList className="h-6 w-6" />
            </div>
            <div className="text-xs font-extrabold uppercase tracking-wider text-wine-700">
              Paso 1
            </div>
            <h3 className="mt-1 text-lg font-bold text-stone-900">
              Completa tu preevaluación
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-stone-600">
              Ingresa tus datos básicos, domicilio e ingresos mensuales para conocer de inmediato
              tu resultado preliminar según los criterios configurados.
            </p>
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-wine-100 text-wine-800">
              <FileUp className="h-6 w-6" />
            </div>
            <div className="text-xs font-extrabold uppercase tracking-wider text-wine-700">
              Paso 2
            </div>
            <h3 className="mt-1 text-lg font-bold text-stone-900">
              Sube tus PDFs y cuéntanos tu caso
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-stone-600">
              Adjunta tu cédula, cartas de recomendación y respaldos en PDF. Si no sabes el nombre
              legal de tu problema, nuestro triaje guiado te ayuda a identificarlo.
            </p>
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-wine-100 text-wine-800">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <div className="text-xs font-extrabold uppercase tracking-wider text-wine-700">
              Paso 3
            </div>
            <h3 className="mt-1 text-lg font-bold text-stone-900">
              Recibe tu checklist y haz seguimiento
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-stone-600">
              Obtén tu número único de solicitud, descarga tu <strong>Ficha Digital de Admisión en PDF</strong> y
              revisa cuándo fue agendada tu cita presencial.
            </p>
          </div>
        </div>
      </section>

      {/* Privacidad y acceso rápido */}
      <section className="grid gap-5 md:grid-cols-2">
        <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2 text-wine-800">
            <ShieldCheck className="h-5 w-5" />
            <h3 className="text-base font-bold">Privacidad y uso de datos</h3>
          </div>
          <p className="mt-2 text-sm leading-relaxed text-stone-600">
            Tus documentos PDF se almacenan de forma privada y únicamente pueden ser consultados por ti
            (con tu código de verificación y cédula) o por el personal administrativo autorizado del consultorio.
            Esta herramienta es una simulación académica: utiliza datos ficticios para pruebas.
          </p>
        </div>

        <div className="rounded-2xl border border-wine-200 bg-wine-50/70 p-6 shadow-sm">
          <h3 className="text-base font-bold text-wine-900">
            ¿Ya enviaste una solicitud?
          </h3>
          <p className="mt-1 text-sm text-stone-700">
            Consulta el estado de revisión de tus documentos, descarga tu Ficha Digital o revisa la fecha
            de tu primera cita presencial.
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => navigate("consulta")}
              className="btn-outline-wine py-2.5 text-sm"
            >
              Ir a Consulta de Estado
            </button>
            <span className="text-xs text-stone-600">
              Ejemplos demo: <code>PRELEX-2026-0001</code> / <code>UEES26</code>
            </span>
          </div>
        </div>
      </section>
    </div>
  );
}
