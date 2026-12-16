import type { Receta } from "../receta/tipos";

/** Lo que el lote usa del producto; los productos se dan de alta en el ABM de Productos Elaborados */
export interface Producto {
  id: number;
  nombre: string;
  unidadMedida: string;
  equivalencia_gramos_unidad?: number | null;
  cantidad_por_envase?: number | null;
  peso_unidad_g?: number | null;
  activo: boolean;
}

/** Insumo del maestro tal como se muestra dentro de un lote */
export interface InsumoResumen {
  id: number;
  nombre: string;
  /** lote del proveedor: es lo que responde "de dónde salió esto" */
  lote: string;
  medida: string;
}

/** Insumo activo con stock, para elegir en el modal de asociar */
export interface InsumoDisponible extends InsumoResumen {
  stock: number;
  fechaVencimiento: string | null;
  tipo_insumo_id?: number | null;
  estadoVencimiento?: string | null;
}

/** Cuánto se usó de un insumo en el lote, en la unidad del insumo */
export interface InsumoDelLote {
  insumo: InsumoResumen;
  cantidad: number;
}

export interface FilaNutricionalSnapshot {
  nutriente: string;
  por_100g?: string | null;
  por_porcion?: string | null;
  porcentaje_vd?: string | null;
  es_subitem?: boolean;
}

export interface OctogonoSnapshot {
  id: string;
  texto: string;
  tipo: string;
}

export interface RotuladoSnapshotLote {
  fecha_snapshot: string;
  codigo_lote: string;
  producto?: {
    id: number;
    nombre: string;
    unidad_medida: string;
    equivalencia_gramos_unidad?: number | null;
    cantidad_por_envase?: number | null;
    peso_unidad_g?: number | null;
    tamano_porcion_g?: number | null;
    porciones_por_envase?: number | null;
    conservacion?: string | null;
    aplica_rotulado?: boolean;
  } | null;
  receta?: {
    id: number;
    nombre: string;
    version_id?: number | null;
    version?: number | null;
    rendimiento_final?: number | null;
  } | null;
  rotulo?: {
    denominacion_venta?: string | null;
    contenido_neto?: string | null;
    rnpa_rppa?: string | null;
    rne?: string | null;
    lote?: string | null;
    fecha_duracion?: string | null;
    instrucciones_conservacion?: string | null;
    porcion?: string | null;
    porciones_por_envase?: string | null;
    lista_ingredientes_texto?: string | null;
    texto_alergenos?: string | null;
    texto_puede_contener?: string | null;
    tabla_nutricional_incompleta?: boolean;
    octogonos?: OctogonoSnapshot[];
    filas_tabla_nutricional?: FilaNutricionalSnapshot[];
  } | null;
}

export interface LoteProduccion {
  id: number;
  codigo: string;
  producto: Producto;
  receta:Receta;
  fecha: string;
  cantidad: number;
  responsable_legajo: number;
  nombre_responsable: string;
  version_receta_id?: number | null;
  checklist_receta_id?: number | null;
  creado_en: string;
  editable: boolean;
  insumos: InsumoDelLote[];
  rotulado_snapshot?: RotuladoSnapshotLote | null;
}

export interface LoteForm {
  /** id del producto elegido, o '' si todavía no eligió */
  producto: string;
  fecha: string;
  cantidad: number | '';
}

// Fecha de hoy en hora local (toISOString usa UTC y de noche daría la de mañana)
export const obtenerFechaLocalHoy = (): string => {
  const ahora = new Date();
  const anio = ahora.getFullYear();
  const mes = String(ahora.getMonth() + 1).padStart(2, '0');
  const dia = String(ahora.getDate()).padStart(2, '0');
  return `${anio}-${mes}-${dia}`;
};

/** "2026-10-26" → "26/10/2026" */
export const formatearFecha = (fechaIso: string): string => fechaIso.split('-').reverse().join('/');
