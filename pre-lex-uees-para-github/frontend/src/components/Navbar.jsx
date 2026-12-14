import { useState } from "react";
import { Menu, X, FileSearch, ShieldCheck, Home, FilePlus2 } from "lucide-react";

export default function Navbar({ route, navigate }) {
  const [open, setOpen] = useState(false);

  const items = [
    { key: "inicio", label: "Inicio", icon: Home },
    { key: "solicitud", label: "Solicitar Patrocinio", icon: FilePlus2 },
    { key: "consulta", label: "Consultar Estado", icon: FileSearch },
    { key: "admin", label: "Panel Administrativo", icon: ShieldCheck },
  ];

  const handleNav = (key) => {
    setOpen(false);
    navigate(key);
  };

  return (
    <header className="sticky top-0 z-40 border-b border-wine-900/15 bg-wine-800 text-white shadow-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
        <button
          type="button"
          onClick={() => handleNav("inicio")}
          className="flex items-center gap-3 text-left focus:outline-none"
        >
          <img
            src="/uees-logo.png"
            alt="Logo UEES"
            className="h-11 w-11 rounded-lg border border-white/25 bg-wine-800 object-cover shadow-sm"
          />
          <div>
            <div className="text-lg font-extrabold tracking-tight leading-none">
              PRE-LEX UEES
            </div>
            <div className="mt-0.5 text-xs font-medium text-wine-100">
              Consultorio Jurídico Gratuito · Guayaquil
            </div>
          </div>
        </button>

        {/* Desktop nav */}
        <nav className="hidden items-center gap-1.5 md:flex">
          {items.map((item) => {
            const Icon = item.icon;
            const active = route === item.key;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => handleNav(item.key)}
                className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition ${
                  active
                    ? "bg-white text-wine-900 shadow-sm"
                    : "text-wine-50 hover:bg-wine-700/80"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </nav>

        {/* Mobile menu button */}
        <button
          type="button"
          onClick={() => setOpen(!open)}
          aria-label="Abrir menú"
          className="rounded-xl p-2.5 text-white hover:bg-wine-700 md:hidden"
        >
          {open ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </div>

      {/* Mobile menu drawer */}
      {open && (
        <div className="border-t border-wine-700 bg-wine-900 px-4 py-3 md:hidden">
          <div className="flex flex-col gap-2">
            {items.map((item) => {
              const Icon = item.icon;
              const active = route === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => handleNav(item.key)}
                  className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left text-base font-semibold ${
                    active
                      ? "bg-white text-wine-900"
                      : "text-wine-50 hover:bg-wine-800"
                  }`}
                >
                  <Icon className="h-5 w-5" />
                  {item.label}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </header>
  );
}
