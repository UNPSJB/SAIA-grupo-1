from datetime import date, datetime
import json
from typing import Any, Dict, List, Optional
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from src.insumos.models import Insumo
from src.insumos.services import leer_insumo, calcular_estado_vencimiento_insumo
from src.produccion import exceptions, schemas
from src.produccion.constants import INTENTOS_CODIGO_LOTE
from src.produccion.models import InsumoLote, LoteProduccion
from src.producto.models import Producto

def obtener_lotes_para_exportar(
    db: Session,
    producto_id: Optional[int] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    busqueda: Optional[str] = None,
) -> List[Dict[str, Any]]:
    lotes = listar_lotes(db, producto_id=producto_id, desde=desde, hasta=hasta)
    term = busqueda.lower().strip() if busqueda else None
    filas: List[Dict[str, Any]] = []

    for l in lotes:
        unidad = ""
        nombre_producto = "-"
        if getattr(l, "producto", None):
            nombre_producto = getattr(l.producto, "nombre", "-") or "-"
            unidad_raw = getattr(l.producto, "unidadMedida", "")
            unidad = unidad_raw.value if hasattr(unidad_raw, "value") else str(unidad_raw or "")

        responsable = "-"
        legajo_str = str(getattr(l, "responsable_legajo", "") or "")
        if getattr(l, "responsable", None):
            nombre = getattr(l.responsable, "nombre", "") or ""
            apellido = getattr(l.responsable, "apellido", "") or ""
            responsable = f"{nombre} {apellido}".strip() or f"Legajo #{legajo_str}"
        elif legajo_str:
            responsable = f"Legajo #{legajo_str}"

        if term:
            coincide = (
                term in (l.codigo or "").lower()
                or term in nombre_producto.lower()
                or term in responsable.lower()
                or term in legajo_str
            )
            if not coincide:
                continue

        fecha_str = l.fecha.strftime("%d/%m/%Y") if isinstance(l.fecha, date) else str(l.fecha)
        cantidad_str = f"{l.cantidad} {unidad}".strip()

        filas.append({
            "codigo": l.codigo,
            "fecha": fecha_str,
            "producto": nombre_producto,
            "cantidad": cantidad_str,
            "responsable": responsable,
            "insumos": len(l.insumos) if getattr(l, "insumos", None) else 0,
            "estado": "Abierto" if l.editable else "Cerrado",
        })

    return filas

def leer_producto_activo(db: Session, producto_id: int) -> Producto:
    """Los productos se dan de alta en el ABM de productos; a uno dado de baja no se le registran lotes."""
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise exceptions.ProductoNoEncontrado()
    if not producto.activo:
        raise exceptions.ProductoInactivo()
    return producto


def _siguiente_codigo(db: Session, fecha: date) -> str:
    """Código `L-AAAAMMDD-NN`: fecha del lote + número correlativo dentro de ese día."""
    prefijo = f"L-{fecha:%Y%m%d}"
    codigos = db.scalars(select(LoteProduccion.codigo).where(LoteProduccion.fecha == fecha)).all()
    ultimo = max((int(c.rsplit("-", 1)[1]) for c in codigos if c.startswith(prefijo)), default=0)
    return f"{prefijo}-{ultimo + 1:02d}"


def construir_snapshot_rotulado_lote(
    db: Session,
    producto_id: int,
    codigo_lote: str,
    version_receta_id: Optional[int] = None,
) -> Optional[str]:
    producto = db.get(Producto, producto_id)
    if not producto:
        return None

    snapshot: Dict[str, Any] = {
        "fecha_snapshot": datetime.now().isoformat(),
        "codigo_lote": codigo_lote,
        "producto": {
            "id": producto.id,
            "nombre": producto.nombre,
            "unidad_medida": producto.unidadMedida,
            "equivalencia_gramos_unidad": producto.equivalencia_gramos_unidad,
            "cantidad_por_envase": producto.cantidad_por_envase,
            "peso_unidad_g": producto.peso_unidad_g,
            "tamano_porcion_g": producto.tamano_porcion_g,
            "porciones_por_envase": producto.porciones_por_envase,
            "conservacion": producto.conservacion,
            "aplica_rotulado": bool(getattr(producto, "aplica_rotulado", True)),
        },
        "receta": None,
        "rotulo": None,
    }

    try:
        from src.recetas.models import Receta, VersionReceta

        ver = db.get(VersionReceta, version_receta_id) if version_receta_id else None
        rec = db.get(Receta, ver.receta_id) if ver else db.scalar(
            select(Receta).where(Receta.id_producto == producto_id, Receta.activo == True)
        )
        if rec and not ver:
            ver = rec.version_actual
        if rec:
            snapshot["receta"] = {
                "id": rec.id,
                "nombre": rec.nombre,
                "version_id": ver.id if ver else None,
                "version": ver.version if ver else None,
                "rendimiento_final": float(ver.rendimiento_final if ver and ver.rendimiento_final else rec.rendimiento_final),
            }
    except Exception:
        pass

    try:
        from src.rotulado.services import (
            obtener_o_crear_borrador,
            obtener_lista_rotulo,
            mapear_respuesta_borrador,
        )

        borrador = obtener_o_crear_borrador(db, producto_id)
        lista = obtener_lista_rotulo(db, producto_id)
        resp = mapear_respuesta_borrador(db, borrador, lista)
        snapshot["rotulo"] = {
            "denominacion_venta": resp.denominacion_venta,
            "contenido_neto": resp.contenido_neto,
            "rnpa_rppa": resp.rnpa_rppa,
            "rne": resp.rne,
            "lote": codigo_lote,
            "fecha_duracion": resp.fecha_duracion,
            "instrucciones_conservacion": resp.instrucciones_conservacion,
            "porcion": resp.porcion,
            "porciones_por_envase": resp.porciones_por_envase,
            "lista_ingredientes_texto": resp.lista_ingredientes_texto,
            "texto_alergenos": resp.texto_alergenos,
            "texto_puede_contener": resp.texto_puede_contener,
            "tabla_nutricional_incompleta": resp.tabla_nutricional_incompleta,
            "octogonos": [{"id": o.id, "texto": o.texto, "tipo": o.tipo} for o in (resp.octogonos or [])],
            "filas_tabla_nutricional": [f.model_dump() for f in (resp.filas_tabla_nutricional or [])],
        }
    except Exception:
        pass

    return json.dumps(snapshot, ensure_ascii=False)


def registrar_lote(db: Session, legajo_responsable: int, datos: schemas.LoteProduccionCreate) -> LoteProduccion:
    producto = leer_producto_activo(db, datos.producto_id)
    for _ in range(INTENTOS_CODIGO_LOTE):
        try:
            codigo = _siguiente_codigo(db, datos.fecha)
            snapshot_json = construir_snapshot_rotulado_lote(db, producto.id, codigo)
            lote = LoteProduccion(
                codigo=codigo,
                producto_id=producto.id,
                fecha=datos.fecha,
                cantidad=datos.cantidad,
                responsable_legajo=legajo_responsable,
                rotulado_snapshot_json=snapshot_json,
            )
            db.add(lote)
            db.commit()
            db.refresh(lote)
            return lote
        except IntegrityError:
            db.rollback()
    raise exceptions.CodigoLoteNoGenerado()


def leer_lote(db: Session, lote_id: int) -> LoteProduccion:
    lote = db.get(LoteProduccion, lote_id)
    if lote is None:
        raise exceptions.LoteNoEncontrado()
    return lote


def _leer_lote_editable(db: Session, lote_id: int) -> LoteProduccion:
    lote = leer_lote(db, lote_id)
    if not lote.editable:
        raise exceptions.LoteCerrado()
    return lote


def listar_lotes(
    db: Session,
    producto_id: Optional[int] = None,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    version_receta_id: Optional[int] = None,
) -> List[LoteProduccion]:
    if desde is not None and desde < date(2000, 1, 1):
        raise exceptions.RangoFechasInvalido()
    if desde is not None and hasta is not None and desde > hasta:
        raise exceptions.RangoFechasInvalido()
    consulta = select(LoteProduccion)
    if producto_id is not None:
        consulta = consulta.where(LoteProduccion.producto_id == producto_id)
    if version_receta_id is not None:
        consulta = consulta.where(LoteProduccion.version_receta_id == version_receta_id)
    if desde is not None:
        consulta = consulta.where(LoteProduccion.fecha >= desde)
    if hasta is not None:
        consulta = consulta.where(LoteProduccion.fecha <= hasta)
    consulta = consulta.order_by(LoteProduccion.fecha.desc(), LoteProduccion.id.desc())
    return list(db.scalars(consulta).unique().all())


# ------------------------------------------------------------------ insumos del lote


def listar_insumos_disponibles(db: Session, tipo_id: Optional[int] = None) -> List[Insumo]:
    """Insumos activos del maestro que todavía tienen stock para usar en un lote."""
    consulta = select(Insumo).where(Insumo.activo, Insumo.stock > 0)
    if tipo_id is not None:
        consulta = consulta.where(Insumo.tipo_insumo_id == tipo_id)
    consulta = consulta.order_by(Insumo.fechaVencimiento.asc().nulls_last(), func.lower(Insumo.nombre))
    insumos = list(db.scalars(consulta).all())
    disponibles: List[Insumo] = []
    for i in insumos:
        estado, _ = calcular_estado_vencimiento_insumo(i.fechaVencimiento, i.stock)
        if estado == "VENCIDO":
            continue
        setattr(i, "estadoVencimiento", estado)
        disponibles.append(i)
    return disponibles


def asociar_insumos(db: Session, lote_id: int, datos: schemas.AsociarInsumos) -> LoteProduccion:
    """Asocia los insumos al lote y descuenta lo usado del stock. Si alguno falla no se guarda ninguno."""
    lote = _leer_lote_editable(db, lote_id)
    ya_asociados = {i.insumo_id for i in lote.insumos}
    hoy = date.today()
    try:
        for item in datos.insumos:
            insumo = leer_insumo(db, item.insumo_id)
            if insumo.id in ya_asociados:
                raise exceptions.InsumoYaAsociado()
            if insumo.fechaVencimiento:
                f_venc = (
                    insumo.fechaVencimiento.date()
                    if isinstance(insumo.fechaVencimiento, datetime)
                    else insumo.fechaVencimiento
                )
                if f_venc < hoy or (lote.fecha and f_venc < lote.fecha):
                    raise exceptions.InsumoVencido()
            if item.cantidad > insumo.stock:
                raise exceptions.StockInsuficiente()
            insumo.stock -= item.cantidad
            lote.insumos.append(InsumoLote(insumo=insumo, cantidad=item.cantidad))
        db.commit()
    except Exception:
        # descarta también los descuentos de stock que ya se hubieran hecho en la sesión
        db.rollback()
        raise
    db.refresh(lote)
    try:
        from src.rotulado.services import sincronizar_lista_desde_lote
        sincronizar_lista_desde_lote(db, lote.producto_id, lote_id=lote.id)
    except Exception:
        pass
    return lote


def quitar_insumo(db: Session, lote_id: int, insumo_id: int) -> LoteProduccion:
    """Quita un insumo asociado por error y le devuelve al stock la cantidad que se había descontado."""
    lote = _leer_lote_editable(db, lote_id)
    asociacion = next((i for i in lote.insumos if i.insumo_id == insumo_id), None)
    if asociacion is None:
        raise exceptions.InsumoNoAsociado()
    asociacion.insumo.stock += asociacion.cantidad
    lote.insumos.remove(asociacion)
    db.commit()
    db.refresh(lote)
    try:
        from src.rotulado.services import sincronizar_lista_desde_lote
        sincronizar_lista_desde_lote(db, lote.producto_id, lote_id=lote.id)
    except Exception:
        pass
    return lote
