from datetime import date, datetime
import json
from typing import Any, Dict, List, Optional
from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.insumos.models import Insumo
from src.models import ModeloBase
from src.personal.models import Personal
from src.producto.models import Producto


class LoteProduccion(ModeloBase):
    __tablename__ = "lotes_produccion"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), index=True)
    fecha: Mapped[date] = mapped_column(Date, index=True)
    cantidad: Mapped[float] = mapped_column()
    responsable_legajo: Mapped[int] = mapped_column(ForeignKey("personal.legajo"), index=True)
    version_receta_id: Mapped[Optional[int]] = mapped_column(
        Integer, index=True, nullable=True
    )
    checklist_receta_id: Mapped[Optional[int]] = mapped_column(
        Integer, index=True, nullable=True
    )
    rotulado_snapshot_json: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, default=None
    )
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    producto: Mapped[Producto] = relationship(lazy="joined")
    responsable: Mapped[Personal] = relationship(lazy="joined")
    insumos: Mapped[List["InsumoLote"]] = relationship(
        back_populates="lote", cascade="all, delete-orphan", lazy="selectin", order_by="InsumoLote.id"
    )

    @property
    def nombre_responsable(self) -> str:
        return f"{self.responsable.nombre} {self.responsable.apellido}"

    @property
    def editable(self) -> bool:
        return self.fecha >= date.today()

    @property
    def rotulado_snapshot(self) -> Optional[Dict[str, Any]]:
        if not self.rotulado_snapshot_json:
            return None
        try:
            data = json.loads(self.rotulado_snapshot_json)
            return data if isinstance(data, dict) else None
        except Exception:
            return None


class InsumoLote(ModeloBase):
    """Cuánto se usó de un insumo del maestro en un lote, en la unidad de medida del insumo."""

    __tablename__ = "insumos_lote"
    # el mismo insumo no puede asociarse dos veces al mismo lote
    __table_args__ = (UniqueConstraint("lote_id", "insumo_id"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    lote_id: Mapped[int] = mapped_column(ForeignKey("lotes_produccion.id", ondelete="CASCADE"), index=True)
    insumo_id: Mapped[int] = mapped_column(ForeignKey("insumos.id"), index=True)
    cantidad: Mapped[float] = mapped_column()

    lote: Mapped[LoteProduccion] = relationship(back_populates="insumos")
    insumo: Mapped[Insumo] = relationship(back_populates="lotes_asociados", lazy="joined")
