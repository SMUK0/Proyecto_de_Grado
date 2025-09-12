// src/App.jsx
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Panel from "./pages/Panel";
import Pacientes from "./pages/Pacientes"; // ⬅️ agregado
import { getAccess } from "./services/auth";

function PrivateRoute({ children }) {
  return getAccess() ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Lo que ya tenías */}
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route
          path="/panel"
          element={
            <PrivateRoute>
              <Panel />
            </PrivateRoute>
          }
        />

        {/* ⬇️ Agregado: módulo de Pacientes (protegido) */}
        <Route
          path="/pacientes"
          element={
            <PrivateRoute>
              <Pacientes />
            </PrivateRoute>
          }
        />

        {/* ⬇️ Agregado: placeholder del Diario (protegido) */}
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

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
