import React, { useEffect, useState } from 'react';
import { formatearReglaUmbral, type RecetaConId, type RecetaDetalleConId, type VersionRecetaItem } from './tipos';
import '../../styles/formularioAlta.css';
import { VerDetalleReceta } from './VerEtapaReceta';
import { ModalHistorialVersionesReceta } from './ModalHistorialReceta';
import { ComposicionPorcentualCard } from './ComposicionPorcentualCard';
import { apiFetch } from '../../api/client';
import { useAuth } from '../../auth/useAuth';
import { Dialog, DialogContent } from '../../components/ui/dialog';
import { Paginacion } from '../../components/ui/paginacion';
import { usePaginacion } from '../../components/ui/usePaginacion';
import type { LoteProduccion } from '../produccion/tipos';

interface DetalleRecetaProps {
  onCancel?: () => void;
  recetaID?: number | null;
  onVerLoteClick?: (loteId: number) => void;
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

export const VerReceta: React.FC<DetalleRecetaProps> = ({
  onCancel,
  recetaID,
  onVerLoteClick,
}) => {
  const { esAdministrador } = useAuth();
  const [receta, setReceta] = useState<RecetaConId | null>(null);
  const [totalVersiones, setTotalVersiones] = useState<number>(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modalVerEtapa, setModalVerEtapa] = useState(false);
  const [etapaSeleccionada, setEtapaSeleccionada] = useState<RecetaDetalleConId | null>(null);

  const [modalHistorialAbierto, setModalHistorialAbierto] = useState(false);
  const [versionSeleccionada, setVersionSeleccionada] = useState<VersionRecetaItem | null>(null);
  const [lotesVersion, setLotesVersion] = useState<LoteProduccion[]>([]);

  const {
    itemsPaginados: lotesVersionPaginados,
    paginaActual: paginaLotes,
    setPaginaActual: setPaginaLotes,
    filasPorPagina: filasLotes,
    setFilasPorPagina: setFilasLotes,
    totalRegistros: totalLotes,
    totalPaginas: totalPaginasLotes,
    indiceInicio: inicioLotes,
    indiceFin: finLotes,
  } = usePaginacion(lotesVersion);

  useEffect(() => {
    if (!recetaID) return;
    let cancelado = false;
    const fetchReceta = async () => {
      try {
        const res = await apiFetch(`/recetas/${recetaID}`);
        if (!cancelado && res.ok) {
          const data: RecetaConId = await res.json();
          setReceta(data);
          // Mostrar siempre por defecto la versión vigente
          const vInicial = data.version_vigente ?? data.version_actual ?? null;
          setVersionSeleccionada(vInicial);
          if (vInicial?.version) {
            setTotalVersiones(vInicial.version);
          }
        } else if (!cancelado) {
          setError('No se pudo cargar la información de la receta.');
        }

        // Consultamos la cantidad total de versiones para mostrar en el botón
        const resVersiones = await apiFetch(`/recetas/${recetaID}/versiones`);
        if (!cancelado && resVersiones.ok) {
          const listaVersiones: VersionRecetaItem[] = await resVersiones.json();
          if (Array.isArray(listaVersiones) && listaVersiones.length > 0) {
            setTotalVersiones(listaVersiones.length);
          }
        }
      } catch {
        if (!cancelado) setError('Error al conectar con el servidor.');
      } finally {
        if (!cancelado) setLoading(false);
      }
    };
    fetchReceta();
    return () => {
      cancelado = true;
    };
  }, [recetaID]);

  const versionMostrada =
    versionSeleccionada ?? receta?.version_vigente ?? receta?.version_actual;
  const etapas = versionMostrada?.detalles ?? receta?.detalles ?? [];
  const versionVigente = receta?.version_vigente ?? receta?.version_actual;
  const viendoVersionAntigua =
    Boolean(versionMostrada && versionVigente && versionMostrada.id !== versionVigente.id);

  useEffect(() => {
    if (!receta?.id_producto) return;
    let cancelado = false;
    const cargarLotes = async () => {
      try {
        const qs = versionMostrada?.id
          ? `?producto_id=${receta.id_producto}&version_receta_id=${versionMostrada.id}`
          : `?producto_id=${receta.id_producto}`;
        const res = await apiFetch(`/lotes/${qs}`);
        if (res.ok && !cancelado) {
          let data: LoteProduccion[] = await res.json();
          if (data.length === 0 && versionMostrada?.es_vigente) {
            const resTodos = await apiFetch(`/lotes/?producto_id=${receta.id_producto}`);
            if (resTodos.ok) {
              data = await resTodos.json();
            }
          }
          setLotesVersion(data);
        }
      } catch {
        if (!cancelado) setLotesVersion([]);
      }
    };
    cargarLotes();
    return () => {
      cancelado = true;
    };
  }, [receta?.id_producto, versionMostrada?.id, versionMostrada?.es_vigente]);

  return (
    <div className="modulo-container detalle-amplio">
      <div className="modulo-header">
        <h1>
          {esAdministrador ? 'Detalle de Receta' : 'Consulta de Versión Vigente de Receta'}
        </h1>
        <div className="subtitulo">
          {receta
            ? `${receta.nombre} (ID #${receta.id})`
            : `Receta #${recetaID}`}
        </div>
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '2rem' }}>Cargando receta...</div>
      ) : error ? (
        <div className="alerta-error">{error}</div>
      ) : receta ? (
        <form onSubmit={(e) => e.preventDefault()}>
          {viendoVersionAntigua && (
            <div
              className="alerta-error"
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: '0.75rem',
                flexWrap: 'wrap',
                marginBottom: '1rem',
              }}
            >
              <span>
                Estás consultando una <strong>versión anterior (v{versionMostrada?.version})</strong> en modo solo lectura.
              </span>
              <button
                type="button"
                className="btn-guardar"
                style={{ padding: '0.35rem 0.8rem', fontSize: '0.85rem' }}
                onClick={() => setVersionSeleccionada(versionVigente ?? null)}
              >
                Volver a la versión vigente (v{versionVigente?.version ?? 1})
              </button>
            </div>
          )}

          <div className="form-grid-2">
            <div className="form-group">
              <label htmlFor="receta-id">ID</label>
              <input id="receta-id" type="text" value={receta.id} disabled />
            </div>

            <div className="form-group">
              <label htmlFor="nombre">Receta</label>
              <input id="nombre" name="nombre" type="text" value={receta.nombre} disabled />
            </div>

            <div className="form-group">
              <label htmlFor="producto">Producto Asociado</label>
              <input
                id="producto"
                type="text"
                value={receta.nombre_producto ?? `Producto #${receta.id_producto}`}
                disabled
              />
            </div>

            <div className="form-group">
              <label htmlFor="operario">Operario a Cargo</label>
              <input
                id="operario"
                type="text"
                value={
                  receta.nombre_operario
                    ? `${receta.nombre_operario} (Legajo #${receta.operario_legajo})`
                    : `Legajo #${receta.operario_legajo}`
                }
                disabled
              />
            </div>

            <div className="form-group">
              <label htmlFor="rendimiento_final">Rendimiento Final (unidades / envases)</label>
              <input
                id="rendimiento_final"
                name="rendimiento_final"
                type="text"
                value={`${versionMostrada?.rendimiento_final ?? receta.rendimiento_final} u.`}
                disabled
              />
            </div>

            <div className="form-group">
              <label htmlFor="version">
                {viendoVersionAntigua ? 'Versión Consultada (Histórica)' : 'Versión Vigente'}
              </label>
              <input
                id="version"
                type="text"
                value={
                  versionMostrada
                    ? `v${versionMostrada.version} (${
                        versionMostrada.es_vigente
                          ? `vigente desde ${formatDate(versionMostrada.fecha_vigencia || versionMostrada.creado_el)}`
                          : 'archivada · solo lectura'
                      })`
                    : 'Sin versiones registradas'
                }
                disabled
              />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="receta-total-versiones">Historial de Versiones</label>
            <div style={{ position: 'relative', width: '100%' }}>
              <input
                id="receta-total-versiones"
                type="text"
                value=""
                disabled
                style={{ width: '100%', margin: 0 }}
              />
              <button
                type="button"
                onClick={() => setModalHistorialAbierto(true)}
                style={{
                  position: 'absolute',
                  top: '50%',
                  left: '12px',
                  transform: 'translateY(-50%)',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.35rem',
                  color: 'var(--color-primario-texto)',
                  fontWeight: 600,
                  background: 'none',
                  border: 'none',
                  padding: 0,
                  cursor: 'pointer',
                  fontSize: '0.9rem',
                }}
                onMouseEnter={(e) => (e.currentTarget.style.textDecoration = 'underline')}
                onMouseLeave={(e) => (e.currentTarget.style.textDecoration = 'none')}
              >
                <span>Ver historial ({totalVersiones} versión/es)</span>
                <span style={{ fontSize: '0.95rem', lineHeight: 1 }}>↗</span>
              </button>
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="fecha_creacion">Fecha de Creación</label>
            <input
              id="fecha_creacion"
              type="text"
              value={formatDate(receta.fecha_creacion)}
              disabled
            />
          </div>

          <div className="form-group">
            <label htmlFor="fecha_vigencia">Fecha de Vigencia</label>
            <input
              id="fecha_vigencia"
              type="text"
              value={formatDate(versionMostrada?.fecha_vigencia)}
              disabled
            />
          </div>

          <div className="form-group">
            <label htmlFor="fecha_vencimiento">Fecha de Vencimiento</label>
            <input
              id="fecha_vencimiento"
              type="text"
              value={formatDate(versionMostrada?.fecha_vencimiento)}
              disabled
            />
          </div>

          <div className="form-group">
            <label>
              Etapas y Pasos de la Receta (Versión v{versionMostrada?.version ?? 1})
            </label>
            {etapas.length === 0 ? (
              <input type="text" value="Sin etapas registradas en esta versión" disabled />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
                {Array.from(new Set(etapas.map((e: RecetaDetalleConId) => e.etapa || 'General'))).map(
                  (nombreContenedor) => {
                    const pasosGrupo = etapas.filter(
                      (e: RecetaDetalleConId) => (e.etapa || 'General') === nombreContenedor
                    );
                    return (
                      <div
                        key={nombreContenedor}
                        style={{
                          border: '1px solid var(--border)',
                          borderRadius: '8px',
                          overflow: 'hidden',
                        }}
                      >
                        <div
                          style={{
                            padding: '0.5rem 0.85rem',
                            fontWeight: 700,
                            fontSize: '0.92rem',
                            backgroundColor: 'rgba(37, 99, 235, 0.08)',
                            borderBottom: '1px solid var(--border)',
                          }}
                        >
                          Etapa: {nombreContenedor} ({pasosGrupo.length})
                        </div>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem', padding: '0.55rem' }}>
                          {pasosGrupo.map((etapa: RecetaDetalleConId) => (
                            <div
                              key={etapa.id}
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'space-between',
                                gap: '0.75rem',
                                padding: '0.55rem 0.75rem',
                                backgroundColor: 'var(--code-bg)',
                                border: '1px solid var(--border)',
                                borderRadius: '6px',
                                fontSize: '0.92rem',
                                color: 'var(--text-h)',
                              }}
                            >
                              <div
                                style={{
                                  display: 'flex',
                                  flexDirection: 'column',
                                  gap: '0.2rem',
                                  minWidth: 0,
                                }}
                              >
                                <span style={{ fontWeight: 600, color: 'var(--color-texto)' }}>
                                  {etapa.nombre}
                                  {etapa.tipo_insumo_id
                                    ? ` — ${etapa.cantidad} ${etapa.unidad_medida} (${
                                        etapa.nombre_ingrediente ?? `Tipo de insumo #${etapa.tipo_insumo_id}`
                                      })`
                                    : ''}
                                </span>
                                <span style={{ fontSize: '0.8rem', color: 'var(--color-texto-sec)' }}>
                                  {etapa.tipo_insumo_id
                                    ? etapa.es_aditivo
                                      ? `Aditivo${etapa.clase_funcional ? ` · ${etapa.clase_funcional}` : ''}${etapa.numero_ins ? ` · ${etapa.numero_ins}` : ''}`
                                      : 'Ingrediente'
                                    : 'Control / Procedimiento'}
                                </span>
                                {etapa.parametros_control && etapa.parametros_control.length > 0 && (
                                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginTop: '2px' }}>
                                    {etapa.parametros_control.map((p, pIdx) => (
                                      <span
                                        key={pIdx}
                                        style={{
                                          fontSize: '0.74rem',
                                          padding: '2px 6px',
                                          borderRadius: '4px',
                                          backgroundColor: 'rgba(37, 99, 235, 0.12)',
                                          color: '#38bdf8',
                                        }}
                                      >
                                        {p.nombre_dato}: {formatearReglaUmbral(p)}
                                      </span>
                                    ))}
                                  </div>
                                )}
                              </div>
                              <button
                                type="button"
                                className="btn-icon btn-ver"
                                title="Ver detalles del paso"
                                onClick={() => {
                                  setEtapaSeleccionada(etapa);
                                  setModalVerEtapa(true);
                                }}
                              >
                                <span className="material-symbols-outlined">visibility</span>
                              </button>
                            </div>
                          ))}
                        </div>
                      </div>
                    );
                  }
                )}
              </div>
            )}
          </div>

          {esAdministrador && (
            <ComposicionPorcentualCard
              recetaId={receta.id}
              versionId={versionMostrada?.id ?? null}
            />
          )}

          <div className="form-group" style={{ marginTop: '1.5rem' }}>
            <label>
              Historial de Lotes de Producto elaborados con esta versión (v{versionMostrada?.version ?? 1})
            </label>
            {lotesVersion.length === 0 ? (
              <div
                style={{
                  padding: '0.85rem 1rem',
                  borderRadius: '6px',
                  backgroundColor: 'var(--code-bg)',
                  border: '1px solid var(--border)',
                  fontSize: '0.85rem',
                  color: 'var(--color-texto-sec)',
                }}
              >
                No se registran lotes de producción elaborados con esta versión de la receta.
              </div>
            ) : (
              <div className="tabla-wrapper" style={{ margin: 0 }}>
                <table className="tabla-custom" style={{ fontSize: '0.85rem' }}>
                  <thead>
                    <tr>
                      <th>Código de Lote</th>
                      <th>Fecha</th>
                      <th>Cantidad Elaborada</th>
                      <th>Responsable</th>
                      {onVerLoteClick && <th className="acciones-col">Acción</th>}
                    </tr>
                  </thead>
                  <tbody>
                    {lotesVersionPaginados.map((l) => (
                      <tr key={l.id}>
                        <td style={{ fontWeight: 600 }}>{l.codigo}</td>
                        <td>{formatDate(l.fecha)}</td>
                        <td>
                          {l.cantidad} {l.producto?.unidadMedida || ''}
                        </td>
                        <td>{l.nombre_responsable}</td>
                        {onVerLoteClick && (
                          <td className="acciones-col">
                            <button
                              type="button"
                              className="btn-icon btn-ver"
                              title="Ver detalle del lote"
                              onClick={() => onVerLoteClick(l.id)}
                            >
                              <span className="material-symbols-outlined">visibility</span>
                            </button>
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {totalLotes > 0 && (
              <Paginacion
                paginaActual={paginaLotes}
                totalPaginas={totalPaginasLotes}
                totalRegistros={totalLotes}
                filasPorPagina={filasLotes}
                indiceInicio={inicioLotes}
                indiceFin={finLotes}
                onCambiarPagina={setPaginaLotes}
                onCambiarFilasPorPagina={setFilasLotes}
                etiqueta="lotes"
              />
            )}
          </div>
        </form>
      ) : (
        <div style={{ textAlign: 'center', padding: '2rem' }}>La receta no existe.</div>
      )}

      <div className="form-acciones">
        <button type="button" className="btn-cancelar" onClick={onCancel}>
          Volver
        </button>
      </div>

      <Dialog open={modalVerEtapa} onOpenChange={setModalVerEtapa}>
        <DialogContent>
          <VerDetalleReceta
            detalle={etapaSeleccionada}
            onCancel={() => setModalVerEtapa(false)}
          />
        </DialogContent>
      </Dialog>

      <ModalHistorialVersionesReceta
        isOpen={modalHistorialAbierto}
        onClose={() => setModalHistorialAbierto(false)}
        recetaId={receta?.id ?? null}
        recetaNombre={receta?.nombre}
        versionSeleccionadaId={versionMostrada?.id ?? null}
        onVerVersion={(versionElegida) => setVersionSeleccionada(versionElegida)}
      />
    </div>
  );
};