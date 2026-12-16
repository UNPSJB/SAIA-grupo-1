import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch } from '../../api/client';
import { descargarCSV } from '../../utils/exportarCsv';
import {
  exportarGraficos,
  type ConfiguracionGraficoExportar,
  type FormatoGrafico,
} from '../../utils/exportarGraficos';
import { descargarPDF } from '../../utils/exportarPdf';
import { ErrorAlertDialog } from '../../components/ui/alert-dialog';
import { ConfirmExportDialog, type FormatoExportacion } from '../../components/ui/confirmExportDialog';
import { ConfirmExportGraficoDialog } from '../../components/ui/confirmExportGraficoDialog';
import { ExportIcon } from '../../components/icons/ExportIcon';
import { Paginacion } from '../../components/ui/paginacion';
import { usePaginacion } from '../../components/ui/usePaginacion';
import { VencimientosTabs, type VistaVencimientosTab } from './VencimientosTabs';
import '../../styles/formularioAlta.css';

export type OrigenVencimiento = 'personal' | 'equipo' | 'documento' | 'ambiental' | 'insumo';
export type EstadoVencimiento = 'vencido' | 'proximo' | 'vigente';

export interface VencimientoFila {
  id: string;
  origen: OrigenVencimiento;
  concepto: string;
  responsable: string;
  referenciaId: number;
  fecha: string;
  diasRestantes: number;
  estado: EstadoVencimiento;
}

interface VencimientoApi {
  id: string;
  origen: OrigenVencimiento;
  concepto: string;
  responsable: string;
  referencia_id: number;
  fecha: string;
  dias_restantes: number;
  estado: EstadoVencimiento;
}

interface Props {
  onIrAlRegistro: (vencimiento: VencimientoFila) => void;
  vistaActiva?: VistaVencimientosTab;
  onCambiarVista?: (vista: VistaVencimientosTab) => void;
  origenFijo?: OrigenVencimiento;
  filtroOrigenInicial?: '' | OrigenVencimiento;
  filtroEstadoInicial?: '' | EstadoVencimiento;
}

const ENCABEZADO_ORIGEN: Record<OrigenVencimiento, { titulo: string; subtitulo: string }> = {
  personal: {
    titulo: 'Vencimientos de Personal',
    subtitulo: '01 · Control de carnets y certificados del personal',
  },
  equipo: {
    titulo: 'Vencimientos de Calibraciones',
    subtitulo: '01 · Control de vencimientos de calibraciones y mantenimiento de equipos',
  },
  documento: {
    titulo: 'Vencimientos de Documentos',
    subtitulo: '01 · Control de vigencia y fechas de caducidad documental',
  },
  ambiental: {
    titulo: 'Vencimientos de Controles Sanitarios',
    subtitulo: '01 · Control de vencimientos de plagas, agua y controles sanitarios',
  },
  insumo: {
    titulo: 'Vencimientos de Insumos',
    subtitulo: '01 · Control de caducidad de lotes de ingredientes, aditivos y químicos',
  },
};

const ETIQUETA_ORIGEN: Record<OrigenVencimiento, string> = {
  personal: 'Personal',
  equipo: 'Calibración / Mantenimiento',
  documento: 'Documentos',
  ambiental: 'Controles Sanitarios',
  insumo: 'Insumos',
};

const ETIQUETA_ESTADO: Record<EstadoVencimiento, string> = {
  vencido: '● Vencido',
  proximo: '▲ Próximo a vencer',
  vigente: '✓ Vigente',
};

const ETIQUETA_RANGO_AGING: Record<string, string> = {
  vencidos: 'Vencidos',
  menos7: '< 7 días',
  de8a15: '8 a 15 días',
  de16a30: '16 a 30 días',
  mas30: '> 30 días',
};

const formatearFecha = (fecha: string): string => {
  const [anio, mes, dia] = fecha.slice(0, 10).split('-');
  return `${dia}/${mes}/${anio}`;
};

const describirPlazo = (dias: number): string => {
  if (dias < 0) return `Venció hace ${Math.abs(dias)} ${Math.abs(dias) === 1 ? 'día' : 'días'}`;
  if (dias === 0) return 'Vence hoy';
  return `Vence en ${dias} ${dias === 1 ? 'día' : 'días'}`;
};

export const VistaConsolidadaVencimiento: React.FC<Props> = ({
  onIrAlRegistro,
  vistaActiva = 'consolidado',
  onCambiarVista,
  origenFijo,
  filtroOrigenInicial,
  filtroEstadoInicial,
}) => {
  const [filas, setFilas] = useState<VencimientoFila[]>([]);
  const [filtro, setFiltro] = useState<'' | OrigenVencimiento>(origenFijo || filtroOrigenInicial || '');
  const [filtroEstado, setFiltroEstado] = useState<'' | EstadoVencimiento>(filtroEstadoInicial || '');
  const [busqueda, setBusqueda] = useState('');
  const [cargando, setCargando] = useState(true);
  const [exportando, setExportando] = useState(false);
  const [dialogExportarAbierto, setDialogExportarAbierto] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errorExportDialog, setErrorExportDialog] = useState<string | null>(null);

  const graficoAgingRef = useRef<HTMLDivElement | null>(null);
  const [exportGraficoModal, setExportGraficoModal] = useState<{
    titulo: string;
    nombreArchivo: string;
    graficos: ConfiguracionGraficoExportar[];
  } | null>(null);
  const [exportandoGrafico, setExportandoGrafico] = useState(false);

  useEffect(() => {
    let cancelado = false;

    const cargar = async () => {
      setCargando(true);
      setError(null);
      try {
        const params = new URLSearchParams();
        if (filtro) params.set('origen', filtro);
        const sufijo = params.toString() ? `?${params.toString()}` : '';
        const res = await apiFetch(`/vencimientos/${sufijo}`);
        if (!res.ok) {
          throw new Error('No se pudieron cargar los vencimientos consolidados.');
        }
        const data: VencimientoApi[] = await res.json();
        if (cancelado) return;

        setFilas(
          data.map((d) => ({
            id: d.id,
            origen: d.origen,
            concepto: d.concepto,
            responsable: d.responsable,
            referenciaId: d.referencia_id,
            fecha: d.fecha,
            diasRestantes: d.dias_restantes,
            estado: d.estado,
          }))
        );
      } catch (err: unknown) {
        if (!cancelado) {
          setError(err instanceof Error ? err.message : 'Error al cargar los vencimientos.');
          setFilas([]);
        }
      } finally {
        if (!cancelado) setCargando(false);
      }
    };

    cargar();
    return () => {
      cancelado = true;
    };
  }, [filtro]);

  const [rangoAgingSeleccionado, setRangoAgingSeleccionado] = useState<string | null>(null);

  const perteneceARango = (dias: number, rango: string): boolean => {
    if (rango === 'vencidos') return dias < 0;
    if (rango === 'menos7') return dias >= 0 && dias <= 7;
    if (rango === 'de8a15') return dias >= 8 && dias <= 15;
    if (rango === 'de16a30') return dias >= 16 && dias <= 30;
    if (rango === 'mas30') return dias > 30;
    return true;
  };

  const filasVisibles = useMemo(() => {
    const termino = busqueda.trim().toLowerCase();
    return filas.filter(
      (f) =>
        (!filtro || f.origen === filtro) &&
        (!filtroEstado || f.estado === filtroEstado) &&
        (!termino || `${f.concepto} ${f.responsable}`.toLowerCase().includes(termino)) &&
        (!rangoAgingSeleccionado || perteneceARango(f.diasRestantes, rangoAgingSeleccionado))
    );
  }, [filas, filtro, filtroEstado, busqueda, rangoAgingSeleccionado]);

  const datosAging = useMemo(() => {
    const base = filas.filter(
      (f) =>
        (!filtro || f.origen === filtro) &&
        (!filtroEstado || f.estado === filtroEstado) &&
        (!busqueda.trim() || `${f.concepto} ${f.responsable}`.toLowerCase().includes(busqueda.trim().toLowerCase()))
    );

    let vencidos = 0;
    let menos7 = 0;
    let de8a15 = 0;
    let de16a30 = 0;
    let mas30 = 0;

    for (const f of base) {
      const d = f.diasRestantes;
      if (d < 0) vencidos++;
      else if (d <= 7) menos7++;
      else if (d <= 15) de8a15++;
      else if (d <= 30) de16a30++;
      else mas30++;
    }

    return [
      { clave: 'vencidos', rango: 'Vencidos', cantidad: vencidos, color: '#ef4444' },
      { clave: 'menos7', rango: '< 7 días', cantidad: menos7, color: '#f97316' },
      { clave: 'de8a15', rango: '8 a 15 días', cantidad: de8a15, color: '#f59e0b' },
      { clave: 'de16a30', rango: '16 a 30 días', cantidad: de16a30, color: '#3b82f6' },
      { clave: 'mas30', rango: '> 30 días', cantidad: mas30, color: '#10b981' },
    ];
  }, [filas, filtro, filtroEstado, busqueda]);

  const resumen = useMemo(
    () => ({
      vencidos: filasVisibles.filter((f) => f.estado === 'vencido').length,
      proximos: filasVisibles.filter((f) => f.estado === 'proximo').length,
      vigentes: filasVisibles.filter((f) => f.estado === 'vigente').length,
    }),
    [filasVisibles]
  );

  const ejecutarExportacion = async (formato: FormatoExportacion) => {
    try {
      setExportando(true);
      const params = new URLSearchParams();

      if (filtro) params.append('origen', filtro);
      if (filtroEstado) params.append('estado', filtroEstado);
      if (busqueda.trim()) params.append('q', busqueda.trim());

      const queryString = params.toString();
      const query = queryString ? `?${queryString}` : '';

      if (formato === 'pdf') {
        await descargarPDF(`/vencimientos/exportar-pdf${query}`, 'vencimientos_consolidados.pdf');
      } else {
        await descargarCSV(`/vencimientos/exportar-csv${query}`, 'vencimientos_consolidados.csv');
      }

      setDialogExportarAbierto(false);
    } catch (err) {
      setErrorExportDialog(
        err instanceof Error
          ? err.message
          : `Error al exportar los vencimientos consolidados a ${formato.toUpperCase()}.`
      );
    } finally {
      setExportando(false);
    }
  };

  const obtenerResumenFiltros = (incluirRangoAging = true) => {
    const partes: string[] = [];
    if (filtro) partes.push(`Origen: ${ETIQUETA_ORIGEN[filtro]}`);
    if (filtroEstado) partes.push(`Estado: ${ETIQUETA_ESTADO[filtroEstado]}`);
    if (incluirRangoAging && rangoAgingSeleccionado) {
      partes.push(`Rango Aging: ${ETIQUETA_RANGO_AGING[rangoAgingSeleccionado] || rangoAgingSeleccionado}`);
    }
    if (busqueda.trim()) partes.push(`Búsqueda: "${busqueda}"`);
    return partes.length > 0 ? partes.join(' | ') : 'Sin filtros aplicados';
  };

  const abrirExportacionGraficoAging = () => {
    if (!graficoAgingRef.current) return;
    setExportGraficoModal({
      titulo: 'Vencimientos por Plazo Restante',
      nombreArchivo: `vencimientos_plazo_${filtro || 'consolidado'}`,
      graficos: [
        {
          id: 'vencimientos-aging',
          titulo: 'Vencimientos por Plazo Restante',
          subtitulo: 'Cantidad de registros según los días restantes para su vencimiento',
          filtros: obtenerResumenFiltros(true),
          contenedor: graficoAgingRef.current,
          leyenda: datosAging.map((item) => ({
            etiqueta: `${item.rango} (${item.cantidad})`,
            color: item.color,
          })),
        },
      ],
    });
  };

  const ejecutarExportacionGrafico = async (formato: FormatoGrafico) => {
    if (!exportGraficoModal) return;
    try {
      setExportandoGrafico(true);
      await exportarGraficos(
        exportGraficoModal.graficos,
        formato,
        exportGraficoModal.nombreArchivo,
        'Reporte Gráfico - Control Consolidado de Vencimientos'
      );
      setExportGraficoModal(null);
    } catch (err) {
      setErrorExportDialog(
        err instanceof Error ? err.message : 'Error al exportar el gráfico.'
      );
    } finally {
      setExportandoGrafico(false);
    }
  };

  const hayDatosEnGrafico = useMemo(
    () => datosAging.some((d) => d.cantidad > 0),
    [datosAging]
  );

  const {
    itemsPaginados: filasPaginadas,
    paginaActual,
    setPaginaActual,
    filasPorPagina,
    setFilasPorPagina,
    totalRegistros,
    totalPaginas,
    indiceInicio,
    indiceFin,
  } = usePaginacion(filasVisibles);

  return (
    <div className="modulo-container modulo-vencimientos-container">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.85rem', gap: '12px', flexWrap: 'wrap' }}>
        <div className="modulo-header" style={{ marginBottom: 0 }}>
          <h1>{origenFijo ? ENCABEZADO_ORIGEN[origenFijo].titulo : 'Vencimientos'}</h1>
          <div className="subtitulo">
            {origenFijo
              ? ENCABEZADO_ORIGEN[origenFijo].subtitulo
              : '01 · Control consolidado de carnets, calibraciones, documentos, controles sanitarios e insumos'}
          </div>
        </div>

        <button
          type="button"
          onClick={() => setDialogExportarAbierto(true)}
          className="btn-cancelar"
          style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}
        >
          <ExportIcon /> Exportar
        </button>
      </div>

      {onCambiarVista && (
        <div style={{ marginBottom: '1rem' }}>
          <VencimientosTabs activa={vistaActiva} onCambiar={onCambiarVista} />
        </div>
      )}

      <div className="venc-resumen">
        <span className="venc-chip venc-chip--vencido">● {resumen.vencidos} vencidos</span>
        <span className="venc-chip venc-chip--proximo">▲ {resumen.proximos} próximos</span>
        <span className="venc-chip venc-chip--vigente">✓ {resumen.vigentes} vigentes</span>
      </div>

      <div
        style={{
          background: 'var(--color-superficie-elevada, #1e293b)',
          border: '1px solid var(--color-borde, #334155)',
          borderRadius: '10px',
          padding: '16px',
          marginBottom: '1.25rem',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px', flexWrap: 'wrap', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span className="material-symbols-outlined" style={{ fontSize: '20px', color: 'var(--color-primario, #3b82f6)' }}>
              timer
            </span>
            <div>
              <h3 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-h)' }}>
                Vencimientos por Plazo Restante
              </h3>
              <span style={{ fontSize: '0.74rem', color: 'var(--color-texto-sec)' }}>
                Cantidad de registros vencidos y próximos a vencer según los días restantes. Hacé clic en una barra para filtrar.
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            {rangoAgingSeleccionado && (
              <button
                type="button"
                className="btn-secundario"
                style={{ padding: '4px 10px', fontSize: '12px' }}
                onClick={() => setRangoAgingSeleccionado(null)}
              >
                Restablecer filtro de rango
              </button>
            )}
            {!cargando && hayDatosEnGrafico && (
              <button
                type="button"
                onClick={abrirExportacionGraficoAging}
                className="btn-cancelar"
                style={{
                  padding: '4px 10px',
                  fontSize: '12px',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '5px',
                }}
                title="Exportar gráfico de aging en PNG, JPEG o PDF"
              >
                <ExportIcon size={14} /> Exportar gráfico
              </button>
            )}
          </div>
        </div>

        <div ref={graficoAgingRef} style={{ width: '100%', height: 200 }}>
          <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={0}>
            <BarChart data={datosAging} margin={{ top: 10, right: 16, left: -10, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-borde, #334155)" vertical={false} />
              <XAxis dataKey="rango" stroke="var(--color-texto-sec, #94a3b8)" fontSize={12} tickLine={false} />
              <YAxis allowDecimals={false} stroke="var(--color-texto-sec, #94a3b8)" fontSize={12} tickLine={false} width={36} />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'var(--color-superficie-elevada, #1e293b)',
                  borderColor: 'var(--color-borde, #334155)',
                  borderRadius: '8px',
                  color: 'var(--color-texto, #f8fafc)',
                }}
                formatter={(val: any) => [`${val} registros`, 'Cantidad']}
              />
              <Bar
                dataKey="cantidad"
                radius={[4, 4, 0, 0]}
                cursor="pointer"
                onClick={(entry: any) => {
                  if (entry && entry.clave) {
                    setRangoAgingSeleccionado((prev) => (prev === entry.clave ? null : entry.clave));
                  }
                }}
              >
                {datosAging.map((entry) => (
                  <Cell
                    key={`cell-aging-${entry.clave}`}
                    fill={entry.color}
                    opacity={rangoAgingSeleccionado && rangoAgingSeleccionado !== entry.clave ? 0.35 : 1}
                    stroke={rangoAgingSeleccionado === entry.clave ? '#ffffff' : 'none'}
                    strokeWidth={2}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="filtros-top-bar">
        <input
          type="text"
          className="input-busqueda"
          placeholder="Buscar por persona, equipo, documento, insumo o concepto..."
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
        />
        {!origenFijo && (
          <select
            className="select-filtro"
            value={filtro}
            onChange={(e) => setFiltro(e.target.value as '' | OrigenVencimiento)}
            aria-label="Filtrar por tipo de vencimiento"
          >
            <option value="">Todos los tipos</option>
            <option value="personal">{ETIQUETA_ORIGEN.personal}</option>
            <option value="equipo">{ETIQUETA_ORIGEN.equipo}</option>
            <option value="documento">{ETIQUETA_ORIGEN.documento}</option>
            <option value="ambiental">{ETIQUETA_ORIGEN.ambiental}</option>
            <option value="insumo">{ETIQUETA_ORIGEN.insumo}</option>
          </select>
        )}
        <select
          className="select-filtro"
          value={filtroEstado}
          onChange={(e) => setFiltroEstado(e.target.value as '' | EstadoVencimiento)}
          aria-label="Filtrar por estado"
        >
          <option value="">Todos los estados</option>
          <option value="vencido">Vencido</option>
          <option value="proximo">Próximo a vencer</option>
          <option value="vigente">Vigente</option>
        </select>
      </div>

      {error && <div className="alerta-error">{error}</div>}

      <div className="tabla-wrapper">
        <table className="tabla-custom tabla-vencimientos">
          <thead>
            <tr>
              <th>Estado</th>
              <th>Tipo</th>
              <th>Qué vence</th>
              <th>Responsable / Entidad</th>
              <th>Vencimiento</th>
              <th>Plazo</th>
              <th className="acciones-col">Acción</th>
            </tr>
          </thead>
          <tbody>
            {cargando ? (
              <tr>
                <td colSpan={7} style={{ textAlign: 'center', padding: '2rem' }}>
                  Cargando vencimientos...
                </td>
              </tr>
            ) : filasVisibles.length === 0 ? (
              <tr>
                <td colSpan={7} style={{ textAlign: 'center', padding: '2rem' }}>
                  No hay vencimientos para mostrar con los filtros seleccionados.
                </td>
              </tr>
            ) : (
              filasPaginadas.map((f) => (
                <tr key={f.id} className={`venc-fila--${f.estado}`}>
                  <td style={{ whiteSpace: 'nowrap' }}>
                    <span className={`venc-badge venc-badge--${f.estado}`}>
                      {ETIQUETA_ESTADO[f.estado]}
                    </span>
                  </td>
                  <td style={{ whiteSpace: 'nowrap' }}>{ETIQUETA_ORIGEN[f.origen]}</td>
                  <td>
                    <strong>{f.concepto}</strong>
                  </td>
                  <td>{f.responsable}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>
                    <strong>{formatearFecha(f.fecha)}</strong>
                  </td>
                  <td style={{ whiteSpace: 'nowrap' }}>{describirPlazo(f.diasRestantes)}</td>
                  <td className="acciones-col">
                    <button
                      type="button"
                      className="btn-guardar btn-gestionar-venc"
                      title="Gestionar registro"
                      onClick={() => onIrAlRegistro(f)}
                    >
                      Gestionar ↗
                    </button>
                  </td>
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
        etiqueta="vencimientos"
      />

      <ConfirmExportDialog
        open={dialogExportarAbierto}
        totalRegistros={filasVisibles.length}
        filtrosAplicados={obtenerResumenFiltros(false)}
        loading={exportando}
        onConfirm={ejecutarExportacion}
        onCancel={() => setDialogExportarAbierto(false)}
      />

      <ConfirmExportGraficoDialog
        open={Boolean(exportGraficoModal)}
        tituloGrafico={exportGraficoModal?.titulo || ''}
        filtrosAplicados={obtenerResumenFiltros(true)}
        loading={exportandoGrafico}
        onConfirm={ejecutarExportacionGrafico}
        onCancel={() => setExportGraficoModal(null)}
      />

      <ErrorAlertDialog
        open={Boolean(errorExportDialog)}
        title="No se pudo completar la exportación"
        description={errorExportDialog || ''}
        onClose={() => setErrorExportDialog(null)}
      />
    </div>
  );
};