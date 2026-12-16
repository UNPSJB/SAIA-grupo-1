import { useState, useEffect } from 'react';
import '../../styles/formularioAlta.css';
import type { PlanDeCalibracionConId } from '../planDeCalibracion/tipos';
import { VerCalibracion } from './verCalibracionEcha';
import { apiFetch } from '../../api/client';
import { Dialog, DialogContent } from '../../components/ui/dialog';
import { Paginacion } from '../../components/ui/paginacion';
import { usePaginacion } from '../../components/ui/usePaginacion';

interface ListadoCalibracionesProps {
  planID?: number | null;
  onCancel?: () => void;
}

const formatDate = (dateStr?: string | null) => {
  if (!dateStr) return 'No aplica';
  try {
    const d = new Date(dateStr);
    return isNaN(d.getTime())
      ? dateStr
      : d.toLocaleDateString('es-AR', {
          year: 'numeric',
          month: '2-digit',
          day: '2-digit',
        });
  } catch {
    return dateStr;
  }
};

export const ListadoCalibracionesRealizadas: React.FC<ListadoCalibracionesProps> = ({
  onCancel,
  planID,
}) => {
  const [planCalibracion, setPlanCalibracion] = useState<PlanDeCalibracionConId | null>(null);
  const [loading, setLoading] = useState(true);
  const [busqueda, setBusqueda] = useState('');
  const [modalVer, setModalVer] = useState(false);
  const [calibracionSeleccionada, setCalibracionSeleccionada] = useState<number | null>(null);

  const obtenerTipoArchivo = (ruta?: string | null) => {
    if (!ruta) return 'No adjunto';
    const extension = ruta.split('.').pop();
    return extension ? `Archivo ${extension.toUpperCase()}` : 'Desconocido';
  };

  useEffect(() => {
    if (planID) {
      const fetchPlanCalibracion = async () => {
        try {
          const res = await apiFetch(`/plan_de_calibracion/${planID}/`);
          if (res.ok) {
            const data = await res.json();
            setPlanCalibracion(data);
          }
        } catch {
          setPlanCalibracion(null);
        } finally {
          setLoading(false);
        }
      };

      fetchPlanCalibracion();
    }
  }, [planID]);

  const terminoBusqueda = busqueda.trim().toLowerCase();
  const calibracionesFiltradas = (planCalibracion?.calibraciones_realizadas ?? []).filter((c) => {
    if (!terminoBusqueda) return true;
    const fechaTxt = formatDate(c.fecha_d_realizacion).toLowerCase();
    const archivoTxt = obtenerTipoArchivo(c.formato_archivo).toLowerCase();
    return fechaTxt.includes(terminoBusqueda) || archivoTxt.includes(terminoBusqueda);
  });

  const {
    itemsPaginados: calibracionesPaginadas,
    paginaActual,
    setPaginaActual,
    filasPorPagina,
    setFilasPorPagina,
    totalRegistros,
    totalPaginas,
    indiceInicio,
    indiceFin,
  } = usePaginacion(calibracionesFiltradas);

  return (
    <div className="modulo-container">
      <div className="listado-top-bar">
        <div className="modulo-header">
          <h1>Lista de Ejecuciones</h1>
          <div className="subtitulo">01 · Listado</div>
        </div>
      </div>

      <div className="filtros-top-bar">
        <input
          type="text"
          className="input-busqueda"
          placeholder="Buscar por fecha o archivo..."
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
        />
      </div>

      <div className="tabla-wrapper">
        <table className="tabla-custom">
          <thead>
            <tr>
              <th>Fecha de Realización</th>
              <th>Formato del Archivo</th>
              <th className="acciones-col">Acciones</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={3} style={{ textAlign: 'center', padding: '2rem' }}>
                  Cargando ejecuciones...
                </td>
              </tr>
            ) : calibracionesFiltradas.length === 0 ? (
              <tr>
                <td colSpan={3} style={{ textAlign: 'center', padding: '2rem' }}>
                  {busqueda
                    ? 'No se encontraron calibraciones que coincidan con los filtros.'
                    : 'No hay registros de calibraciones realizadas.'}
                </td>
              </tr>
            ) : (
              calibracionesPaginadas.map((c) => (
                <tr key={c.id}>
                  <td style={{ fontWeight: 500 }}>{formatDate(c.fecha_d_realizacion)}</td>
                  <td>
                    <span className="badge-archivo" style={{ textTransform: 'uppercase', fontWeight: 600 }}>
                      <span className="material-symbols-outlined">description</span> {obtenerTipoArchivo(c.formato_archivo)}
                    </span>
                  </td>
                  <td className="acciones-col">
                    <div className="acciones-btns">
                      <button
                        type="button"
                        className="btn-icon btn-ver"
                        title="Ver detalles"
                        onClick={() => {
                          setCalibracionSeleccionada(c.id);
                          setModalVer(true);
                        }}
                      >
                        <span className="material-symbols-outlined">visibility</span>
                      </button>
                      <button
                        type="button"
                        className="btn-icon btn-editar"
                        title="Descargar Certificado"
                        onClick={() => {
                          setCalibracionSeleccionada(c.id);
                          setModalVer(true);
                        }}
                      >
                        <span className="material-symbols-outlined">download</span>
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {totalRegistros > 0 && (
        <Paginacion
          paginaActual={paginaActual}
          totalPaginas={totalPaginas}
          totalRegistros={totalRegistros}
          filasPorPagina={filasPorPagina}
          indiceInicio={indiceInicio}
          indiceFin={indiceFin}
          onCambiarPagina={setPaginaActual}
          onCambiarFilasPorPagina={setFilasPorPagina}
          etiqueta="calibraciones"
        />
      )}

      <div className="form-acciones">
        <button type="button" className="btn-cancelar" onClick={onCancel}>
          Volver
        </button>
      </div>

      <Dialog open={modalVer} onOpenChange={setModalVer}>
        <DialogContent>
          <VerCalibracion
            calibracionID={calibracionSeleccionada}
            onCancel={() => setModalVer(false)}
          />
        </DialogContent>
      </Dialog>
    </div>
  );
};

