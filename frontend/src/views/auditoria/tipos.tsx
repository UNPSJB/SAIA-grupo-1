export type AccionAuditoria = "CREAR" | "MODIFICAR" | "ELIMINAR" | "crear" | "modificar" | "eliminar" | string;

export interface Auditoria {
  id: number;
  usuario_legajo?: number | null;
  usuario_nombre?: string | null;
  tabla: string;
  registro_id: number;
  accion: AccionAuditoria;
  campo?: string | null;
  valor_previo?: string | null;
  valor_posterior?: string | null;
  creado_el: string;
}
