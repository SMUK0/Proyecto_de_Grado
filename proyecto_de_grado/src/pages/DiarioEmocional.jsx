// src/pages/DiarioEmocional.jsx
import { useEffect, useMemo, useState } from "react";
import { useLocation } from "react-router-dom";
import "../styles/home.css";
import { listEntries, createEntry, updateEntry, deleteEntry } from "../services/diario";

function useQuery() {
  const { search } = useLocation();
  return useMemo(() => new URLSearchParams(search), [search]);
}

export default function DiarioEmocional() {
  const q = useQuery();
  const pacienteIdFromQuery = q.get("paciente_id");
  // Persistimos el paciente_id para futuros POST si el mapping User->Paciente aún no está
  const initialPid = useMemo(() => {
    if (pacienteIdFromQuery) localStorage.setItem("paciente_id", pacienteIdFromQuery);
    return pacienteIdFromQuery || localStorage.getItem("paciente_id") || "";
  }, [pacienteIdFromQuery]);

  const pacienteId = initialPid;

  const [entries, setEntries] = useState([]);
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState(null);
  const [form, setForm] = useState({ titulo: "", contenido: "" });
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const data = await listEntries(pacienteId, search);
      setEntries(data);
      // si el seleccionado ya no existe en la nueva lista, limpiamos
      if (selected && !data.find((e) => (e.id ?? e.id_diario ?? e.pk) === (selected.id ?? selected.id_diario ?? selected.pk))) {
        setSelected(null);
        setForm({ titulo: "", contenido: "" });
      }
    } catch {
      setEntries([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!pacienteId) return;
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pacienteId, search]);

  const onPick = (e) => {
    setSelected(e);
    setForm({
      titulo: e.titulo || e.titulo_dia || "",
      contenido: e.contenido || e.descripcion || "",
    });
  };

  const onNew = () => {
    setSelected(null);
    setForm({ titulo: "", contenido: "" });
  };

  const onSave = async () => {
    if (!pacienteId) { alert("Falta paciente_id"); return; }
    if (!form.titulo?.trim()) { alert("El título es obligatorio."); return; }
    setSaving(true);
    try {
      if (selected) {
        // actualizar existente
        const updated = await updateEntry(selected.id ?? selected.id_diario ?? selected.pk, {
          titulo: form.titulo,
          contenido: form.contenido,
        });
        // actualizamos en memoria
        setEntries(prev =>
          prev.map(it =>
            (it.id ?? it.id_diario ?? it.pk) === (selected.id ?? selected.id_diario ?? selected.pk)
              ? { ...it, ...updated }
              : it
          )
        );
        setSelected(updated);
      } else {
        // crear nueva (optimista + sync)
        const payload = { paciente: pacienteId, titulo: form.titulo, contenido: form.contenido };
        const created = await createEntry(payload);

        // 1) metemos al inicio para verlo al instante
        setEntries(prev => [{ ...created }, ...prev]);
        // 2) lo seleccionamos
        setSelected(created);
        // 3) luego sincronizamos con el backend
        load();
      }
    } catch (e) {
      alert(e.message || "No se pudo guardar.");
    } finally {
      setSaving(false);
    }
  };

  const onDelete = async () => {
    if (!selected) return;
    if (!confirm("¿Eliminar esta entrada?")) return;
    setSaving(true);
    try {
      await deleteEntry(selected.id ?? selected.id_diario ?? selected.pk);
      // sacamos del estado sin recargar todo
      setEntries(prev => prev.filter(it => (it.id ?? it.id_diario ?? it.pk) !== (selected.id ?? selected.id_diario ?? selected.pk)));
      onNew();
    } catch (e) {
      alert(e.message || "No se pudo eliminar.");
    } finally {
      setSaving(false);
    }
  };

  const fmtDate = (e) => {
    const iso = e.creado || e.fecha || e.created_at || e.updated_at;
    if (!iso) return "";
    const d = new Date(iso);
    return d.toLocaleDateString() + " - " + d.toLocaleTimeString();
    // Si quieres sin segundos: d.toLocaleTimeString([], {hour:"2-digit", minute:"2-digit"})
  };

  return (
    <div className="page">
      <div className="inner">
        <h2 className="section-title" style={{ textAlign: "left" }}>Diario emocional</h2>

        <div className="diario-toolbar">
          <input
            className="input diario-search"
            placeholder="Buscar"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <div className="diario-actions">
            <button className="btn btn--ghost" onClick={onNew}>Nuevo</button>
            <button className="btn" onClick={onSave} disabled={saving}>
              {saving ? "Guardando…" : "Guardar"}
            </button>
            {selected && (
              <button className="btn btn--ghost" onClick={onDelete} disabled={saving}>
                Eliminar
              </button>
            )}
          </div>
        </div>

        <div className="diario-grid">
          <aside className="diario-list">
            <div className="diario-list-title">Aquí están todas tus anotaciones</div>
            {loading ? (
              <div className="loading">Cargando…</div>
            ) : entries.length === 0 ? (
              <div className="muted">No hay entradas.</div>
            ) : (
              <ul className="list">
                {entries.map((e) => {
                  const key = e.id ?? e.id_diario ?? e.pk;
                  const title = (e.titulo || e.titulo_dia || "").trim();
                  return (
                    <li
                      key={key}
                      className={`list-item diario-item ${selected && (selected.id ?? selected.id_diario ?? selected.pk) === key ? "active" : ""}`}
                      onClick={() => onPick(e)}
                    >
                      <div className="diario-item-title">
                        {title || "(sin título)"}
                      </div>
                      <div className="diario-item-meta">
                        {fmtDate(e)}
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}
          </aside>

          <section className="diario-editor card">
            <input
              className="input diario-title"
              placeholder="Título"
              value={form.titulo}
              onChange={(e) => setForm((f) => ({ ...f, titulo: e.target.value }))}
            />
            <textarea
              className="input diario-content"
              placeholder="Escribe aquí tu entrada…"
              value={form.contenido}
              onChange={(e) => setForm((f) => ({ ...f, contenido: e.target.value }))}
            />
          </section>
        </div>
      </div>
    </div>
  );
}
