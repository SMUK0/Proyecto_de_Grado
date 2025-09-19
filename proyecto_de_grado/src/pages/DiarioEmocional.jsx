import { useEffect, useMemo, useState } from "react";
import { useLocation } from "react-router-dom";
import "../styles/home.css";
import { listEntries, createEntry, updateEntry, deleteEntry } from "../services/diario";

function useQuery() {
  const { search } = useLocation();
  return useMemo(() => new URLSearchParams(search), [search]);
}

export default function DiarioEmocional() {
  console.log("Render DiarioEmocional v2"); // <- para verificar que es ESTE componente
  const q = useQuery();
  const pacienteId = q.get("paciente_id") || localStorage.getItem("paciente_id") || "";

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
      if (selected && !data.find((e) => e.id === selected.id)) {
        setSelected(null);
        setForm({ titulo: "", contenido: "" });
      }
    } catch {
      setEntries([
        { id: 1, titulo: "Primera nota", contenido: "Ejemplo", creado: new Date().toISOString() },
      ]);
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
    setForm({ titulo: e.titulo || "", contenido: e.contenido || "" });
  };
  const onNew = () => { setSelected(null); setForm({ titulo: "", contenido: "" }); };

  const onSave = async () => {
    if (!pacienteId) { alert("Falta paciente_id"); return; }
    if (!form.titulo?.trim()) { alert("El título es obligatorio."); return; }
    setSaving(true);
    try {
      if (selected) {
        const updated = await updateEntry(selected.id, { titulo: form.titulo, contenido: form.contenido });
        setSelected(updated);
      } else {
        const created = await createEntry({ paciente: pacienteId, titulo: form.titulo, contenido: form.contenido });
        setSelected(created);
      }
      await load();
    } finally { setSaving(false); }
  };

  const onDelete = async () => {
    if (!selected) return;
    if (!confirm("¿Eliminar esta entrada?")) return;
    setSaving(true);
    try { await deleteEntry(selected.id); onNew(); await load(); }
    finally { setSaving(false); }
  };

  return (
    <div className="page">
      <div className="inner">
        <h2 className="section-title" style={{ textAlign: "left" }}>Diario emocional</h2>

        <div className="diario-toolbar">
          <input className="input diario-search" placeholder="Buscar" value={search}
                 onChange={(e) => setSearch(e.target.value)} />
          <div className="diario-actions">
            <button className="btn btn--ghost" onClick={onNew}>Nuevo</button>
            <button className="btn" onClick={onSave} disabled={saving}>
              {saving ? "Guardando…" : "Guardar"}
            </button>
            {selected && <button className="btn btn--ghost" onClick={onDelete}>Eliminar</button>}
          </div>
        </div>

        <div className="diario-grid">
          <aside className="diario-list">
            <div className="diario-list-title">Aquí están todas tus anotaciones</div>
            {loading ? <div className="loading">Cargando…</div> :
             entries.length === 0 ? <div className="muted">No hay entradas.</div> :
             <ul className="list">
               {entries.map((e) => (
                 <li key={e.id}
                     className={`list-item diario-item ${selected?.id === e.id ? "active" : ""}`}
                     onClick={() => onPick(e)}>
                   <div className="diario-item-title">{e.titulo || "(sin título)"}</div>
                   <div className="diario-item-meta">
                     {new Date(e.creado || e.fecha || e.created_at || e.updated_at)
                       .toLocaleString().replace(",", " ·")}
                   </div>
                 </li>
               ))}
             </ul>}
          </aside>

          <section className="diario-editor card">
            <input className="input diario-title" placeholder="Título"
                   value={form.titulo} onChange={(e) => setForm((f) => ({ ...f, titulo: e.target.value }))} />
            <textarea className="input diario-content" placeholder="Escribe aquí tu entrada…"
                      value={form.contenido} onChange={(e) => setForm((f) => ({ ...f, contenido: e.target.value }))} />
          </section>
        </div>
      </div>
    </div>
  );
}
