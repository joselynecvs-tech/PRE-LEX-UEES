import { useState } from "react";
import { AlertCircle, KeyRound, Lock, ShieldCheck } from "lucide-react";
import { api } from "../api/client";

export default function AdminLoginPage({ onLoginSuccess }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.adminLogin(username, password);
      onLoginSuccess(res.admin);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const usarCredencialesDemo = () => {
    setUsername("admin");
    setPassword("Admin123!");
  };

  return (
    <div className="mx-auto max-w-md py-6">
      <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-md sm:p-8">
        <div className="flex flex-col items-center text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-wine-800 text-white shadow-sm">
            <ShieldCheck className="h-7 w-7" />
          </div>
          <h1 className="mt-4 text-2xl font-extrabold text-stone-900">
            Acceso Administrativo
          </h1>
          <p className="mt-1 text-sm text-stone-600">
            Entorno reservado para el personal del Consultorio Jurídico Gratuito UEES.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="label-field">Usuario</label>
            <input
              type="text"
              className="input-field"
              placeholder="admin"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
            />
          </div>
          <div>
            <label className="label-field">Contraseña</label>
            <input
              type="password"
              className="input-field"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
            />
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-semibold text-rose-800">
              <AlertCircle className="h-4 w-4 shrink-0" />
              {error}
            </div>
          )}

          <button type="submit" disabled={loading} className="btn-wine w-full">
            <Lock className="h-4 w-4" />
            {loading ? "Verificando..." : "Iniciar Sesión"}
          </button>
        </form>

        <div className="mt-6 rounded-2xl border border-wine-200 bg-wine-50 p-4 text-xs text-stone-700">
          <div className="flex items-center gap-1.5 font-bold text-wine-900">
            <KeyRound className="h-4 w-4" />
            Credenciales de demostración (solo simulación)
          </div>
          <p className="mt-1.5">
            Usuario: <code className="rounded bg-white px-1.5 py-0.5 font-bold">admin</code>
            <br />
            Contraseña: <code className="rounded bg-white px-1.5 py-0.5 font-bold">Admin123!</code>
          </p>
          <button
            type="button"
            onClick={usarCredencialesDemo}
            className="mt-2 font-bold text-wine-800 hover:underline"
          >
            Rellenar credenciales demo
          </button>
        </div>
      </div>
    </div>
  );
}
