// src/App.jsx
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import Home from "./pages/Home";
import Login from "./pages/Login";
import Panel from "./pages/Panel";
import Pacientes from "./pages/Pacientes";
import Admin from "./pages/Admin";
import Psicologo from "./pages/Psicologo";
import DiarioEmocional from "./pages/DiarioEmocional";
import HistorialGrabaciones from "./pages/HistorialGrabaciones";
import Transcripciones from "./pages/Transcripciones";
// ⬇️ NUEVO
import SugerenciasCitas from "./pages/SugerenciasCitas";

import { getAccess } from "./services/auth";

// Guard sencillo: si no hay access token, manda a /login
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

        <Route
          path="/psicologo"
          element={
            <PrivateRoute>
              <Psicologo />
            </PrivateRoute>
          }
        />

        {/* Diario emocional */}
        <Route
          path="/diario"
          element={
            <PrivateRoute>
              <DiarioEmocional />
            </PrivateRoute>
          }
        />

        {/* Historial de grabaciones */}
        <Route
          path="/grabaciones"
          element={
            <PrivateRoute>
              <HistorialGrabaciones />
            </PrivateRoute>
          }
        />

        {/* Transcripciones */}
        <Route
          path="/transcripciones"
          element={
            <PrivateRoute>
              <Transcripciones />
            </PrivateRoute>
          }
        />

        {/* ⬇️ Sugerencias de horario */}
        <Route
          path="/sugerencias"
          element={
            <PrivateRoute>
              <SugerenciasCitas />
            </PrivateRoute>
          }
        />

        {/* Panel de administración (frontend propio) */}
        <Route
          path="/admin"
          element={
            <PrivateRoute>
              <Admin />
            </PrivateRoute>
          }
        />

        {/* Catch-all */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
