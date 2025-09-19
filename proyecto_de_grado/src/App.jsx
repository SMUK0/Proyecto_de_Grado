// src/App.jsx
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Panel from "./pages/Panel";
import Pacientes from "./pages/Pacientes";
import Admin from "./pages/Admin"; // ⬅️ nuevo
import { getAccess } from "./services/auth";

function PrivateRoute({ children }) {
  return getAccess() ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Rutas públicas */}
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />

        {/* Rutas privadas */}
        <Route
          path="/panel"
          element={
            <PrivateRoute>
              <Panel />
            </PrivateRoute>
          }
        />

        <Route
          path="/pacientes"
          element={
            <PrivateRoute>
              <Pacientes />
            </PrivateRoute>
          }
        />

        {/* Panel de administración (en español y mejorado) */}
        <Route
          path="/admin"
          element={
            <PrivateRoute>
              <Admin />
            </PrivateRoute>
          }
        />

        {/* Placeholder del Diario (HU #15) */}
        <Route
          path="/diario"
          element={
            <PrivateRoute>
              <div className="container" style={{ marginTop: 24 }}>
                <h2>Diario emocional</h2>
                <p>Pantalla en construcción.</p>
              </div>
            </PrivateRoute>
          }
        />

        {/* Catch-all */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
