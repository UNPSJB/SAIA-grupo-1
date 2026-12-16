import React, { useEffect, useState } from 'react';
import { apiFetch } from '../../api/client';
import { mensajeDeError } from '../incidentes/tipos';
import { formatearFecha } from './tipos';
import type { LoteProduccion } from './tipos';
import { DetalleChecklistReceta } from '../receta/VerEtapaChecklist';
import '../../styles/formularioAlta.css';
import '../../styles/produccion.css';

interface DetalleLoteProps {
  loteId: number;
  onVolver: () => void;
}

export const DetalleLote: React.FC<DetalleLoteProps> = ({ loteId, onVolver }) => {
  const [lote, setLote] = useState<LoteProduccion | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [verChecklistId, setVerChecklistId] = useState<number | null>(null);

  // se pide de nuevo cada vez (y no se reusa el del listado) por si se le acaban de cambiar los insumos
  useEffect(() => {
    let cancelado = false;
    apiFetch(`/lotes/${loteId}`)
      .then(async (res) => {
        if (!res.ok) {
          const errorData = await res.json().catch(() => ({}));
          throw new Error(mensajeDeError(errorData.detail, 'No se pudo cargar el lote.'));
        }
        const data: LoteProduccion = await res.json();
        if (!cancelado) setLote(data);
      })
      .catch((err: unknown) => {
        if (!cancelado) setError(err instanceof Error ? err.message : 'Error de conexión con el servidor.');
      });
    return () => {
      cancelado = true;
    };
  }, [loteId]);

  if (error || !lote) {
    return (
      <div className="modulo-container formulario-box">
        <div className="modulo-header">
          <h1>Detalle del lote</h1>
          <div className="subtitulo">Producción</div>
        </div>
        {error ? <div className="alerta-error">{error}</div> : <p>Cargando lote...</p>}
        <div className="form-acciones">
          <button type="button" className="btn-cancelar" onClick={onVolver}>
            Volver al historial
          </button>
        </div>
      </div>
    );
  }

  if (verChecklistId !== null) {
    return (
      <DetalleChecklistReceta
        checklistId={verChecklistId}
        onVolver={() => setVerChecklistId(null)}
      />
    );
  }

  return (
    <div className="modulo-container lote-insumos">
      <div className="listado-top-bar">
        <div className="modulo-header">
          <h1>Lote {lote.codigo}</h1>
          <div className="subtitulo">
            {lote.producto.nombre} ·{' '}
            <span className={`badge-status ${lote.editable ? 'activo' : 'cerrado'}`}>
              {lote.editable ? 'Abierto' : 'Cerrado · solo lectura'}
            </span>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {lote.checklist_receta_id && (
            <button
              type="button"
              className="btn-guardar"
              onClick={() => setVerChecklistId(lote.checklist_receta_id!)}
            >
              Ver Checklist de Receta (#{lote.checklist_receta_id})
            </button>
          )}
        </div>
      </div>

      <dl className="lote-detalle-datos">
        <dt>Producto</dt>
        <dd>{lote.producto.nombre}</dd>
        <dt>Fecha de producción</dt>
        <dd>{formatearFecha(lote.fecha)}</dd>
        <dt>Cantidad producida</dt>
        <dd>
          {lote.cantidad} unidades/envases
          {lote.producto.cantidad_por_envase
            ? ` (${Math.round(lote.cantidad * lote.producto.cantidad_por_envase * 100) / 100} ${lote.producto.unidadMedida})`
            : ''}
        </dd>
        <dt>Responsable</dt>
        <dd>
          {lote.nombre_responsable} (legajo {lote.responsable_legajo})
        </dd>
      </dl>

      <h2 className="lote-detalle-titulo">Insumos utilizados</h2>
      <div className="tabla-wrapper">
        <table className="tabla-custom">
          <thead>
            <tr>
              <th>Insumo</th>
              <th>Lote del proveedor</th>
              <th>Cantidad utilizada</th>
            </tr>
          </thead>
          <tbody>
            {lote.insumos.length === 0 ? (
              <tr>
                <td colSpan={3} style={{ textAlign: 'center', padding: '2rem' }}>
                  Este lote no tiene insumos asociados.
                </td>
              </tr>
            ) : (
              lote.insumos.map((i) => (
                <tr key={i.insumo.id}>
                  <td style={{ fontWeight: 500 }}>{i.insumo.nombre}</td>
                  <td>{i.insumo.lote}</td>
                  <td>
                    {i.cantidad} {i.insumo.medida}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {lote.rotulado_snapshot && (
        <div
          style={{
            marginTop: '1.5rem',
            padding: '1.25rem',
            borderRadius: '10px',
            border: '1px solid var(--color-borde)',
            backgroundColor: 'var(--color-superficie)',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.75rem' }}>
            <h2 className="lote-detalle-titulo" style={{ margin: 0 }}>
              Constancia Histórica de Rótulo y Nutrición
            </h2>
            <span style={{ fontSize: '0.78rem', color: 'var(--color-texto-sec)' }}>
              Registro congelado al elaborar este lote (inmutable ante cambios posteriores)
            </span>
          </div>

          <dl className="lote-detalle-datos" style={{ marginBottom: '1rem' }}>
            {lote.rotulado_snapshot.receta && (
              <>
                <dt>Receta / Versión aplicada</dt>
                <dd>
                  {lote.rotulado_snapshot.receta.nombre}
                  {lote.rotulado_snapshot.receta.version != null
                    ? ` (V${lote.rotulado_snapshot.receta.version})`
                    : ''}
                </dd>
              </>
            )}
            {lote.rotulado_snapshot.rotulo?.contenido_neto && (
              <>
                <dt>Contenido Neto</dt>
                <dd>{lote.rotulado_snapshot.rotulo.contenido_neto}</dd>
              </>
            )}
            {lote.rotulado_snapshot.rotulo?.porcion && (
              <>
                <dt>Porción declarada</dt>
                <dd>
                  {lote.rotulado_snapshot.rotulo.porcion}
                  {lote.rotulado_snapshot.rotulo.porciones_por_envase
                    ? ` (${lote.rotulado_snapshot.rotulo.porciones_por_envase} porciones por envase)`
                    : ''}
                </dd>
              </>
            )}
            {lote.rotulado_snapshot.rotulo?.lista_ingredientes_texto && (
              <>
                <dt>Ingredientes declarados</dt>
                <dd>{lote.rotulado_snapshot.rotulo.lista_ingredientes_texto}</dd>
              </>
            )}
            {lote.rotulado_snapshot.rotulo?.texto_alergenos && (
              <>
                <dt>Alérgenos</dt>
                <dd>
                  {lote.rotulado_snapshot.rotulo.texto_alergenos}
                  {lote.rotulado_snapshot.rotulo.texto_puede_contener
                    ? ` ${lote.rotulado_snapshot.rotulo.texto_puede_contener}`
                    : ''}
                </dd>
              </>
            )}
            {lote.rotulado_snapshot.rotulo?.octogonos && lote.rotulado_snapshot.rotulo.octogonos.length > 0 && (
              <>
                <dt>Sellos Ley 27.642</dt>
                <dd>
                  {lote.rotulado_snapshot.rotulo.octogonos.map((o) => o.texto).join(' · ')}
                </dd>
              </>
            )}
          </dl>

          {lote.rotulado_snapshot.rotulo?.filas_tabla_nutricional &&
            lote.rotulado_snapshot.rotulo.filas_tabla_nutricional.length > 0 && (
              <div className="tabla-wrapper">
                <table className="tabla-custom">
                  <thead>
                    <tr>
                      <th>Nutriente</th>
                      <th>Por 100 g</th>
                      <th>Por porción ({lote.rotulado_snapshot.rotulo.porcion || '-'})</th>
                      <th>% VD</th>
                    </tr>
                  </thead>
                  <tbody>
                    {lote.rotulado_snapshot.rotulo.filas_tabla_nutricional.map((fila) => (
                      <tr key={fila.nutriente}>
                        <td style={{ paddingLeft: fila.es_subitem ? '1.5rem' : undefined, fontWeight: fila.es_subitem ? 400 : 600 }}>
                          {fila.nutriente}
                        </td>
                        <td>{fila.por_100g || '-'}</td>
                        <td>{fila.por_porcion || '-'}</td>
                        <td>{fila.porcentaje_vd || '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
        </div>
      )}

      <div className="form-acciones">
        <button type="button" className="btn-cancelar" onClick={onVolver}>
          Volver al historial
        </button>
      </div>
    </div>
  );
};
