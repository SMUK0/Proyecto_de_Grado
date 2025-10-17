// src/pages/SugerenciasCitas.jsx
import { useMemo, useState } from "react";
import "../styles/home.css";

// Genera rangos de 1h: 08:00–09:00 ... 20:00–21:00
function buildHourRanges(start = 8, end = 21) { 
  const out = [];
  for (let h = start; h < end; h++) {
    const h1 = String(h).padStart(2, "0");
    const h2 = String(h + 1).padStart(2, "0");
    out.push({ start: `${h1}:00`, end: `${h2}:00` });
  }
  return out;
}

const WEEK = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"]; // agrega "Domingo" si lo necesitas

export default function SugerenciasCitas() {
  // set de claves seleccionadas "dayIdx-08:00"
  const [suggestedSlots, setSuggestedSlots] = useState(new Set());

  const ranges = useMemo(() => buildHourRanges(8, 21), []);

  const keyFor = (dayIdx, start) => `${dayIdx}-${start}`;

  const toggleCell = (dayIdx, start) => {
    const k = keyFor(dayIdx, start);
    const next = new Set(suggestedSlots);
    if (next.has(k)) next.delete(k);
    else next.add(k);
    setSuggestedSlots(next);
  };

  const generarSugerencias = () => {
    // demo: algunas celdas marcadas
    const demo = [
      keyFor(0, "09:00"),
      keyFor(1, "11:00"),
      keyFor(2, "15:00"),
      keyFor(3, "10:00"),
      keyFor(4, "13:00"),
      keyFor(5, "12:00"),
    ];
    setSuggestedSlots(new Set(demo));
  };

  const aprobarSeleccionadas = () => {
    alert(`Aprobadas ${suggestedSlots.size} sugerencias.`);
  };

  return (
    <div className="site-container">
      <h1>Psicólogo</h1>

      <div className="card card--glass" style={{ padding: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <h2 style={{ margin: 0 }}>Mis citas</h2>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="btn btn--ghost" onClick={generarSugerencias}>
              Generar citas sugeridas
            </button>
            <button className="btn btn--ghost" onClick={aprobarSeleccionadas}>
              Aprobar citas sugeridas
            </button>
            <a className="btn btn--ghost" href="http://127.0.0.1:8000/admin/api/cita/" target="_blank" rel="noreferrer">
              Editar citas
            </a>
          </div>
        </div>

        {/* Cabecera */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: `160px repeat(${WEEK.length}, 1fr)`,
            gap: 12,
            marginTop: 12,
          }}
        >
          <HeaderCell>Horario</HeaderCell>
          {WEEK.map((d) => (
            <HeaderCell key={d}>{d}</HeaderCell>
          ))}

          {/* Filas con rango “08:00 a 09:00”, etc. */}
          {ranges.map(({ start, end }) => (
            <Row
              key={start}
              label={`${start} a ${end}`}
              start={start}
              days={WEEK}
              selected={suggestedSlots}
              onToggle={toggleCell}
            />
          ))}
        </div>
      </div>
    </div>
  );
}

/* ===========================================
   Subcomponentes
   =========================================== */

function HeaderCell({ children }) {
  return (
    <div
      className="card"
      style={{
        padding: "10px 12px",
        fontWeight: 800,
        textAlign: "left",
        background: "linear-gradient(180deg, #0f1b30, #0c1528)",
      }}
    >
      {children}
    </div>
  );
}

function Row({ label, start, days, selected, onToggle }) {
  return (
    <>
      {/* Columna de horario con el rango */}
      <div
        className="card"
        style={{
          padding: "10px 12px",
          fontWeight: 700,
          background: "linear-gradient(180deg, #0f1b30, #0c1528)",
        }}
      >
        {label}
      </div>

      {/* Celdas por día */}
      {days.map((_, dayIdx) => {
        const k = `${dayIdx}-${start}`;
        const isSel = selected.has(k);
        return (
          <button
            key={k}
            className="card"
            onClick={() => onToggle(dayIdx, start)}
            style={{
              padding: 10,
              textAlign: "left",
              border: "1px solid rgba(255,255,255,.10)",
              background: isSel
                ? "linear-gradient(180deg, rgba(134,224,214,.12), rgba(255,255,255,.04))"
                : "linear-gradient(180deg, #0e1930, #0c1528)",
              outline: "none",
              cursor: "pointer",
            }}
            title={isSel ? "Sugerencia seleccionada" : "Seleccionar sugerencia"}
          >
            {isSel ? (
              <span className="badge" style={{ fontSize: ".8rem" }}>
                sugerido
              </span>
            ) : (
              <span className="muted" style={{ fontSize: ".8rem" }}>
                —
              </span>
            )}
          </button>
        );
      })}
    </>
  );
}
