from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from src.produccion import exceptions


class Producto(BaseModel):
    id: int
    nombre: str
    unidadMedida: str
    cantidad_por_envase: Optional[float] = None
    peso_unidad_g: Optional[float] = None
    activo: bool
    model_config = ConfigDict(from_attributes=True)


class LoteProduccionCreate(BaseModel):
    # un producto activo dado de alta en el ABM de productos
    producto_id: int
    fecha: date
    # en la unidad de medida del producto
    cantidad: float = Field(allow_inf_nan=False)

    @field_validator("fecha")
    @classmethod
    def validar_fecha_no_futura(cls, v: date) -> date:
        if v > date.today():
            raise exceptions.FechaLoteInvalida()
        return v

    @field_validator("cantidad")
    @classmethod
    def validar_cantidad_positiva(cls, v: float) -> float:
        if v <= 0:
            raise exceptions.CantidadInvalida()
        return v


class InsumoLoteCreate(BaseModel):
    insumo_id: int
    # en la unidad de medida del insumo (si el insumo está en kilogramos, se cargan kilogramos)
    cantidad: float = Field(allow_inf_nan=False)

    @field_validator("cantidad")
    @classmethod
    def validar_cantidad_positiva(cls, v: float) -> float:
        if v <= 0:
            raise exceptions.CantidadInsumoInvalida()
        return v


class AsociarInsumos(BaseModel):
    insumos: List[InsumoLoteCreate]

    @field_validator("insumos")
    @classmethod
    def validar_insumos(cls, v: List[InsumoLoteCreate]) -> List[InsumoLoteCreate]:
        if not v:
            raise exceptions.InsumosRequeridos()
        ids = [i.insumo_id for i in v]
        if len(ids) != len(set(ids)):
            raise exceptions.InsumoRepetido()
        return v


class InsumoResumen(BaseModel):
    id: int
    nombre: str
    lote: str
    medida: str
    model_config = ConfigDict(from_attributes=True)


class InsumoDisponible(InsumoResumen):
    stock: float
    fechaVencimiento: Optional[datetime]
    tipo_insumo_id: Optional[int] = None
    estadoVencimiento: Optional[str] = None


class InsumoLote(BaseModel):
    insumo: InsumoResumen
    cantidad: float
    model_config = ConfigDict(from_attributes=True)


class LoteProduccion(BaseModel):
    id: int
    codigo: str
    producto: Producto
    fecha: date
    cantidad: float
    responsable_legajo: int
    nombre_responsable: str
    version_receta_id: Optional[int] = None
    checklist_receta_id: Optional[int] = None
    creado_en: datetime
    editable: bool
    insumos: List[InsumoLote]
    rotulado_snapshot: Optional[Dict[str, Any]] = None
    model_config = ConfigDict(from_attributes=True)
