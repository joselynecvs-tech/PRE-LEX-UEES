import { useEffect, useState } from "react";
import { api } from "./api/client";
import Navbar from "./components/Navbar";
import Footer from "./components/Footer";
import HomePage from "./pages/HomePage";
import SolicitudPage from "./pages/SolicitudPage";
import ConsultaPage from "./pages/ConsultaPage";
import AdminLoginPage from "./pages/AdminLoginPage";
import AdminPanelPage from "./pages/AdminPanelPage";

export default function App() {
  const [route, setRoute] = useState("inicio");
  const [config, setConfig] = useState(null);
  const [adminUser, setAdminUser] = useState(null);
  const [trackingPrefill, setTrackingPrefill] = useState(null);

  const loadConfig = () => {
    api
      .getPublicConfig()
      .then(setConfig)
      .catch(() => {});
  };

  useEffect(() => {
    loadConfig();
    api
      .adminMe()
      .then((res) => setAdminUser(res.admin))
      .catch(() => setAdminUser(null));
  }, []);

  const navigate = (nextRoute) => {
    setRoute(nextRoute);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleGoConsulta = (tracking) => {
    setTrackingPrefill(tracking);
    navigate("consulta");
  };

  const handleAdminLogout = async () => {
    await api.adminLogout();
    setAdminUser(null);
    navigate("inicio");
  };

  return (
    <div className="flex min-h-screen flex-col bg-stone-50">
      <Navbar route={route} navigate={navigate} />

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-8">
        {route === "inicio" && <HomePage navigate={navigate} config={config} />}

        {route === "solicitud" && (
          <SolicitudPage config={config} onGoConsulta={handleGoConsulta} />
        )}

        {route === "consulta" && <ConsultaPage initialTracking={trackingPrefill} />}

        {route === "admin" &&
          (adminUser ? (
            <AdminPanelPage
              admin={adminUser}
              onLogout={handleAdminLogout}
              onConfigChanged={loadConfig}
            />
          ) : (
            <AdminLoginPage onLoginSuccess={(u) => setAdminUser(u)} />
          ))}
      </main>

      <Footer navigate={navigate} />
    </div>
  );
}
