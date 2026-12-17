import { useAlertaOperacion } from '../../contexto/AlertaOperacionContext';
import React, { useEffect, useState } from 'react';
import type { Auditoria } from "./tipos";
import { apiFetch } from '../../api/client';
import { descargarCSV } from '../../utils/exportarCsv';
import { descargarPDF } from '../../utils/exportarPdf';
import { ConfirmExportDialog, type FormatoExportacion } from '../../components/ui/confirmExportDialog';
import { ExportIcon } from '../../components/icons/ExportIcon';
import { Paginacion } from '../../components/ui/paginacion';
import { usePaginacion } from '../../components/ui/usePaginacion';
import '../../styles/formularioAlta.css';

const formatDate = (dateStr?: string | null) => {
  if (!dateStr) return "No aplica";
  try {
    const d = new Date(dateStr);
    return isNaN(d.getTime())
      ? dateStr
      : d.toLocaleString('es-AR', {
          year: 'numeric',
          month: '2-digit',
          day: '2-digit',
          hour: '2-digit',
          minute: '2-digit',
        });
  } catch {
    return dateStr;
  }
};

const getBadgeClass = (accion?: string) => {
  switch (accion?.toUpperCase()) {
    case 'CREAR':
      return 'badge-status crear';
    case 'MODIFICAR':
      return 'badge-status modificar';
    case 'ELIMINAR':
      return 'badge-status eliminar';
    default:
      return 'badge-status';
  }
};

export const ListadoAuditoria: React.FC = () => {
  const { mostrarError } = useAlertaOperacion();
  const [auditorias, setAuditorias] = useState<Auditoria[]>([]);
  const [loading, setLoading] = useState(true);
  const [exportando, setExportando] = useState(false);
  const [dialogExportarAbierto, setDialogExportarAbierto] = useState(false);

  const [busqueda, setBusqueda] = useState('');
  const [filtroAccion, setFiltroAccion] = useState<string>('TODAS');
  const [filtroTabla, setFiltroTabla] = useState<string>('TODAS');

  useEffect(() => {
    let ignore = false;
    async function load() {
      try {
        const res = await apiFetch(`/auditoria/`);
        if (res.ok) {
          const data = await res.json();
          if (!ignore) setAuditorias(data);
        } else {
          if (!ignore) setAuditorias([]);
        }
      } catch {
        if (!ignore) setAuditorias([]);
      } finally {
        if (!ignore) setLoading(false);
      }
    }
    load();
    return () => {
      ignore = true;
    };
  }, []);

  const tablasDisponibles = Array.from(
    new Set(auditorias.map((a) => a.tabla).filter(Boolean))
  ).sort();

  const auditoriasFiltradas = auditorias.filter((a) => {
    const term = busqueda.toLowerCase().trim();
    const accionUpper = (a.accion ?? '').toUpperCase();
    const tablaStr = a.tabla ?? '';
    const matchBusqueda =
      !term ||
      tablaStr.toLowerCase().includes(term) ||
      accionUpper.toLowerCase().includes(term) ||
      a.campo?.toLowerCase().includes(term) ||
      a.valor_previo?.toLowerCase().includes(term) ||
      a.valor_posterior?.toLowerCase().includes(term) ||
      a.usuario_nombre?.toLowerCase().includes(term) ||
      String(a.registro_id).includes(term);

    const matchAccion =
      filtroAccion === 'TODAS' ||
      accionUpper === filtroAccion.toUpperCase();

    const matchTabla =
      filtroTabla === 'TODAS' ||
      tablaStr.toLowerCase() === filtroTabla.toLowerCase();

    return matchBusqueda && matchAccion && matchTabla;
  });

  const ejecutarExportacion = async (formato: FormatoExportacion) => {
    try {
      setExportando(true);
      const params = new URLSearchParams();

      if (busqueda.trim()) params.append('busqueda', busqueda.trim());
      if (filtroAccion !== 'TODAS') params.append('accion', filtroAccion);
      if (filtroTabla !== 'TODAS') params.append('tabla', filtroTabla);

      const queryString = params.toString();
      const query = queryString ? `?${queryString}` : '';

      if (formato === 'pdf') {
        await descargarPDF(`/auditoria/exportar-pdf${query}`, 'auditoria.pdf');
      } else {
        await descargarCSV(`/auditoria/exportar-csv${query}`, 'auditoria.csv');
      }

      setDialogExportarAbierto(false);
    } catch (err) {
      mostrarError('Error', 
        err instanceof Error
          ? err.message
          : `Error al exportar los registros de auditoría a ${formato.toUpperCase()}.`
      );
    } finally {
      setExportando(false);
    }
  };

  const obtenerResumenFiltros = () => {
    const partes: string[] = [];
    if (busqueda.trim()) partes.push(`Búsqueda: "${busqueda}"`);
    if (filtroAccion !== 'TODAS') partes.push(`Acción: ${filtroAccion}`);
    if (filtroTabla !== 'TODAS') partes.push(`Tabla: ${filtroTabla}`);
    return partes.length > 0 ? partes.join(' | ') : 'Sin filtros aplicados';
  };

  const {
    itemsPaginados: auditoriasPaginadas,
    paginaActual,
    setPaginaActual,
    filasPorPagina,
    setFilasPorPagina,
    totalRegistros,
    totalPaginas,
    indiceInicio,
    indiceFin,
  } = usePaginacion(auditoriasFiltradas);

  return (
    <div className="modulo-container">
      <div className="listado-top-bar">
        <div className="modulo-header">
          <h1>Lista de Auditoría</h1>
          <div className="subtitulo">01 · Listado</div>
        </div>

        <button
          type="button"
          onClick={() => setDialogExportarAbierto(true)}
          className="btn-cancelar"
          style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
        >
          <ExportIcon /> Exportar
        </button>
      </div>

      <div className="filtros-top-bar">
        <input
          type="text"
          className="input-busqueda"
          placeholder="Buscar por usuario, tabla, acción, campo, ID o valor..."
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
        />

        <select
          className="select-filtro"
          value={filtroAccion}
          onChange={(e) => setFiltroAccion(e.target.value)}
        >
          <option value="TODAS">Todas las acciones</option>
          <option value="CREAR">Crear</option>
          <option value="MODIFICAR">Modificar</option>
          <option value="ELIMINAR">Eliminar</option>
        </select>

        <select
          className="select-filtro"
          value={filtroTabla}
          onChange={(e) => setFiltroTabla(e.target.value)}
        >
          <option value="TODAS">Todas las tablas</option>
          {tablasDisponibles.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
      </div>

      <div className="tabla-wrapper">
        <table className="tabla-custom">
          <thead>
            <tr>
              <th>Usuario</th>
              <th>Tabla</th>
              <th>Acción</th>
              <th>Campo</th>
              <th>Valor previo</th>
              <th>Valor posterior</th>
              <th>Fecha</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={7} style={{ textAlign: 'center', padding: '2rem' }}>
                  Cargando auditoría...
                </td>
              </tr>
            ) : auditoriasFiltradas.length === 0 ? (
              <tr>
                <td colSpan={7} style={{ textAlign: 'center', padding: '2rem' }}>
                  {busqueda || filtroAccion !== 'TODAS' || filtroTabla !== 'TODAS'
                    ? 'No se encontraron registros de auditoría con los filtros aplicados.'
                    : 'No hay registros de auditoría.'}
                </td>
              </tr>
            ) : (
              auditoriasPaginadas.map((a) => (
                <tr key={a.id}>
                  <td style={{ fontWeight: 500, whiteSpace: 'nowrap' }}>
                    {a.usuario_nombre || 'Sistema'}
                  </td>
                  <td style={{ fontWeight: 500 }}>
                    {a.tabla}
                    <span style={{ marginLeft: '6px', fontSize: '0.85em', color: 'var(--text-muted, var(--color-texto-sec))' }}>
                      #{a.registro_id}
                    </span>
                  </td>
                  <td>
                    <span className={getBadgeClass(a.accion)}>
                      {(a.accion ?? '').toUpperCase()}
                    </span>
                  </td>
                  <td>{a.campo ?? "No aplica"}</td>
                  <td>{a.valor_previo ?? "No aplica"}</td>
                  <td>{a.valor_posterior ?? "No aplica"}</td>
                  <td>{formatDate(a.creado_el)}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <Paginacion
        paginaActual={paginaActual}
        totalPaginas={totalPaginas}
        totalRegistros={totalRegistros}
        indiceInicio={indiceInicio}
        indiceFin={indiceFin}
        filasPorPagina={filasPorPagina}
        onCambiarPagina={setPaginaActual}
        onCambiarFilasPorPagina={setFilasPorPagina}
        etiqueta="registros de auditoría"
      />

      <ConfirmExportDialog
        open={dialogExportarAbierto}
        totalRegistros={auditoriasFiltradas.length}
        filtrosAplicados={obtenerResumenFiltros()}
        loading={exportando}
        onConfirm={ejecutarExportacion}
        onCancel={() => setDialogExportarAbierto(false)}
      />
    </div>
  );
};