import { Check } from "lucide-react";

const STEPS = [
  { id: 1, label: "Datos Socioeconómicos" },
  { id: 2, label: "Preevaluación" },
  { id: 3, label: "Documentos PDF" },
  { id: 4, label: "Materia y Requisitos" },
  { id: 5, label: "Confirmación" },
];

export default function StepIndicator({ currentStep }) {
  return (
    <div className="mb-6 rounded-2xl border border-stone-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-5 gap-2">
        {STEPS.map((s) => {
          const done = currentStep > s.id;
          const active = currentStep === s.id;
          return (
            <div key={s.id} className="flex flex-col items-center text-center">
              <div
                className={`flex h-9 w-9 items-center justify-center rounded-full text-sm font-bold transition ${
                  done
                    ? "bg-emerald-600 text-white"
                    : active
                    ? "bg-wine-800 text-white ring-4 ring-wine-100"
                    : "bg-stone-100 text-stone-500"
                }`}
              >
                {done ? <Check className="h-4 w-4" /> : s.id}
              </div>
              <span
                className={`mt-1.5 text-[11px] leading-tight sm:text-xs ${
                  active
                    ? "font-bold text-wine-800"
                    : done
                    ? "font-semibold text-emerald-700"
                    : "text-stone-500"
                }`}
              >
                {s.label}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
