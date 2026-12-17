import asyncio
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from sqlalchemy import text
from src.autenticacion.dependencies import get_usuario_actual, requiere_admin
from src.autenticacion.services import asegurar_usuarios_dev
from src.database import engine, SessionLocal
from src.indentificadorDeQR.snapshot import asegurar_snapshot_diario, regenerar_snapshot_seguro
from src.models import ModeloBase

from src.config import settings
from src.logger import setup_logging

from src.insumos.router import router as insumos_router, operador_router as insumos_operador_router
from src.equipos.router import router as equipos_router
from src.personal.router import router as personal_router
from src.elementosDeLimpieza.router import router as elementoDeLimpieza_router
from src.plan_De_limpieza.router import router as planLimpieza_router
from src.tareas.router import router as tarea_router
from src.auditoria.router import router as auditoria_router
from src.checklist.router import router as checklist_router
from src.plan_de_calibracion.router import router as plan_de_calibracion_router
from src.dashboard.router import router as dashboard_router
from src.autenticacion.router import router as autenticacion_router
from src.incidentes.router import router as incidentes_router
from src.categorias_incidentes.router import router as categorias_incidentes_router
from src.sectores.router import router as sectores_router
from src.calibracion_realizada.router import router as calibracion_realizada_router
from src.certificado.router import router as certificado_router
from src.certificado.router import archivos_router
from src.tipoCertificado.router import router as tipoCertificado_router
from src.tipoDocumento.router import router as tipoDocumento_router
from src.vencimientos.router import router as vencimientos_router
from fastapi.middleware.cors import CORSMiddleware
from .insumos_quimicos.router import router as insumos_quimicos_router
from src.documentos.router import router as documentos_router
from src.notificaciones.router import router as notificaciones_router
from src.informes.router import router as informes_router
from src.motivoNoRealizado.router import router as motivo_router
from src.qrCode.router import router as qrCode_router
from src.indentificadorDeQR.router import router as IdentificadorQR
from src.AcercaDeNostros.router import router as AcercaDeNostrosRouter
from src.produccion.router import lotes_router
from src.producto.router import router as producto_router
from src.controlesAmbientales.router import router as controles_ambientales_router
from src.rotulado.router import router as rotulado_router
from src.tipoInsumo.router import router as tipo_insumo_router
from src.proveedores.router import router as proveedores_router
from src.unidadesMedida.router import router as unidades_medida_router
from src.unidadesMedida.services import asegurar_unidades_base
from src.recetas.router import router as recetas_router
from src.configuracion.router import router as configuracion_router
from src.rotulado_frontal.router import router as rotulado_frontal_router
from src.rotulado_frontal.services import asegurar_datos_iniciales as asegurar_parametros_rotulado
from src.nutricion.router import router as nutricion_router
from src.alergenos.router import router as alergeno_router
from src.utils.router import router as pdf_router

ENV = settings.ENV.upper()
ROOT_PATH = getattr(settings, f"ROOT_PATH_{ENV}", "")

setup_logging()

async def _tarea_diaria_snapshot_vista_publica() -> None:
    while True:
        try:
            await asyncio.sleep(86400)
            with SessionLocal() as db:
                regenerar_snapshot_seguro(db)
        except asyncio.CancelledError:
            break
        except Exception:
            continue


@asynccontextmanager
async def db_creation_lifespan(app: FastAPI):
    ModeloBase.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        cols_lote = {row[1] for row in conn.execute(text("PRAGMA table_info(lotes_produccion)")).fetchall()}
        if "rotulado_snapshot_json" not in cols_lote:
            conn.execute(text("ALTER TABLE lotes_produccion ADD COLUMN rotulado_snapshot_json TEXT"))
        cols_aud = {row[1] for row in conn.execute(text("PRAGMA table_info(auditoria)")).fetchall()}
        if "usuario_legajo" not in cols_aud:
            conn.execute(text("ALTER TABLE auditoria ADD COLUMN usuario_legajo INTEGER"))
        if "usuario_nombre" not in cols_aud:
            conn.execute(text("ALTER TABLE auditoria ADD COLUMN usuario_nombre VARCHAR(150)"))
    with SessionLocal() as db:
        asegurar_parametros_rotulado(db)
    if ENV == "DEV":
        with SessionLocal() as db:
            asegurar_usuarios_dev(db)
            from src.tipoDocumento.services import asegurar_tipos_base
            asegurar_unidades_base(db)
            from src.nutricion.services import asegurar_parametros_defecto
            asegurar_parametros_defecto(db)
            asegurar_tipos_base(db)
    with SessionLocal() as db:
        asegurar_snapshot_diario(db)
    tarea_snapshot = asyncio.create_task(_tarea_diaria_snapshot_vista_publica())
    try:
        yield
    finally:
        tarea_snapshot.cancel()
        try:
            await tarea_snapshot
        except asyncio.CancelledError:
            pass

app = FastAPI(root_path=ROOT_PATH, lifespan=db_creation_lifespan)


@app.middleware("http")
async def limpiar_usuario_auditoria_middleware(request, call_next):
    from src.auditoria.services import establecer_usuario_auditoria
    establecer_usuario_auditoria(None, None)
    try:
        return await call_next(request)
    finally:
        establecer_usuario_auditoria(None, None)

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Identificador-Unico"],
)

SOLO_ADMIN = [Depends(requiere_admin)]
SESION = [Depends(get_usuario_actual)]

app.include_router(insumos_router, prefix="/insumos", tags=["Insumos"], dependencies=SOLO_ADMIN)
app.include_router(insumos_operador_router, dependencies=SESION)
app.include_router(equipos_router, prefix="/equipos", tags=["Equipos"], dependencies=SOLO_ADMIN)
app.include_router(personal_router, prefix="/personal", tags=["Personal"], dependencies=SOLO_ADMIN)
app.include_router(elementoDeLimpieza_router, dependencies=SOLO_ADMIN)
app.include_router(insumos_quimicos_router, dependencies=SESION)
app.include_router(auditoria_router, dependencies=SOLO_ADMIN)
app.include_router(planLimpieza_router, dependencies=SOLO_ADMIN)
app.include_router(tarea_router, dependencies=SOLO_ADMIN)
app.include_router(checklist_router)
app.include_router(dashboard_router, dependencies=SOLO_ADMIN)
app.include_router(incidentes_router, dependencies=SESION)
app.include_router(categorias_incidentes_router, dependencies=SESION)
app.include_router(certificado_router, dependencies=SOLO_ADMIN)
app.include_router(archivos_router)
app.include_router(tipoCertificado_router, dependencies=SOLO_ADMIN)
app.include_router(tipoDocumento_router, dependencies=SOLO_ADMIN)
app.include_router(vencimientos_router, dependencies=SOLO_ADMIN)
app.include_router(autenticacion_router, prefix="/autenticacion", tags=["Autenticación"])
app.include_router(plan_de_calibracion_router)
app.include_router(sectores_router, prefix="/sectores", tags=["Sectores"], dependencies=SOLO_ADMIN)
app.include_router(calibracion_realizada_router)
app.include_router(documentos_router, dependencies=SESION)
app.include_router(notificaciones_router, dependencies=SESION)
app.include_router(informes_router, dependencies=SOLO_ADMIN)
app.include_router(motivo_router, prefix="/checklist/motivos")
app.include_router(motivo_router, prefix="/motivos")
# --- Configuración (solo admin) ---
# generar el QR habilita la vista pública: solo admin
app.include_router(qrCode_router, dependencies=SOLO_ADMIN)
# mezcla endpoints públicos (los que usa el QR) y de admin: cada endpoint define su permiso
app.include_router(IdentificadorQR)
app.include_router(configuracion_router, dependencies=SOLO_ADMIN)
app.include_router(AcercaDeNostrosRouter)
app.include_router(lotes_router, dependencies=SESION)
app.include_router(producto_router, dependencies=SESION)
app.include_router(controles_ambientales_router, dependencies=SOLO_ADMIN)
app.include_router(rotulado_router)
app.include_router(tipo_insumo_router, dependencies=SESION)
app.include_router(proveedores_router, dependencies=SESION)
app.include_router(unidades_medida_router, dependencies=SESION)
app.include_router(recetas_router)
app.include_router(rotulado_frontal_router, prefix="/rotulado-frontal", tags=["Rotulado frontal"], dependencies=SESION)
app.include_router(nutricion_router)
app.include_router(alergeno_router, dependencies=SOLO_ADMIN)
app.include_router(pdf_router,dependencies=SESION)
