import { useEffect, useState } from "react";
import type { InsumoConId, InsumoDetalleTrazabilidad } from "./tipos";
import { DatosNutricionalesModal } from "./DatosNutricionalesModal";
import { DetalleLote } from "../produccion/detalleLote";
import "../../styles/formularioAlta.css";
import { apiFetch } from "../../api/client";
import { Paginacion } from "../../components/ui/paginacion";
import { usePaginacion } from "../../components/ui/usePaginacion";
import { useAuth } from "../../auth/useAuth";

interface VerInsumoProps {
  insumo: InsumoConId;
  onEditarClick?: (insumo: InsumoConId) => void;
  onVolver?: () => void;
  textoVolver?: string;
}

const formatDate = (dateStr?: string | null) => {
  if (!dateStr) return "No perecedero";
  try {
    const d = new Date(dateStr);
    return isNaN(d.getTime())
      ? dateStr
      : d.toLocaleDateString("es-AR", {
          year: "numeric",
          month: "2-digit",
          day: "2-digit",
        });
  } catch {
    return dateStr;
  }
};

export default function VerInsumo({ insumo, onEditarClick, onVolver, textoVolver }: VerInsumoProps) {
  const { esAdministrador } = useAuth();
  const [modalNutricionAbierto, setModalNutricionAbierto] = useState<boolean>(false);
  const [trazabilidad, setTrazabilidad] = useState<InsumoDetalleTrazabilidad | null>(null);
  const [cargando, setCargando] = useState(true);
  const [loteProduccionSeleccionadoId, setLoteProduccionSeleccionadoId] = useState<number | null>(null);

  useEffect(() => {
    let cancelado = false;
    async function cargarTrazabilidad() {
      try {
        const rutaBase = esAdministrador ? '/insumos' : '/insumos-operador';
        const res = await apiFetch(`${rutaBase}/${insumo.id}/trazabilidad`);
        if (!cancelado && res.ok) {
          const data = await res.json();
          setTrazabilidad(data);
        }
      } catch {
        if (!cancelado) setTrazabilidad(null);
      } finally {
        if (!cancelado) setCargando(false);
      }
    }
    cargarTrazabilidad();
    return () => {
      cancelado = true;
    };
  }, [insumo.id, esAdministrador]);

  const lotesProduccionLista = trazabilidad?.lotes_produccion ?? [];
  const {
    itemsPaginados: lotesProduccionPaginados,
    paginaActual,
    setPaginaActual,
    filasPorPagina,
    setFilasPorPagina,
    totalRegistros,
    totalPaginas,
    indiceInicio,
    indiceFin,
  } = usePaginacion(lotesProduccionLista);

  const renderBadge = (estado?: string | null) => {
    switch (estado) {
      case 'VENCIDO':
        return (
          <span
            style={{
              padding: '3px 8px',
              borderRadius: '12px',
              fontSize: '12px',
              fontWeight: 600,
              backgroundColor: 'rgba(239, 68, 68, 0.15)',
              color: '#dc2626',
            }}
          >
            Vencido
          </span>
        );
      case 'PROXIMO_A_VENCER':
        return (
          <span
            style={{
              padding: '3px 8px',
              borderRadius: '12px',
              fontSize: '12px',
              fontWeight: 600,
              backgroundColor: 'rgba(234, 179, 8, 0.15)',
              color: '#ca8a04',
            }}
          >
            Próximo a Vencer
          </span>
        );
      case 'VIGENTE':
        return (
          <span
            style={{
              padding: '3px 8px',
              borderRadius: '12px',
              fontSize: '12px',
              fontWeight: 600,
              backgroundColor: 'rgba(34, 197, 94, 0.15)',
              color: '#16a34a',
            }}
          >
            Vigente
          </span>
        );
      default:
        return (
          <span
            style={{
              padding: '3px 8px',
              borderRadius: '12px',
              fontSize: '12px',
              fontWeight: 500,
              backgroundColor: 'rgba(100, 116, 139, 0.15)',
              color: '#64748b',
            }}
          >
            Agotado / Sin Alerta
          </span>
        );
    }
  };

  const insumoDetalle: InsumoConId = trazabilidad?.insumo
    ? { ...insumo, ...trazabilidad.insumo }
    : insumo;

  const lotesProduccion = trazabilidad?.lotes_produccion ?? [];

  const detalle = {
    id: insumoDetalle.id,
    nombre: insumoDetalle.nombre,
    lote: insumoDetalle.lote,
    stock: insumoDetalle.stock,
    cantRecibida: insumoDetalle.cantRecibida,
    medida: insumoDetalle.medida,
    fechaRecepcion: insumoDetalle.fechaRecepcion,
    fechaVencimiento: insumoDetalle.fechaVencimiento || null,
    tipo_insumo_nombre: insumoDetalle.tipo_insumo_nombre || null,
    proveedor_nombre: insumoDetalle.proveedor_nombre || null,
    estadoVencimiento: insumoDetalle.estadoVencimiento || 'VIGENTE',
    lotes_produccion: lotesProduccion,
  };

  if (loteProduccionSeleccionadoId !== null) {
    return (
      <DetalleLote
        loteId={loteProduccionSeleccionadoId}
        onVolver={() => setLoteProduccionSeleccionadoId(null)}
      />
    );
  }

  return (
    <div className="modulo-container">
      <div className="listado-top-bar">
        <div className="modulo-header">
          <h1>Detalle de Lote de Insumo</h1>
          <div className="subtitulo">Información del lote y trazabilidad en producción</div>
        </div>

        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          {esAdministrador && (
            <button
              type="button"
              className="btn-guardar"
              onClick={() => setModalNutricionAbierto(true)}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "6px",
                backgroundColor: "#2563eb",
              }}
            >
              <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>
                monitoring
              </span>
              Datos Nutricionales
            </button>
          )}
          {esAdministrador && onEditarClick && (
            <button
              type="button"
              className="btn-guardar"
              onClick={() => onEditarClick(insumoDetalle)}
            >
              Editar Insumo
            </button>
          )}
          <button type="button" className="btn-cancelar" onClick={onVolver}>
            {textoVolver || 'Volver'}
          </button>
        </div>
      </div>

      <div
        style={{
          background: 'var(--code-bg, rgba(255, 255, 255, 0.03))',
          padding: '16px 20px',
          borderRadius: '8px',
          border: '1px solid var(--border, #334155)',
          marginBottom: '24px',
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(min(200px, 100%), 1fr))',
          gap: '16px',
        }}
      >
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted, #94a3b8)' }}>Código de Lote</span>
          <p style={{ fontWeight: 600, fontSize: '1.1rem', margin: '4px 0 0' }}>{detalle.lote}</p>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted, #94a3b8)' }}>Nombre / Descripción</span>
          <p style={{ fontWeight: 600, margin: '4px 0 0' }}>{detalle.nombre}</p>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted, #94a3b8)' }}>Tipo de Insumo</span>
          <p style={{ fontWeight: 500, margin: '4px 0 0' }}>{detalle.tipo_insumo_nombre || '-'}</p>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted, #94a3b8)' }}>Proveedor</span>
          <p style={{ fontWeight: 500, margin: '4px 0 0' }}>{detalle.proveedor_nombre || '-'}</p>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted, #94a3b8)' }}>Fecha de Recepción</span>
          <p style={{ margin: '4px 0 0' }}>{formatDate(detalle.fechaRecepcion)}</p>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted, #94a3b8)' }}>Fecha de Vencimiento</span>
          <p style={{ margin: '4px 0 0' }}>{formatDate(detalle.fechaVencimiento)}</p>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted, #94a3b8)' }}>Cantidad Recibida</span>
          <p style={{ margin: '4px 0 0' }}>{detalle.cantRecibida} {detalle.medida}</p>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted, #94a3b8)' }}>Stock Disponible</span>
          <p style={{ fontWeight: 600, margin: '4px 0 0' }}>{detalle.stock} {detalle.medida}</p>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted, #94a3b8)' }}>Estado de Vencimiento</span>
          <p style={{ margin: '4px 0 0' }}>{renderBadge(detalle.estadoVencimiento)}</p>
        </div>
      </div>

      <h2 style={{ fontSize: '1.2rem', marginBottom: '12px' }}>
        Trazabilidad: Lotes de Producción donde fue utilizado
      </h2>

      <div className="tabla-wrapper">
        <table className="tabla-custom">
          <thead>
            <tr>
              <th>Código Lote Producción</th>
              <th>Producto Elaborado</th>
              <th>Fecha de Producción</th>
              <th>Cantidad Utilizada</th>
              <th>Responsable</th>
            </tr>
          </thead>
          <tbody>
            {cargando ? (
              <tr>
                <td colSpan={5} style={{ textAlign: 'center', padding: '1.5rem' }}>
                  Cargando trazabilidad...
                </td>
              </tr>
            ) : detalle.lotes_produccion.length === 0 ? (
              <tr>
                <td colSpan={5} style={{ textAlign: 'center', padding: '1.5rem' }}>
                  Este lote de insumo no ha sido utilizado aún en ningún lote de producción.
                </td>
              </tr>
            ) : (
              lotesProduccionPaginados.map((lp) => (
                <tr key={lp.lote_produccion_id}>
                  <td style={{ fontWeight: 600 }}>
                    <button
                      type="button"
                      onClick={() => setLoteProduccionSeleccionadoId(lp.lote_produccion_id)}
                      style={{
                        background: 'none',
                        border: 'none',
                        padding: 0,
                        color: '#38bdf8',
                        fontWeight: 700,
                        cursor: 'pointer',
                        textDecoration: 'underline',
                      }}
                    >
                      {lp.lote_produccion_codigo}
                    </button>
                  </td>
                  <td>{lp.producto_nombre}</td>
                  <td>{formatDate(lp.fecha_produccion)}</td>
                  <td style={{ fontWeight: 600 }}>
                    {lp.cantidad_usada} {lp.unidad_medida}
                  </td>
                  <td>{lp.responsable_nombre}</td>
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
          etiqueta="lotes"
        />
      )}

      <DatosNutricionalesModal
        insumo={insumoDetalle}
        abierto={modalNutricionAbierto}
        onCerrar={() => setModalNutricionAbierto(false)}
      />
    </div>
  );
}
