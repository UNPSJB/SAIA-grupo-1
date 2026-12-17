import io
import json
import random
import shutil
import sys
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import UploadFile
from sqlalchemy import select
from src.database import SessionLocal, engine
from src.models import ModeloBase

from src.personal.models import Personal
from src.personal.services import crear_personal
from src.personal.schemas import PersonalCreate, Capacidades
from src.autenticacion.services import asegurar_usuarios_dev, hashear_contrasenia

from src.insumos.models import Insumo
from src.unidadesMedida.models import UnidadMedida as UnidadMedidaModel
from src.unidadesMedida.schemas import UnidadMedidaCreate
from src.unidadesMedida.services import asegurar_unidades_base, crear_unidad_medida
from src.insumos_quimicos.models import InsumoQuimico
from src.insumos_quimicos.services import InsumoQuimicoService
from src.insumos_quimicos.schemas import InsumoQuimicoCreate
from src.insumos_quimicos.constants import TipoQuimicoEnum

from src.equipos.services import crear_equipo
from src.equipos.schemas import EquipoCreate
from src.equipos.models import Categoria, Estado, Equipo

from src.sectores.services import crear_sector
from src.sectores.schemas import SectorCreate
from src.sectores.models import Sector

from src.elementosDeLimpieza.services import crear_elementoDeLimpieza
from src.elementosDeLimpieza.schemas import ElementoDeLimpiezaCreate
from src.elementosDeLimpieza.models import ElementoDeLimpieza

from src.plan_De_limpieza.services import crear_plan
from src.plan_De_limpieza.schemas import PlanDeLimpiezaCreate
from src.plan_De_limpieza.models import Plan_de_Limpieza

from src.tareas.services import crear_tarea
from src.tareas.schemas import TareaCreate
from src.tareas.models import Frecuencia, Tarea

from src.checklist.services import generar_checklist, completar_tarea
from src.checklist.schemas import ChecklistGenerar, CompletarTareaSchema, InsumoUtilizadoPlaceholder
from src.checklist.models import Checklist, ChecklistItem, EstadoTareaItem, ChecklistItemHistorial, ReasignacionPendiente
from src.recetas.models import Receta, VersionReceta, RecetaDetalle
from src.nutricion.services import migrar_columnas_nutricionales, asegurar_parametros_defecto, calcular_informacion_nutricional

from src.documentos.models import Documento, VersionDocumento
from src.documentos.services import crear_documento, subir_nueva_version, STORAGE_DIR as STORAGE_DOCUMENTOS
from src.tipoDocumento.models import TipoDocumento as TipoDocModel
from src.tipoDocumento.services import asegurar_tipos_base

from src.plan_de_calibracion.models import Plan_de_Calibracion
from src.calibracion_realizada.models import Calibracion_Realizada
from src.calibracion_realizada.services import ARCHIVOS_DIR as carpeta_calibraciones

from src.categorias_incidentes.models import CategoriaIncidente
from src.categorias_incidentes.services import crear_categoria
from src.categorias_incidentes.schemas import CategoriaIncidenteCreate

from src.incidentes.models import Incidente
from src.incidentes.constants import EstadoIncidente, TipoIncidente

from src.tipoCertificado.models import TipoCertificado
from src.tipoCertificado.services import crear_tipo_certificado
from src.certificado.models import Certificado
from src.certificado.services import crear_certificado, ARCHIVOS_DIR as carpeta_certificados

from src.motivoNoRealizado.models import MotivoNoRealizado

from src.notificaciones.models import Notificacion

from src.producto.models import Producto
from src.produccion.models import LoteProduccion, InsumoLote

from src.controlesAmbientales.models import ControlAmbiental, VisitaControlAmbiental, TipoControlAmbiental
from src.controlesAmbientales.services import crear_control_ambiental, STORAGE_DIR as STORAGE_CONTROLES

from src.indentificadorDeQR.models import IndentificadorUnico
from src.indentificadorDeQR.snapshot import regenerar_snapshot_seguro
from src.AcercaDeNostros.models import AcercaDeNosotros

from src.auditoria.models import Auditoria, AccionAuditoria
from src.rotulado.services import guardar_lista_rotulo
from src.rotulado.models import FormatoDeclaracionAditivos
from src.rotulado import schemas as rotulado_schemas
from src.alergenos.models import Alergeno
from src.tipoInsumo.models import TipoInsumo, Aditivo
from src.tipoInsumo.schemas import TipoInsumoCreate
from src.tipoInsumo.services import crear_tipo_insumo
from src.recetas.models import ChecklistReceta, ChecklistRecetaItem, EstadoEtapaRecetaItem
from src.proveedores.models import Proveedor
from src.proveedores.schemas import ProveedorCreate
from src.proveedores.services import crear_proveedor
from src.rotulado.services import guardar_lista_rotulo, obtener_o_crear_borrador, autocompletar_datos_borrador
from src.rotulado.models import FormatoDeclaracionAditivos
from src.rotulado import schemas as rotulado_schemas
from src.rotulado_frontal.services import (
    asegurar_datos_iniciales as asegurar_rotulado_frontal,
    calcular_rotulado as calcular_rotulado_frontal,
    calcular_desde_nutricion_producto,
)
from src.rotulado_frontal.schemas import CalculoIn as RotuladoFrontalCalculoIn
from src.utils.models import PD_EFE
from src.utils.pdf import _obtener_o_crear_config_pdf

INSUMOS = [
    ("Harina 000", "HAR3-2409", 12, 150, 450.0, 320.0, "kilogramos"),
    ("Harina 000 Cañuelas", "HAR3-2411", 5, 95, 150.0, 45.0, "kilogramos"),
    ("Harina 000 Chacabuco", "HAR3-2408", 20, 70, 100.0, 15.0, "kilogramos"),
    ("Harina 000 Morixe", "HAR3-2407", 35, 60, 200.0, 0.0, "kilogramos"),
    ("Harina 0000", "HAR4-2409", 12, 140, 300.0, 210.0, "kilogramos"),
    ("Harina 0000 Pureza", "HAR4-2411", 4, 85, 120.0, 28.0, "kilogramos"),
    ("Harina Integral Fina", "HIN-2409", 10, 180, 120.0, 85.0, "kilogramos"),
    ("Harina Integral Gruesa", "HIG-2408", 25, 65, 50.0, 10.0, "kilogramos"),
    ("Harina de Centeno", "HCE-2407", 40, 50, 40.0, 0.0, "kilogramos"),
    ("Manteca", "MAN-2409", 6, 45, 80.0, 45.0, "kilogramos"),
    ("Manteca La Serenísima Clásica", "MAN-2411", 3, 55, 100.0, 75.0, "kilogramos"),
    ("Manteca Sancor Extra", "MAN-2410", 8, 38, 50.0, 12.0, "kilogramos"),
    ("Manteca Milkaut Repostera", "MAN-2408", 25, 42, 60.0, 0.0, "kilogramos"),
    ("Azucar Comun", "AZC-2408", 30, 365, 200.0, 145.0, "kilogramos"),
    ("Azucar Comun Ledesma Lote B", "AZC-2411", 5, 210, 120.0, 22.0, "kilogramos"),
    ("Azucar Rubio Mascabo", "AZR-2409", 15, 180, 40.0, 8.0, "kilogramos"),
    ("Azucar Impalpable", "AZI-2408", 30, 300, 50.0, 32.0, "kilogramos"),
    ("Azucar Comun Lote Cero", "AZC-2407", 60, 200, 150.0, 0.0, "kilogramos"),
    ("Huevos", "HUE-2409", 4, 28, 720.0, 480.0, "unidades"),
    ("Huevos Medianos San Antonio", "HUE-2411", 2, 24, 360.0, 90.0, "unidades"),
    ("Huevos Especiales Pasados", "HUE-2408", 18, 22, 180.0, 20.0, "unidades"),
    ("Huevos Maple Historico", "HUE-2407", 35, 30, 360.0, 0.0, "unidades"),
    ("Leche Entera", "LEC-2409", 8, 32, 120.0, 68.0, "litros"),
    ("Leche Entera Larga Vida", "LEC-2411", 2, 75, 160.0, 140.0, "litros"),
    ("Leche Descremada", "LEC-2408", 14, 40, 50.0, 8.0, "litros"),
    ("Leche Entera Agotada", "LEC-2407", 25, 35, 100.0, 0.0, "litros"),
    ("Crema de Leche", "CRE-2409", 14, -2, 30.0, 12.0, "litros"),
    ("Crema de Leche Pastelera", "CRE-2411", 2, 28, 45.0, 38.0, "litros"),
    ("Crema de Leche Doble", "CRE-2410", 6, 30, 20.0, 6.0, "litros"),
    ("Crema de Leche Cero", "CRE-2408", 22, 25, 30.0, 0.0, "litros"),
    ("Queso Crema", "QCR-2409", 7, 35, 40.0, 18.0, "kilogramos"),
    ("Queso de Maquina", "QMA-2410", 5, 6, 25.0, 7.5, "kilogramos"),
    ("Ricota Fresca Magra", "RIC-2410", 8, 28, 20.0, 16.0, "kilogramos"),
    ("Queso Barra Tybo", "QTY-2411", 2, 45, 60.0, 52.0, "kilogramos"),
    ("Queso Sardo Rallado", "QSA-2408", 22, 60, 15.0, 3.5, "kilogramos"),
    ("Queso de Maquina Historico", "QMA-2407", 35, 30, 30.0, 0.0, "kilogramos"),
    ("Levadura Fresca", "LEV-2409", 6, 4, 20.0, 9.5, "kilogramos"),
    ("Levadura Prensada Calsa", "LEV-2411", 2, 24, 35.0, 30.0, "kilogramos"),
    ("Levadura Seca Instantanea", "LSI-2409", 15, 300, 25.0, 18.0, "kilogramos"),
    ("Levadura Fresca Lote Anterior", "LEV-2408", 20, 26, 15.0, 3.0, "kilogramos"),
    ("Levadura Agotada", "LEV-2407", 30, 25, 20.0, 0.0, "kilogramos"),
    ("Sal Fina", "SAL-2407", 60, 365, 50.0, 42.0, "kilogramos"),
    ("Sal Entrefina Parrillera", "SAL-2409", 15, 365, 30.0, 25.0, "kilogramos"),
    ("Dulce de Leche Repostero", "DDL-2409", 10, 90, 80.0, 55.0, "kilogramos"),
    ("Dulce de Leche Repostero Vacalin", "DDL-2411", 4, 75, 50.0, 15.0, "kilogramos"),
    ("Dulce de Leche Familiar", "DDL-2408", 35, 60, 25.0, 4.0, "kilogramos"),
    ("Dulce de Leche Lote Cero", "DDL-2407", 50, 45, 40.0, 0.0, "kilogramos"),
    ("Chocolate Cobertura Semiamargo", "CHO-2408", 20, 180, 40.0, 26.0, "kilogramos"),
    ("Gotas de Chocolate Blanco", "CHB-2408", 22, 190, 25.0, 17.0, "kilogramos"),
    ("Cacao Amargo en Polvo", "CAC-2408", 25, 270, 20.0, 14.5, "kilogramos"),
    ("Chocolate Cobertura con Leche", "CHL-2410", 10, 120, 30.0, 7.0, "kilogramos"),
    ("Chocolate Blanco Barra", "CHB-2407", 40, 110, 20.0, 3.5, "kilogramos"),
    ("Chocolate Cobertura Cero", "CHO-2407", 55, 60, 35.0, 0.0, "kilogramos"),
    ("Aceite de Girasol", "ACE-2408", 25, 200, 60.0, 38.0, "litros"),
    ("Aceite de Girasol Alto Oleico", "ACE-2411", 5, 160, 30.0, 6.0, "litros"),
    ("Esencia de Vainilla", "VAI-2407", 45, 300, 4000.0, 2600.0, "mililitros"),
    ("Esencia de Vainilla Repostera", "VAI-2411", 4, 210, 1000.0, 250.0, "mililitros"),
    ("Polvo de Hornear", "PHO-2408", 20, 240, 8000.0, 5800.0, "gramos"),
    ("Polvo Leudante Especial", "PHO-2411", 5, 180, 2000.0, 400.0, "gramos"),
    ("Canela Molida", "CAN-2407", 40, 280, 6000.0, 4100.0, "gramos"),
    ("Membrillo", "MEM-2409", 8, 120, 50.0, 36.0, "kilogramos"),
    ("Dulce de Membrillo en Pan", "MEM-2411", 3, 95, 30.0, 7.0, "kilogramos"),
    ("Jamon Cocido", "JAM-2410", 10, 28, 15.0, 5.0, "kilogramos"),
    ("Jamon Cocido Primera Calidad", "JAM-2411", 2, 32, 25.0, 20.0, "kilogramos"),
    ("Jamon Cocido Feteado", "JAM-2410B", 6, 25, 10.0, 2.5, "kilogramos"),
    ("Jamon Cocido Lote Terminado", "JAM-2408", 25, 30, 15.0, 0.0, "kilogramos"),
    ("Nueces Mariposa", "NUE-2408", 20, 150, 15.0, 6.5, "kilogramos"),
    ("Almendras Peladas", "ALM-2408", 25, 160, 12.0, 7.0, "kilogramos"),
    ("Pasas de Uva", "PAS-2408", 18, 180, 20.0, 12.0, "kilogramos"),
    ("Coco Rallado", "COC-2408", 22, 160, 15.0, 9.5, "kilogramos"),
    ("Almidon de Maiz", "ALM-2407", 40, 330, 40.0, 28.0, "kilogramos"),
    ("Almidon de Maiz Especial", "ALM-2411", 4, 210, 20.0, 5.0, "kilogramos"),
    ("Avena Arrollada Fina", "AVE-2409", 14, 210, 35.0, 24.0, "kilogramos"),
    ("Mermelada de Frutilla", "MER-2409", 9, 120, 30.0, 19.0, "kilogramos"),
    ("Miel Pura", "MIE-2407", 35, 365, 25.0, 18.0, "kilogramos"),
    ("Semillas de Sesamo", "SES-2408", 20, 240, 20.0, 15.0, "kilogramos"),
    ("Semillas de Lino", "LIN-2408", 20, 240, 20.0, 14.0, "kilogramos"),
    ("Agua Potable", "AGU-2401", 1, 365, 10000.0, 8500.0, "litros"),
    ("Carne de Pollo", "POL-2411", 2, 45, 80.0, 65.0, "kilogramos"),
    ("Pan Rallado", "PRL-2411", 5, 120, 60.0, 50.0, "kilogramos"),
    ("Butter (Rebozador con Sal)", "BUT-2411", 7, 150, 15.0, 12.0, "kilogramos"),
]

INSUMOS_QUIMICOS = [
    ("Lavandina Concentrada 55g", TipoQuimicoEnum.DESINFECTANTE, "L", 120.0, "Clorox Profesional"),
    ("Detergente Neutro Espumante", TipoQuimicoEnum.DETERGENTE, "L", 80.0, "Spartan Chemical"),
    ("Amonio Cuaternario 5ta Generacion", TipoQuimicoEnum.DESINFECTANTE, "L", 60.0, "Ecolab"),
    ("Desengrasante Alcalino Pesado", TipoQuimicoEnum.DESENGRASANTE, "L", 50.0, "Diversey"),
    ("Sanitizante Clorado Liquido", TipoQuimicoEnum.SANITIZANTE, "L", 45.0, "Ecolab"),
    ("Detergente Desengrasante de Cocina", TipoQuimicoEnum.DETERGENTE, "L", 40.0, "JohnsonDiversey"),
    ("Alcohol Isopropilico 70 Spray", TipoQuimicoEnum.DESINFECTANTE, "ML", 8000.0, "Química del Sur"),
    ("Limpiavidrios Antiestatico", TipoQuimicoEnum.OTRO, "ML", 5000.0, "Spartan Chemical"),
    ("Jabon Antibacterial Clorhexidina", TipoQuimicoEnum.OTRO, "ML", 6000.0, "Diversey"),
    ("Desinfectante Concentrado Peracetico", TipoQuimicoEnum.SANITIZANTE, "ML", 3500.0, "Ecolab"),
    ("Lustramuebles y Acero Inoxidable", TipoQuimicoEnum.OTRO, "ML", 3000.0, "Spartan Chemical"),
    ("Soda Caustica en Escamas", TipoQuimicoEnum.DESENGRASANTE, "KG", 60.0, "Química Industrial"),
    ("Detergente en Polvo Enzimatico", TipoQuimicoEnum.DETERGENTE, "KG", 50.0, "Spartan Chemical"),
    ("Hipoclorito de Calcio Granulado", TipoQuimicoEnum.DESINFECTANTE, "KG", 35.0, "Clorox Profesional"),
    ("Desincrustante Acido en Escamas", TipoQuimicoEnum.DESENGRASANTE, "KG", 25.0, "Ecolab"),
    ("Pastillas Efervescentes Cloradas", TipoQuimicoEnum.DESINFECTANTE, "G", 2500.0, "Química del Sur"),
    ("Polvo Abrasivo Sanitizante", TipoQuimicoEnum.SANITIZANTE, "G", 4000.0, "Diversey"),
    ("Sal Regeneradora para Ablandador", TipoQuimicoEnum.OTRO, "G", 8000.0, "Química Industrial"),
    ("Toallitas Desinfectantes con Alcohol", TipoQuimicoEnum.DESINFECTANTE, "UN", 90.0, "Química del Sur"),
    ("Pastillas Sanitizantes de Cisterna", TipoQuimicoEnum.SANITIZANTE, "UN", 75.0, "Ecolab"),
    ("Bloque Desincrustante Quimico", TipoQuimicoEnum.OTRO, "UN", 36.0, "Spartan Chemical"),
]

def generar_pdf_valido(titulo: str, subtitulo: str = "") -> bytes:
    stream_content = (
        f"BT\n/F1 18 Tf\n50 720 Td\n({titulo}) Tj\n"
        f"/F1 12 Tf\n0 -30 Td\n({subtitulo}) Tj\nET\n"
    ).encode("latin-1", errors="replace")
    obj5 = b"5 0 obj\n<< /Length " + str(len(stream_content)).encode() + b" >>\nstream\n" + stream_content + b"endstream\nendobj\n"
    obj1 = b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    obj2 = b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    obj3 = b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
    obj4 = b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    header = b"%PDF-1.4\n"
    o1 = len(header)
    o2 = o1 + len(obj1)
    o3 = o2 + len(obj2)
    o4 = o3 + len(obj3)
    o5 = o4 + len(obj4)
    xref_offset = o5 + len(obj5)
    xref = (
        b"xref\n0 6\n"
        b"0000000000 65535 f \n"
        + f"{o1:010d} 00000 n \n".encode()
        + f"{o2:010d} 00000 n \n".encode()
        + f"{o3:010d} 00000 n \n".encode()
        + f"{o4:010d} 00000 n \n".encode()
        + f"{o5:010d} 00000 n \n".encode()
    )
    trailer = b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n" + str(xref_offset).encode() + b"\n%%EOF\n"
    return header + obj1 + obj2 + obj3 + obj4 + obj5 + xref + trailer


def resetear_base_completa():
    ModeloBase.metadata.drop_all(bind=engine)
    ModeloBase.metadata.create_all(bind=engine)


def main() -> None:
    resetear_base_completa()
    db = SessionLocal()

    carpeta_calibraciones.mkdir(parents=True, exist_ok=True)
    carpeta_certificados.mkdir(parents=True, exist_ok=True)
    STORAGE_DOCUMENTOS.mkdir(parents=True, exist_ok=True)
    STORAGE_CONTROLES.mkdir(parents=True, exist_ok=True)

    hoy = datetime.now()

    asegurar_usuarios_dev(db)
    asegurar_unidades_base(db)
    crear_unidad_medida(db, UnidadMedidaCreate(nombre="Toneladas", abreviatura="TN"))
    u_oz = crear_unidad_medida(db, UnidadMedidaCreate(nombre="Onzas", abreviatura="OZ"))
    u_oz_model = db.get(UnidadMedidaModel, u_oz.id)
    if u_oz_model:
        u_oz_model.activo = False
        db.commit()
    unidades_map = {u.nombre.lower(): u.id for u in db.query(UnidadMedidaModel).all()}
    asegurar_tipos_base(db)

    admin_user = db.query(Personal).filter(Personal.usuario == "admin").first()
    operador_user = db.query(Personal).filter(Personal.usuario == "operador").first()
    adminopp_user = db.query(Personal).filter(Personal.usuario == "adminopp").first()

    juan = crear_personal(db, PersonalCreate(documento="30111222", nombre="Juan", apellido="Perez", email="juan.perez@saia.com", capacidad="OPERAR", contrasenia="Clave1234"))
    ana = crear_personal(db, PersonalCreate(documento="30222333", nombre="Ana", apellido="Gomez", email="ana.gomez@saia.com", capacidad="ADMINISTRAR", contrasenia="Clave1234"))
    marcos = crear_personal(db, PersonalCreate(documento="30333444", nombre="Marcos", apellido="Diaz", email="marcos.diaz@saia.com", capacidad="AMBAS", contrasenia="Clave1234"))
    lucia = crear_personal(db, PersonalCreate(documento="30444555", nombre="Lucia", apellido="Fernandez", email="lucia.fernandez@saia.com", capacidad="OPERAR", contrasenia="Clave1234"))
    sofia = crear_personal(db, PersonalCreate(documento="30555666", nombre="Sofia", apellido="Martinez", email="sofia.martinez@saia.com", capacidad="OPERAR", contrasenia="Clave1234"))
    carlos = crear_personal(db, PersonalCreate(documento="30666777", nombre="Carlos", apellido="Ruiz", email="carlos.ruiz@saia.com", capacidad="OPERAR", contrasenia="Clave1234"))
    laura = crear_personal(db, PersonalCreate(documento="30777888", nombre="Laura", apellido="Sanchez", email="laura.sanchez@saia.com", capacidad="ADMINISTRAR", contrasenia="Clave1234"))
    diego = crear_personal(db, PersonalCreate(documento="30888999", nombre="Diego", apellido="Morales", email="diego.morales@saia.com", capacidad="OPERAR", contrasenia="Clave1234"))
    valentina = crear_personal(db, PersonalCreate(documento="30999000", nombre="Valentina", apellido="Castro", email="valentina.castro@saia.com", capacidad="AMBAS", contrasenia="Clave1234"))
    martin = crear_personal(db, PersonalCreate(documento="30000111", nombre="Martin", apellido="Benitez", email="martin.benitez@saia.com", capacidad="OPERAR", contrasenia="Clave1234"))
    pedro_inactivo = crear_personal(db, PersonalCreate(documento="30123987", nombre="Pedro", apellido="Gonzalez", email="pedro.gonzalez@saia.com", capacidad="OPERAR", contrasenia="Clave1234"))
    pedro_inactivo.activo = False
    db.commit()

    proveedores_seed = [
        ProveedorCreate(nombre="Molinos Río de la Plata", cuit="30-50012345-6", contacto="Carlos López", telefono="011-4567-8901", email="ventas@molinos.com.ar", direccion="Av. Paseo Colón 746, CABA"),
        ProveedorCreate(nombre="Lácteos La Serenísima", cuit="30-50111222-3", contacto="Mariana Gómez", telefono="011-4999-1122", email="pedidos@laserenisima.com.ar", direccion="Ruta 7 Km 55, Gral. Rodríguez"),
        ProveedorCreate(nombre="Distribuidora Repostería del Sur", cuit="30-66778899-4", contacto="Jorge Fernández", telefono="011-4222-3344", email="info@reposteriadelsur.com.ar", direccion="Av. Mitre 1250, Avellaneda"),
        ProveedorCreate(nombre="Granja Avícola San Antonio", cuit="30-77889900-5", contacto="Antonio Ruiz", telefono="0220-482-1234", email="ventas@granjasanantonio.com.ar", direccion="Camino Rural s/n, Marcos Paz"),
        ProveedorCreate(nombre="Frigorífico Los Pampeanos", cuit="30-88990011-6", contacto="Roberto Paz", telefono="011-4777-8899", email="contacto@lospampeanos.com.ar", direccion="Av. de los Corrales 2340, Mataderos"),
        ProveedorCreate(nombre="Chocolates y Coberturas Fénix", cuit="30-71234567-8", contacto="Luciana Varela", telefono="011-4301-5566", email="pedidos@chocolatesfenix.com.ar", direccion="Av. San Juan 3400, CABA"),
        ProveedorCreate(nombre="Distribuidora de Especias del Plata", cuit="30-70987654-2", contacto="Esteban Morales", telefono="011-4890-1234", email="ventas@especiasdelplata.com.ar", direccion="Calle 12 N° 456, La Plata"),
        ProveedorCreate(nombre="Ledesma S.A.A.I.", cuit="30-50125432-1", contacto="Martín Soria", telefono="011-4318-8000", email="contacto@ledesma.com.ar", direccion="Av. Corrientes 415, CABA"),
        ProveedorCreate(nombre="Insumos Gastronómicos del Plata (Inactivo)", cuit="30-99887766-5", contacto="Contacto Inactivo", telefono="011-0000-0000", email="inactivo@plata.com.ar", direccion="Sin direccion 123"),
    ]
    for p_data in proveedores_seed:
        crear_proveedor(db, p_data)

    p_inactivo = db.query(Proveedor).filter(Proveedor.nombre == "Insumos Gastronómicos del Plata (Inactivo)").first()
    if p_inactivo:
        p_inactivo.activo = False
        db.commit()

    tipos_insumos_seed = [
        ("Harina", "Harinas de trigo y cereales varios", "kilogramos"),
        ("Sal", "Sal fina y entrefina de uso alimenticio", "kilogramos"),
        ("Levadura", "Levadura biológica fresca y seca para panificación", "kilogramos"),
        ("Manteca", "Materia grasa vacuna para hojaldres y masas", "kilogramos"),
        ("Azúcar", "Azúcar blanco común y rubio", "kilogramos"),
        ("Huevos", "Huevos frescos de gallina seleccionados", "unidades"),
        ("Leche", "Leche entera fluida y en polvo", "litros"),
        ("Crema de Leche", "Crema de leche pasteurizada para repostería", "litros"),
        ("Chocolate", "Chocolate cobertura semiamargo y con leche", "kilogramos"),
        ("Dulce de Leche", "Dulce de leche repostero y tradicional", "kilogramos"),
        ("Queso", "Quesos duros y semiduros para panificados", "kilogramos"),
        ("Aceite", "Aceites vegetales comestibles", "litros"),
        ("Canela", "Canela molida aromática", "gramos"),
        ("Membrillo", "Dulce de membrillo en pan", "kilogramos"),
        ("Fiambres", "Fiambres y embutidos cocidos", "kilogramos"),
        ("Frutos Secos", "Nueces y almendras seleccionadas", "kilogramos"),
        ("Frutas Deshidratadas", "Pasas y desecados", "kilogramos"),
        ("Coco Rallado", "Coco rallado desecado", "kilogramos"),
        ("Almidón de Maíz", "Espesante y base para panificados sin TACC o chipá", "kilogramos"),
        ("Avena", "Avena arrollada fina para cereales y panificación", "kilogramos"),
        ("Mermelada", "Mermeladas de fruta", "kilogramos"),
        ("Miel", "Miel pura de abeja", "kilogramos"),
        ("Semillas", "Semillas varias para terminación y panes especiales", "kilogramos"),
        ("Carne de Pollo", "Pechuga y suprema de pollo fresca deshuesada", "kilogramos"),
        ("Pan Rallado", "Pan rallado de harina de trigo enriquecida Ley 25630, agua, levadura y sal", "kilogramos"),
        ("Butter (Rebozador con Sal)", "Premezcla rebozadora con sal, huevo entero en polvo, especias, harina de soja, almidón de trigo y potenciador de sabor INS 621", "kilogramos"),
        ("Agua Potable", "Agua potable de red filtrada para elaboración alimentaria", "litros"),
    ]
    equivalencias_g_por_tipo = {
        "Huevos": 60.0,
        "Leche": 1030.0,
        "Crema de Leche": 1010.0,
        "Aceite": 920.0,
        "Agua Potable": 1000.0,
    }
    for nom_t, desc_t, um_t in tipos_insumos_seed:
        crear_tipo_insumo(
            db,
            TipoInsumoCreate(
                nombre=nom_t,
                descripcion=desc_t,
                unidad_medida_id=unidades_map[um_t],
                equivalencia_gramos=equivalencias_g_por_tipo.get(nom_t),
            ),
        )

    tipo_inactivo = crear_tipo_insumo(
        db,
        TipoInsumoCreate(
            nombre="Aditivos Discontinuados",
            descripcion="Línea de aditivos y mejoradores discontinuada",
            unidad_medida_id=unidades_map["kilogramos"],
            es_aditivo=True,
            clase_funcional="Conservante",
            numero_ins="INS 200",
        ),
    )
    tipo_inactivo.activo = False
    db.commit()

    alergenos_seed = [
        ("Gluten", "/alergenos/IconoGlutenAlergeno.png"),
        ("Lácteos", "/alergenos/IconoLacteosAlergeno.png"),
        ("Huevo", "/alergenos/IconoHuevoAlergeno.png"),
        ("Soja", "/alergenos/IconoSojaAlergeno.png"),
        ("Cacahuete / Maní", "/alergenos/IconoCacahueteAlergeno.png"),
        ("Frutos de cáscara", "/alergenos/IconoFrutosCascaraAlergeno.png"),
        ("Granos de sésamo", "/alergenos/IconoGranosSesamoAlergeno.png"),
        ("Mostaza", "/alergenos/IconoMostazaAlergeno.png"),
        ("Pescado", "/alergenos/IconoPescadoAlergeno.png"),
        ("Crustáceos", "/alergenos/IconoCrustaceoAlergeno.png"),
        ("Moluscos", "/alergenos/IconoMoluscosAlergeno.png"),
        ("Apio", "/alergenos/IconoApioAlergeno.png"),
        ("Altramuces", "/alergenos/IconoAltramucesAlergeno.png"),
        ("Dióxido de azufre y sulfitos", "/alergenos/IconoDioxidoAzufreSulfitosAlergeno.png"),
    ]
    alergenos_map = {}
    for nom_al, simb_al in alergenos_seed:
        al_obj = Alergeno(nombre=nom_al, simbolo=simb_al)
        db.add(al_obj)
        db.flush()
        alergenos_map[nom_al] = al_obj
    db.commit()

    alergenos_por_tipo = {
        "Harina": ["Gluten"],
        "Avena": ["Gluten"],
        "Manteca": ["Lácteos"],
        "Leche": ["Lácteos"],
        "Crema de Leche": ["Lácteos"],
        "Queso": ["Lácteos"],
        "Dulce de Leche": ["Lácteos"],
        "Huevos": ["Huevo"],
        "Chocolate": ["Lácteos", "Soja"],
        "Frutos Secos": ["Frutos de cáscara"],
        "Semillas": ["Granos de sésamo"],
        "Frutas Deshidratadas": ["Dióxido de azufre y sulfitos"],
        "Pan Rallado": ["Gluten"],
        "Butter (Rebozador con Sal)": ["Huevo", "Gluten", "Soja"],
    }
    for t_obj in db.query(TipoInsumo).all():
        nombres_al = alergenos_por_tipo.get(t_obj.nombre, [])
        if nombres_al:
            t_obj.alergenos = [alergenos_map[n] for n in nombres_al if n in alergenos_map]
    db.commit()

    aditivos_seed = [
        Aditivo(nombre="Sorbato de potasio", clase_funcional="Conservante", numero_ins="202", unidad_medida_id=unidades_map["gramos"], cantidad_referencia=1.0, equivalencia_gramos=1.0, aporta_energia_sodio=False, activo=True),
        Aditivo(nombre="Propionato de calcio", clase_funcional="Conservante", numero_ins="282", unidad_medida_id=unidades_map["gramos"], cantidad_referencia=1.0, equivalencia_gramos=1.0, aporta_energia_sodio=False, activo=True),
        Aditivo(nombre="Lecitina de soja", clase_funcional="Emulsionante", numero_ins="322", unidad_medida_id=unidades_map["gramos"], cantidad_referencia=1.0, equivalencia_gramos=1.0, aporta_energia_sodio=False, activo=True),
        Aditivo(nombre="Bicarbonato de sodio", clase_funcional="Leudante químico", numero_ins="500ii", unidad_medida_id=unidades_map["gramos"], cantidad_referencia=1.0, equivalencia_gramos=1.0, aporta_energia_sodio=True, sodio_mg=27360.0, activo=True),
        Aditivo(nombre="Ácido cítrico", clase_funcional="Acidulante", numero_ins="330", unidad_medida_id=unidades_map["gramos"], cantidad_referencia=1.0, equivalencia_gramos=1.0, aporta_energia_sodio=False, activo=True),
        Aditivo(nombre="Esencia de vainilla natural", clase_funcional="Aromatizante", numero_ins=None, unidad_medida_id=unidades_map["mililitros"], cantidad_referencia=1.0, equivalencia_gramos=1.0, es_aromatizante=True, aporta_energia_sodio=False, activo=True),
        Aditivo(nombre="Sucralosa", clase_funcional="Edulcorante", numero_ins="955", unidad_medida_id=unidades_map["gramos"], cantidad_referencia=1.0, equivalencia_gramos=1.0, es_edulcorante=True, aporta_energia_sodio=False, activo=True),
        Aditivo(nombre="Cafeína anhidra", clase_funcional="Estimulante", numero_ins=None, unidad_medida_id=unidades_map["gramos"], cantidad_referencia=1.0, equivalencia_gramos=1.0, es_cafeina=True, aporta_energia_sodio=False, activo=True),
    ]
    db.add_all(aditivos_seed)
    db.commit()

    tipos_aditivos_seed = [
        ("Sorbato de potasio", "Conservante alimentario contra mohos y levaduras", "gramos", "Conservante", "INS 202", False, False, False, None),
        ("Propionato de calcio", "Conservante antifúngico para panificados", "gramos", "Conservante", "INS 282", False, False, False, None),
        ("Lecitina de soja", "Emulsionante natural para masas y chocolates", "gramos", "Emulsionante", "INS 322", False, False, False, None),
        ("Bicarbonato de sodio", "Leudante químico alcalino para repostería", "gramos", "Leudante químico", "INS 500ii", False, False, False, 27360.0),
        ("Polvo para Hornear", "Leudante químico para masas dulces y batidos", "gramos", "Leudante químico", "INS 500ii", False, False, False, 10600.0),
        ("Ácido cítrico", "Acidulante y regulador de acidez", "gramos", "Acidulante", "INS 330", False, False, False, None),
        ("Esencia de vainilla natural", "Aromatizante líquido natural de vainilla", "mililitros", "Aromatizante", None, True, False, False, None),
        ("Colorantes y Esencias Especiales", "Colorantes alimentarios y saborizantes concentrados", "mililitros", "Colorante", "INS 100i", False, False, False, None),
        ("Sucralosa", "Edulcorante no nutritivo de alta intensidad", "gramos", "Edulcorante", "INS 955", False, True, False, None),
        ("Cafeína anhidra", "Aditivo estimulante para formulaciones específicas", "gramos", "Estimulante", None, False, False, True, None),
    ]
    for nom_a, desc_a, um_a, clase_a, ins_a, es_aroma_a, es_edulc_a, es_caf_a, sodio_a in tipos_aditivos_seed:
        t_adit = crear_tipo_insumo(
            db,
            TipoInsumoCreate(
                nombre=nom_a,
                descripcion=desc_a,
                unidad_medida_id=unidades_map[um_a],
                es_aditivo=True,
                clase_funcional=clase_a,
                numero_ins=ins_a,
                es_aromatizante=es_aroma_a,
                es_edulcorante=es_edulc_a,
                es_cafeina=es_caf_a,
            ),
        )
        if sodio_a is not None:
            t_adit.energia_kcal = 0.0
            t_adit.energia_kj = 0.0
            t_adit.sodio_mg = sodio_a
            t_adit.fuente_datos = "PROVEEDOR"
        if nom_a == "Lecitina de soja" and "Soja" in alergenos_map:
            t_adit.alergenos = [alergenos_map["Soja"]]
    db.commit()

    provs_dict = {p.nombre: p.id for p in db.query(Proveedor).all()}
    tipos_dict = {t.nombre: t.id for t in db.query(TipoInsumo).all()}

    insumo_mapping = {
        "Harina 000": ("Harina", "Molinos Río de la Plata"),
        "Harina 000 Cañuelas": ("Harina", "Molinos Río de la Plata"),
        "Harina 000 Chacabuco": ("Harina", "Molinos Río de la Plata"),
        "Harina 000 Morixe": ("Harina", "Molinos Río de la Plata"),
        "Harina 0000": ("Harina", "Molinos Río de la Plata"),
        "Harina 0000 Pureza": ("Harina", "Molinos Río de la Plata"),
        "Harina Integral Fina": ("Harina", "Molinos Río de la Plata"),
        "Harina Integral Gruesa": ("Harina", "Molinos Río de la Plata"),
        "Harina de Centeno": ("Harina", "Molinos Río de la Plata"),
        "Manteca": ("Manteca", "Lácteos La Serenísima"),
        "Manteca La Serenísima Clásica": ("Manteca", "Lácteos La Serenísima"),
        "Manteca Sancor Extra": ("Manteca", "Lácteos La Serenísima"),
        "Manteca Milkaut Repostera": ("Manteca", "Lácteos La Serenísima"),
        "Azucar Comun": ("Azúcar", "Ledesma S.A.A.I."),
        "Azucar Comun Ledesma Lote B": ("Azúcar", "Ledesma S.A.A.I."),
        "Azucar Rubio Mascabo": ("Azúcar", "Distribuidora Repostería del Sur"),
        "Azucar Impalpable": ("Azúcar", "Distribuidora Repostería del Sur"),
        "Azucar Comun Lote Cero": ("Azúcar", "Ledesma S.A.A.I."),
        "Huevos": ("Huevos", "Granja Avícola San Antonio"),
        "Huevos Medianos San Antonio": ("Huevos", "Granja Avícola San Antonio"),
        "Huevos Especiales Pasados": ("Huevos", "Granja Avícola San Antonio"),
        "Huevos Maple Historico": ("Huevos", "Granja Avícola San Antonio"),
        "Leche Entera": ("Leche", "Lácteos La Serenísima"),
        "Leche Entera Larga Vida": ("Leche", "Lácteos La Serenísima"),
        "Leche Descremada": ("Leche", "Lácteos La Serenísima"),
        "Leche Entera Agotada": ("Leche", "Lácteos La Serenísima"),
        "Crema de Leche": ("Crema de Leche", "Lácteos La Serenísima"),
        "Crema de Leche Pastelera": ("Crema de Leche", "Lácteos La Serenísima"),
        "Crema de Leche Doble": ("Crema de Leche", "Lácteos La Serenísima"),
        "Crema de Leche Cero": ("Crema de Leche", "Lácteos La Serenísima"),
        "Queso Crema": ("Queso", "Lácteos La Serenísima"),
        "Queso de Maquina": ("Queso", "Lácteos La Serenísima"),
        "Ricota Fresca Magra": ("Queso", "Lácteos La Serenísima"),
        "Queso Barra Tybo": ("Queso", "Lácteos La Serenísima"),
        "Queso Sardo Rallado": ("Queso", "Lácteos La Serenísima"),
        "Queso de Maquina Historico": ("Queso", "Lácteos La Serenísima"),
        "Levadura Fresca": ("Levadura", "Distribuidora Repostería del Sur"),
        "Levadura Prensada Calsa": ("Levadura", "Distribuidora Repostería del Sur"),
        "Levadura Seca Instantanea": ("Levadura", "Distribuidora Repostería del Sur"),
        "Levadura Fresca Lote Anterior": ("Levadura", "Distribuidora Repostería del Sur"),
        "Levadura Agotada": ("Levadura", "Distribuidora Repostería del Sur"),
        "Sal Fina": ("Sal", "Distribuidora Repostería del Sur"),
        "Sal Entrefina Parrillera": ("Sal", "Distribuidora Repostería del Sur"),
        "Dulce de Leche Repostero": ("Dulce de Leche", "Lácteos La Serenísima"),
        "Dulce de Leche Repostero Vacalin": ("Dulce de Leche", "Lácteos La Serenísima"),
        "Dulce de Leche Familiar": ("Dulce de Leche", "Lácteos La Serenísima"),
        "Dulce de Leche Lote Cero": ("Dulce de Leche", "Lácteos La Serenísima"),
        "Chocolate Cobertura Semiamargo": ("Chocolate", "Chocolates y Coberturas Fénix"),
        "Gotas de Chocolate Blanco": ("Chocolate", "Chocolates y Coberturas Fénix"),
        "Cacao Amargo en Polvo": ("Chocolate", "Chocolates y Coberturas Fénix"),
        "Chocolate Cobertura con Leche": ("Chocolate", "Chocolates y Coberturas Fénix"),
        "Chocolate Blanco Barra": ("Chocolate", "Chocolates y Coberturas Fénix"),
        "Chocolate Cobertura Cero": ("Chocolate", "Chocolates y Coberturas Fénix"),
        "Aceite de Girasol": ("Aceite", "Molinos Río de la Plata"),
        "Aceite de Girasol Alto Oleico": ("Aceite", "Molinos Río de la Plata"),
        "Esencia de Vainilla": ("Esencia de vainilla natural", "Distribuidora Repostería del Sur"),
        "Esencia de Vainilla Repostera": ("Esencia de vainilla natural", "Distribuidora Repostería del Sur"),
        "Polvo de Hornear": ("Polvo para Hornear", "Distribuidora Repostería del Sur"),
        "Polvo Leudante Especial": ("Polvo para Hornear", "Distribuidora Repostería del Sur"),
        "Canela Molida": ("Canela", "Distribuidora de Especias del Plata"),
        "Membrillo": ("Membrillo", "Distribuidora Repostería del Sur"),
        "Dulce de Membrillo en Pan": ("Membrillo", "Distribuidora Repostería del Sur"),
        "Jamon Cocido": ("Fiambres", "Frigorífico Los Pampeanos"),
        "Jamon Cocido Primera Calidad": ("Fiambres", "Frigorífico Los Pampeanos"),
        "Jamon Cocido Feteado": ("Fiambres", "Frigorífico Los Pampeanos"),
        "Jamon Cocido Lote Terminado": ("Fiambres", "Frigorífico Los Pampeanos"),
        "Nueces Mariposa": ("Frutos Secos", "Distribuidora Repostería del Sur"),
        "Almendras Peladas": ("Frutos Secos", "Distribuidora Repostería del Sur"),
        "Pasas de Uva": ("Frutas Deshidratadas", "Distribuidora Repostería del Sur"),
        "Coco Rallado": ("Coco Rallado", "Distribuidora Repostería del Sur"),
        "Almidon de Maiz": ("Almidón de Maíz", "Molinos Río de la Plata"),
        "Almidon de Maiz Especial": ("Almidón de Maíz", "Molinos Río de la Plata"),
        "Avena Arrollada Fina": ("Avena", "Molinos Río de la Plata"),
        "Mermelada de Frutilla": ("Mermelada", "Distribuidora Repostería del Sur"),
        "Miel Pura": ("Miel", "Distribuidora Repostería del Sur"),
        "Semillas de Sesamo": ("Semillas", "Distribuidora de Especias del Plata"),
        "Semillas de Lino": ("Semillas", "Distribuidora de Especias del Plata"),
        "Carne de Pollo": ("Carne de Pollo", "Frigorífico Los Pampeanos"),
        "Pan Rallado": ("Pan Rallado", "Molinos Río de la Plata"),
        "Butter (Rebozador con Sal)": ("Butter (Rebozador con Sal)", "Distribuidora de Especias del Plata"),
        "Agua Potable": ("Agua Potable", None),
    }

    tipos_aditivo_flag = {t.id: bool(t.es_aditivo) for t in db.query(TipoInsumo).all()}

    for nombre, lote, dias_recepcion, dias_venc, cant, stock, medida in INSUMOS:
        t_nombre, p_nombre = insumo_mapping.get(nombre, (None, None))
        t_id = tipos_dict.get(t_nombre) if t_nombre else None
        p_id = provs_dict.get(p_nombre) if p_nombre else None
        db.add(Insumo(
            nombre=nombre,
            lote=lote,
            fechaRecepcion=hoy - timedelta(days=dias_recepcion),
            fechaVencimiento=hoy + timedelta(days=dias_venc) if dias_venc is not None else None,
            cantRecibida=cant,
            stock=stock,
            unidad_medida_id=unidades_map[medida],
            tipo_insumo_id=t_id,
            proveedor_id=p_id,
            es_aditivo=tipos_aditivo_flag.get(t_id, False) if t_id else False,
        ))
    db.commit()

    lotes_aditivos_seed = [
        ("Sorbato de potasio", "AD-SOR-2411", 10, 240, 2000.0, 1450.0, "gramos", "Distribuidora Repostería del Sur"),
        ("Propionato de calcio", "AD-PRO-2410", 20, 180, 2500.0, 1800.0, "gramos", "Distribuidora Repostería del Sur"),
        ("Lecitina de soja", "AD-LEC-2411", 6, 210, 1500.0, 1200.0, "gramos", "Distribuidora Repostería del Sur"),
        ("Bicarbonato de sodio", "AD-BIC-2409", 15, 300, 5000.0, 3900.0, "gramos", "Distribuidora Repostería del Sur"),
        ("Ácido cítrico", "AD-ACI-2411", 8, 270, 1000.0, 820.0, "gramos", "Distribuidora Repostería del Sur"),
        ("Esencia de vainilla natural", "AD-VAI-2411", 4, 150, 2000.0, 1650.0, "mililitros", "Distribuidora Repostería del Sur"),
        ("Sucralosa", "AD-SUC-2410", 12, 320, 500.0, 420.0, "gramos", "Distribuidora Repostería del Sur"),
        ("Cafeína anhidra", "AD-CAF-2410", 14, 290, 250.0, 210.0, "gramos", "Distribuidora Repostería del Sur"),
    ]
    for nom_la, lote_la, d_rec, d_ven, cant_la, stk_la, um_la, prov_la in lotes_aditivos_seed:
        t_id_la = tipos_dict.get(nom_la)
        p_id_la = provs_dict.get(prov_la)
        db.add(Insumo(
            nombre=nom_la,
            lote=lote_la,
            fechaRecepcion=hoy - timedelta(days=d_rec),
            fechaVencimiento=hoy + timedelta(days=d_ven),
            cantRecibida=cant_la,
            stock=stk_la,
            unidad_medida_id=unidades_map[um_la],
            tipo_insumo_id=t_id_la,
            proveedor_id=p_id_la,
            es_aditivo=True,
        ))
    db.commit()

    datos_nutricionales = {
        "Harina 000": {"energia_kcal": 350.0, "energia_kj": 1464.4, "carbohidratos": 72.0, "azucares_totales": 1.5, "azucares_anadidos": 0.0, "proteinas": 10.0, "grasas_totales": 1.2, "grasas_saturadas": 0.3, "grasas_trans": 0.0, "fibra_alimentaria": 3.5, "sodio_mg": 5.0},
        "Harina 0000": {"energia_kcal": 353.0, "energia_kj": 1476.9, "carbohidratos": 73.5, "azucares_totales": 1.2, "azucares_anadidos": 0.0, "proteinas": 9.5, "grasas_totales": 1.0, "grasas_saturadas": 0.2, "grasas_trans": 0.0, "fibra_alimentaria": 2.8, "sodio_mg": 4.0},
        "Harina Integral Fina": {"energia_kcal": 340.0, "energia_kj": 1422.6, "carbohidratos": 68.0, "azucares_totales": 2.0, "azucares_anadidos": 0.0, "proteinas": 12.0, "grasas_totales": 2.2, "grasas_saturadas": 0.4, "grasas_trans": 0.0, "fibra_alimentaria": 10.5, "sodio_mg": 6.0},
        "Levadura Fresca": {"energia_kcal": 105.0, "energia_kj": 439.3, "carbohidratos": 11.0, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 8.5, "grasas_totales": 1.5, "grasas_saturadas": 0.3, "grasas_trans": 0.0, "fibra_alimentaria": 6.0, "sodio_mg": 30.0},
        "Levadura Seca Instantanea": {"energia_kcal": 325.0, "energia_kj": 1359.8, "carbohidratos": 40.0, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 40.0, "grasas_totales": 5.0, "grasas_saturadas": 1.0, "grasas_trans": 0.0, "fibra_alimentaria": 20.0, "sodio_mg": 50.0},
        "Sal Fina": {"energia_kcal": 0.0, "energia_kj": 0.0, "carbohidratos": 0.0, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 0.0, "grasas_totales": 0.0, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 38850.0},
        "Aceite de Girasol": {"energia_kcal": 900.0, "energia_kj": 3765.6, "carbohidratos": 0.0, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 0.0, "grasas_totales": 100.0, "grasas_saturadas": 11.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 0.0},
        "Manteca": {"energia_kcal": 740.0, "energia_kj": 3096.2, "carbohidratos": 0.5, "azucares_totales": 0.5, "azucares_anadidos": 0.0, "proteinas": 0.8, "grasas_totales": 82.0, "grasas_saturadas": 52.0, "grasas_trans": 2.5, "fibra_alimentaria": 0.0, "sodio_mg": 15.0},
        "Azucar Comun": {"energia_kcal": 400.0, "energia_kj": 1673.6, "carbohidratos": 100.0, "azucares_totales": 100.0, "azucares_anadidos": 100.0, "proteinas": 0.0, "grasas_totales": 0.0, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 1.0},
        "Huevos": {"energia_kcal": 143.0, "energia_kj": 598.3, "carbohidratos": 0.8, "azucares_totales": 0.8, "azucares_anadidos": 0.0, "proteinas": 12.6, "grasas_totales": 9.5, "grasas_saturadas": 3.1, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 142.0},
        "Leche Entera": {"energia_kcal": 61.0, "energia_kj": 255.2, "carbohidratos": 4.7, "azucares_totales": 4.7, "azucares_anadidos": 0.0, "proteinas": 3.1, "grasas_totales": 3.2, "grasas_saturadas": 1.9, "grasas_trans": 0.1, "fibra_alimentaria": 0.0, "sodio_mg": 48.0},
        "Agua Potable": {"energia_kcal": 0.0, "energia_kj": 0.0, "carbohidratos": 0.0, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 0.0, "grasas_totales": 0.0, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 2.0},
        "Azucar Impalpable": {"energia_kcal": 398.0, "energia_kj": 1665.2, "carbohidratos": 99.5, "azucares_totales": 99.5, "azucares_anadidos": 99.5, "proteinas": 0.0, "grasas_totales": 0.0, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 1.0},
        "Chocolate Cobertura Semiamargo": {"energia_kcal": 530.0, "energia_kj": 2217.5, "carbohidratos": 54.0, "azucares_totales": 46.0, "azucares_anadidos": 45.0, "proteinas": 5.5, "grasas_totales": 32.0, "grasas_saturadas": 19.0, "grasas_trans": 0.0, "fibra_alimentaria": 7.0, "sodio_mg": 20.0},
        "Dulce de Leche Repostero": {"energia_kcal": 315.0, "energia_kj": 1318.0, "carbohidratos": 56.0, "azucares_totales": 50.0, "azucares_anadidos": 45.0, "proteinas": 6.5, "grasas_totales": 7.0, "grasas_saturadas": 4.5, "grasas_trans": 0.2, "fibra_alimentaria": 0.0, "sodio_mg": 130.0},
        "Cacao Amargo en Polvo": {"energia_kcal": 228.0, "energia_kj": 954.0, "carbohidratos": 14.0, "azucares_totales": 1.0, "azucares_anadidos": 0.0, "proteinas": 19.6, "grasas_totales": 13.7, "grasas_saturadas": 8.1, "grasas_trans": 0.0, "fibra_alimentaria": 33.2, "sodio_mg": 21.0},
        "Semillas de Sesamo": {"energia_kcal": 573.0, "energia_kj": 2397.4, "carbohidratos": 12.0, "azucares_totales": 0.3, "azucares_anadidos": 0.0, "proteinas": 17.7, "grasas_totales": 49.7, "grasas_saturadas": 7.0, "grasas_trans": 0.0, "fibra_alimentaria": 11.8, "sodio_mg": 11.0},
        "Semillas de Lino": {"energia_kcal": 534.0, "energia_kj": 2234.3, "carbohidratos": 1.6, "azucares_totales": 1.5, "azucares_anadidos": 0.0, "proteinas": 18.3, "grasas_totales": 42.2, "grasas_saturadas": 3.7, "grasas_trans": 0.0, "fibra_alimentaria": 27.3, "sodio_mg": 30.0},
        "Polvo de Hornear": {"energia_kcal": 53.0, "energia_kj": 221.8, "carbohidratos": 27.0, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 0.1, "grasas_totales": 0.0, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.2, "sodio_mg": 10600.0},
        "Esencia de Vainilla": {"energia_kcal": 288.0, "energia_kj": 1205.0, "carbohidratos": 12.6, "azucares_totales": 12.6, "azucares_anadidos": 0.0, "proteinas": 0.0, "grasas_totales": 0.0, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 9.0},
        "Carne de Pollo": {"energia_kcal": 106.0, "energia_kj": 443.5, "carbohidratos": 0.0, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 20.3, "grasas_totales": 2.65, "grasas_saturadas": 0.71, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 75.0},
        "Pan Rallado": {"energia_kcal": 308.0, "energia_kj": 1299.0, "carbohidratos": 64.9, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 11.0, "grasas_totales": 0.0, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 4.63, "sodio_mg": 480.0},
        "Butter (Rebozador con Sal)": {"energia_kcal": 132.0, "energia_kj": 552.0, "carbohidratos": 28.0, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 21.6, "grasas_totales": 0.3, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 5000.0},
        "Canela Molida": {"energia_kcal": 247.0, "energia_kj": 1033.0, "carbohidratos": 80.6, "azucares_totales": 2.2, "azucares_anadidos": 0.0, "proteinas": 4.0, "grasas_totales": 1.2, "grasas_saturadas": 0.3, "grasas_trans": 0.0, "fibra_alimentaria": 53.1, "sodio_mg": 10.0},
        "Crema de Leche": {"energia_kcal": 340.0, "energia_kj": 1422.0, "carbohidratos": 2.8, "azucares_totales": 2.8, "azucares_anadidos": 0.0, "proteinas": 2.1, "grasas_totales": 36.0, "grasas_saturadas": 23.0, "grasas_trans": 1.0, "fibra_alimentaria": 0.0, "sodio_mg": 38.0},
        "Queso de Maquina": {"energia_kcal": 320.0, "energia_kj": 1339.0, "carbohidratos": 1.5, "azucares_totales": 0.5, "azucares_anadidos": 0.0, "proteinas": 24.0, "grasas_totales": 24.0, "grasas_saturadas": 15.0, "grasas_trans": 0.5, "fibra_alimentaria": 0.0, "sodio_mg": 680.0},
        "Membrillo": {"energia_kcal": 270.0, "energia_kj": 1130.0, "carbohidratos": 67.0, "azucares_totales": 62.0, "azucares_anadidos": 55.0, "proteinas": 0.4, "grasas_totales": 0.1, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 1.5, "sodio_mg": 12.0},
        "Jamon Cocido": {"energia_kcal": 120.0, "energia_kj": 502.0, "carbohidratos": 1.2, "azucares_totales": 0.8, "azucares_anadidos": 0.5, "proteinas": 18.0, "grasas_totales": 4.5, "grasas_saturadas": 1.6, "grasas_trans": 0.0, "fibra_alimentaria": 0.0, "sodio_mg": 980.0},
        "Nueces Mariposa": {"energia_kcal": 654.0, "energia_kj": 2736.0, "carbohidratos": 13.7, "azucares_totales": 2.6, "azucares_anadidos": 0.0, "proteinas": 15.2, "grasas_totales": 65.2, "grasas_saturadas": 6.1, "grasas_trans": 0.0, "fibra_alimentaria": 6.7, "sodio_mg": 2.0},
        "Pasas de Uva": {"energia_kcal": 299.0, "energia_kj": 1251.0, "carbohidratos": 79.2, "azucares_totales": 59.2, "azucares_anadidos": 0.0, "proteinas": 3.1, "grasas_totales": 0.5, "grasas_saturadas": 0.1, "grasas_trans": 0.0, "fibra_alimentaria": 3.7, "sodio_mg": 11.0},
        "Coco Rallado": {"energia_kcal": 660.0, "energia_kj": 2761.0, "carbohidratos": 23.6, "azucares_totales": 7.4, "azucares_anadidos": 0.0, "proteinas": 6.9, "grasas_totales": 64.5, "grasas_saturadas": 57.2, "grasas_trans": 0.0, "fibra_alimentaria": 16.3, "sodio_mg": 37.0},
        "Almidon de Maiz": {"energia_kcal": 381.0, "energia_kj": 1594.0, "carbohidratos": 91.3, "azucares_totales": 0.0, "azucares_anadidos": 0.0, "proteinas": 0.3, "grasas_totales": 0.1, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.9, "sodio_mg": 9.0},
        "Avena Arrollada Fina": {"energia_kcal": 389.0, "energia_kj": 1628.0, "carbohidratos": 66.3, "azucares_totales": 1.0, "azucares_anadidos": 0.0, "proteinas": 16.9, "grasas_totales": 6.9, "grasas_saturadas": 1.2, "grasas_trans": 0.0, "fibra_alimentaria": 10.6, "sodio_mg": 2.0},
        "Mermelada de Frutilla": {"energia_kcal": 250.0, "energia_kj": 1046.0, "carbohidratos": 62.0, "azucares_totales": 58.0, "azucares_anadidos": 52.0, "proteinas": 0.4, "grasas_totales": 0.1, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 1.1, "sodio_mg": 15.0},
        "Miel Pura": {"energia_kcal": 304.0, "energia_kj": 1272.0, "carbohidratos": 82.4, "azucares_totales": 82.1, "azucares_anadidos": 82.1, "proteinas": 0.3, "grasas_totales": 0.0, "grasas_saturadas": 0.0, "grasas_trans": 0.0, "fibra_alimentaria": 0.2, "sodio_mg": 4.0},
    }
    for insumo_obj in db.query(Insumo).all():
        if insumo_obj.nombre in datos_nutricionales:
            for c, v in datos_nutricionales[insumo_obj.nombre].items():
                setattr(insumo_obj, c, v)
            insumo_obj.fuente_datos = "SARA_2"
            if insumo_obj.tipo_insumo_id:
                tipo_db = db.get(TipoInsumo, insumo_obj.tipo_insumo_id)
                if tipo_db and tipo_db.energia_kcal is None:
                    for c, v in datos_nutricionales[insumo_obj.nombre].items():
                        setattr(tipo_db, c, v)
                    tipo_db.fuente_datos = "SARA_2"
    tipo_huevos = db.query(TipoInsumo).filter(TipoInsumo.nombre == "Huevos").first()
    if tipo_huevos:
        tipo_huevos.cantidad_referencia = 1.0
        tipo_huevos.equivalencia_gramos = 60.0
    db.commit()

    for item in INSUMOS_QUIMICOS:
        if len(item) == 5:
            nombre_q, tipo_q, unidad_q, stock_q, proveedor_q = item
        else:
            nombre_q, tipo_q, unidad_q, stock_q = item
            proveedor_q = None
        InsumoQuimicoService.create(db, InsumoQuimicoCreate(
            nombre=nombre_q, tipo=tipo_q, unidad_medida=unidad_q, stock_actual=stock_q, proveedor=proveedor_q
        ))

    s_salon = crear_sector(db, SectorCreate(nombre="Salon Principal"))
    s_deposito = crear_sector(db, SectorCreate(nombre="Deposito"))
    s_cuadra = crear_sector(db, SectorCreate(nombre="Cuadra"))
    s_pasteleria = crear_sector(db, SectorCreate(nombre="Pasteleria"))
    s_bacha = crear_sector(db, SectorCreate(nombre="Bacha"))
    s_cocina = crear_sector(db, SectorCreate(nombre="Cocina"))
    s_envasado = crear_sector(db, SectorCreate(nombre="Envasado y Expedicion"))
    s_camaras = crear_sector(db, SectorCreate(nombre="Camaras de Frio"))

    heladera = crear_equipo(db, EquipoCreate(nombre="Heladera Exhibidora", categoria=Categoria.CONSERVAMIENTO, sector_id=s_salon.id, estado=Estado.ACTIVO, plan_de_calibracion="Semestral"))
    freezer = crear_equipo(db, EquipoCreate(nombre="Freezer Deposito", categoria=Categoria.CONSERVAMIENTO, sector_id=s_deposito.id, estado=Estado.ACTIVO, plan_de_calibracion="Semestral"))
    camara = crear_equipo(db, EquipoCreate(nombre="Camara Frigorifica", categoria=Categoria.CONSERVAMIENTO, sector_id=s_camaras.id, estado=Estado.ACTIVO, plan_de_calibracion="Trimestral"))
    amasadora = crear_equipo(db, EquipoCreate(nombre="Amasadora Industrial", categoria=Categoria.MANTENIMIENTO, sector_id=s_cuadra.id, estado=Estado.ACTIVO, plan_de_calibracion="Anual"))
    horno = crear_equipo(db, EquipoCreate(nombre="Horno Convector", categoria=Categoria.MANTENIMIENTO, sector_id=s_cuadra.id, estado=Estado.ACTIVO, plan_de_calibracion="Semestral"))
    batidora = crear_equipo(db, EquipoCreate(nombre="Batidora Planetaria", categoria=Categoria.MANTENIMIENTO, sector_id=s_pasteleria.id, estado=Estado.ACTIVO, plan_de_calibracion="Anual"))
    sobadora = crear_equipo(db, EquipoCreate(nombre="Sobadora", categoria=Categoria.MANTENIMIENTO, sector_id=s_cuadra.id, estado=Estado.ACTIVO, plan_de_calibracion="Anual"))
    termometro = crear_equipo(db, EquipoCreate(nombre="Termometro Pinche", categoria=Categoria.MANTENIMIENTO, sector_id=s_pasteleria.id, estado=Estado.ACTIVO, plan_de_calibracion="Mensual"))
    lavavajillas = crear_equipo(db, EquipoCreate(nombre="Lavavajillas", categoria=Categoria.SANAMIENTO, sector_id=s_bacha.id, estado=Estado.ACTIVO, plan_de_calibracion="Anual"))
    freidora = crear_equipo(db, EquipoCreate(nombre="Freidora Electrica", categoria=Categoria.MANTENIMIENTO, sector_id=s_cocina.id, estado=Estado.INACTIVO, plan_de_calibracion="Anual"))
    balanza_cuadra = crear_equipo(db, EquipoCreate(nombre="Balanza Digital de Cuadra", categoria=Categoria.MANTENIMIENTO, sector_id=s_cuadra.id, estado=Estado.ACTIVO, plan_de_calibracion="Semestral"))
    balanza_precision = crear_equipo(db, EquipoCreate(nombre="Balanza de Precision", categoria=Categoria.MANTENIMIENTO, sector_id=s_pasteleria.id, estado=Estado.ACTIVO, plan_de_calibracion="Trimestral"))
    envasadora = crear_equipo(db, EquipoCreate(nombre="Envasadora al Vacio", categoria=Categoria.MANTENIMIENTO, sector_id=s_envasado.id, estado=Estado.ACTIVO, plan_de_calibracion="Anual"))

    el1 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Trapo de Piso Bacha", frecuenciaDeCambio=1))
    el2 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Esponja de Fibra Verde", frecuenciaDeCambio=7))
    el3 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Mopa de Microfibra Cuadra", frecuenciaDeCambio=15))
    el4 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Repasador Cuadra", frecuenciaDeCambio=3))
    el5 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Paño Absorbente Cocina", frecuenciaDeCambio=5))
    el6 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Cepillo de Mesada", frecuenciaDeCambio=60))
    el7 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Escobillon Salon", frecuenciaDeCambio=30))
    el8 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Haragan Secador Pisos", frecuenciaDeCambio=90))
    el9 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Balde con Escurridor Reforzado", frecuenciaDeCambio=180))
    el10 = crear_elementoDeLimpieza(db, ElementoDeLimpiezaCreate(nombre="Guantes de Nitrilo", frecuenciaDeCambio=None))

    el1.fechaCambio = hoy - timedelta(days=2)
    el2.fechaCambio = hoy - timedelta(days=8)
    el3.fechaCambio = hoy + timedelta(days=2)
    el4.fechaCambio = hoy + timedelta(days=1)
    el5.fechaCambio = hoy + timedelta(days=4)
    el6.fechaCambio = hoy + timedelta(days=35)
    el7.fechaCambio = hoy + timedelta(days=20)
    el8.fechaCambio = hoy + timedelta(days=45)
    el9.fechaCambio = hoy + timedelta(days=110)
    el10.fechaCambio = None
    db.commit()

    fecha_inicio_planes = hoy.date() - timedelta(days=80)
    plan_heladera = crear_plan(db, PlanDeLimpiezaCreate(nombre="Plan Heladera", fecha_inicio=fecha_inicio_planes, equipo_id=heladera.id))
    plan_freezer = crear_plan(db, PlanDeLimpiezaCreate(nombre="Plan Freezer", fecha_inicio=fecha_inicio_planes, equipo_id=freezer.id))
    plan_camara = crear_plan(db, PlanDeLimpiezaCreate(nombre="Plan Camara", fecha_inicio=fecha_inicio_planes, equipo_id=camara.id))
    plan_amasadora = crear_plan(db, PlanDeLimpiezaCreate(nombre="Plan Amasadora", fecha_inicio=fecha_inicio_planes, equipo_id=amasadora.id))
    plan_horno = crear_plan(db, PlanDeLimpiezaCreate(nombre="Plan Horno", fecha_inicio=fecha_inicio_planes, equipo_id=horno.id))

    t_heladera_diaria = crear_tarea(
        db,
        TareaCreate(
            nombre="Desinfeccion de Superficies",
            descripcion="Paso 1. Pulverizar Alcohol Isopropilico 70 Spray a 20 cm. Paso 2. Dejar actuar 5 minutos. Paso 3. Secar con toallitas desinfectantes.",
            frecuencia=Frecuencia.DIARIA,
            plan_id=plan_heladera.id,
            personal_id=juan.legajo,
        ),
    )
    t_heladera_semanal = crear_tarea(
        db,
        TareaCreate(
            nombre="Descongelado y Lavado Profundo",
            descripcion="Paso 1. Desconectar unidad. Paso 2. Lavar rejillas con Detergente Neutro Espumante. Paso 3. Aplicar Sanitizante Clorado Liquido en paredes.",
            frecuencia=Frecuencia.SEMANAL,
            plan_id=plan_heladera.id,
            personal_id=juan.legajo,
        ),
    )

    t_freezer_diaria = crear_tarea(
        db,
        TareaCreate(
            nombre="Sanitizacion Diaria de Puerta y Manija",
            descripcion="Paso 1. Limpiar manija exterior con Toallitas Desinfectantes con Alcohol. Paso 2. Rociar marco con Alcohol Isopropilico 70 Spray.",
            frecuencia=Frecuencia.DIARIA,
            plan_id=plan_freezer.id,
            personal_id=lucia.legajo,
        ),
    )
    t_freezer_mensual = crear_tarea(
        db,
        TareaCreate(
            nombre="Desinfeccion Mensual y Control de Burletes",
            descripcion="Paso 1. Inspeccionar burletes de goma. Paso 2. Lavar con Amonio Cuaternario 5ta Generacion. Paso 3. Aplicar Polvo Abrasivo Sanitizante.",
            frecuencia=Frecuencia.MENSUAL,
            plan_id=plan_freezer.id,
            personal_id=lucia.legajo,
        ),
    )

    t_camara_diaria = crear_tarea(
        db,
        TareaCreate(
            nombre="Lavado y Sanitizacion de Pisos",
            descripcion="Paso 1. Barrer residuos. Paso 2. Preparar solucion de Lavandina Concentrada 55g y Detergente Neutro Espumante. Paso 3. Fregar y escurrir.",
            frecuencia=Frecuencia.DIARIA,
            plan_id=plan_camara.id,
            personal_id=marcos.legajo,
        ),
    )
    t_camara_semanal = crear_tarea(
        db,
        TareaCreate(
            nombre="Desinfeccion de Estanterias y Racks",
            descripcion="Paso 1. Despejar estantes. Paso 2. Pulverizar Amonio Cuaternario 5ta Generacion. Paso 3. Dejar actuar 10 minutos.",
            frecuencia=Frecuencia.SEMANAL,
            plan_id=plan_camara.id,
            personal_id=marcos.legajo,
        ),
    )

    t_amasadora_diaria = crear_tarea(
        db,
        TareaCreate(
            nombre="Limpieza y Desinfeccion de Batea",
            descripcion="Paso 1. Retirar restos de masa. Paso 2. Lavar con Detergente en Polvo Enzimatico. Paso 3. Rociar con Alcohol Isopropilico 70 Spray.",
            frecuencia=Frecuencia.DIARIA,
            plan_id=plan_amasadora.id,
            personal_id=sofia.legajo,
        ),
    )
    t_amasadora_semanal = crear_tarea(
        db,
        TareaCreate(
            nombre="Desengrase General de Motor y Guardas",
            descripcion="Paso 1. Aplicar Desengrasante Alcalino Pesado con trapo humedo. Paso 2. Emulsionar grasas y retirar con paño limpio.",
            frecuencia=Frecuencia.SEMANAL,
            plan_id=plan_amasadora.id,
            personal_id=sofia.legajo,
        ),
    )

    t_horno_diaria = crear_tarea(
        db,
        TareaCreate(
            nombre="Limpieza de Vidrio y Burlete Frontal",
            descripcion="Paso 1. Pulverizar Limpiavidrios Antiestatico sobre cristal. Paso 2. Repasar burlete con Detergente Neutro Espumante.",
            frecuencia=Frecuencia.DIARIA,
            plan_id=plan_horno.id,
            personal_id=carlos.legajo,
        ),
    )
    t_horno_semanal = crear_tarea(
        db,
        TareaCreate(
            nombre="Desengrase Intensivo de Camara",
            descripcion="Paso 1. Aplicar Desengrasante Alcalino Pesado y Soda Caustica en Escamas diluida. Paso 2. Fregar paredes y enjuagar.",
            frecuencia=Frecuencia.SEMANAL,
            plan_id=plan_horno.id,
            personal_id=carlos.legajo,
        ),
    )

    if operador_user:
        crear_tarea(
            db,
            TareaCreate(
                nombre="Sanitizacion Diaria de Bandejas y Rejillas",
                descripcion="Paso 1. Pulverizar Alcohol Isopropilico 70 Spray. Paso 2. Secar con toallitas desinfectantes descartables.",
                frecuencia=Frecuencia.DIARIA,
                plan_id=plan_heladera.id,
                personal_id=operador_user.legajo,
            ),
        )
        crear_tarea(
            db,
            TareaCreate(
                nombre="Control Semanal de Condensador y Filtros",
                descripcion="Paso 1. Cepillar rejilla trasera y aspirar polvo acumulado.",
                frecuencia=Frecuencia.SEMANAL,
                plan_id=plan_heladera.id,
                personal_id=operador_user.legajo,
            ),
        )
        crear_tarea(
            db,
            TareaCreate(
                nombre="Desinfeccion Diaria de Manijas y Burletes",
                descripcion="Paso 1. Limpiar manija exterior con Toallitas Desinfectantes con Alcohol. Paso 2. Dejar secar al aire.",
                frecuencia=Frecuencia.DIARIA,
                plan_id=plan_freezer.id,
                personal_id=operador_user.legajo,
            ),
        )
        crear_tarea(
            db,
            TareaCreate(
                nombre="Sanitizacion Diaria de Mesada de Preparacion",
                descripcion="Paso 1. Retirar residuos secos. Paso 2. Pulverizar Alcohol Isopropilico 70 Spray y secar con paño descartable.",
                frecuencia=Frecuencia.DIARIA,
                plan_id=plan_amasadora.id,
                personal_id=operador_user.legajo,
            ),
        )
        crear_tarea(
            db,
            TareaCreate(
                nombre="Control y Limpieza Diaria de Piso de Camara",
                descripcion="Paso 1. Barrer residuos. Paso 2. Fregar con solucion de Lavandina Concentrada 55g y Detergente Neutro Espumante.",
                frecuencia=Frecuencia.DIARIA,
                plan_id=plan_camara.id,
                personal_id=operador_user.legajo,
            ),
        )
        crear_tarea(
            db,
            TareaCreate(
                nombre="Limpieza Diaria de Panel Frontal y Manija de Horno",
                descripcion="Paso 1. Pulverizar Limpiavidrios Antiestatico. Paso 2. Repasar con paño limpio sin pelusa.",
                frecuencia=Frecuencia.DIARIA,
                plan_id=plan_horno.id,
                personal_id=operador_user.legajo,
            ),
        )

    if adminopp_user:
        crear_tarea(
            db,
            TareaCreate(
                nombre="Limpieza Diaria de Tolva y Protector",
                descripcion="Paso 1. Desconectar y retirar restos secos de harina. Paso 2. Pulverizar sanitizante neutro.",
                frecuencia=Frecuencia.DIARIA,
                plan_id=plan_amasadora.id,
                personal_id=adminopp_user.legajo,
            ),
        )
        crear_tarea(
            db,
            TareaCreate(
                nombre="Sanitizacion Diaria de Puerta y Cristales",
                descripcion="Paso 1. Pulverizar Limpiavidrios Antiestatico. Paso 2. Repasar con papel tissue.",
                frecuencia=Frecuencia.DIARIA,
                plan_id=plan_horno.id,
                personal_id=adminopp_user.legajo,
            ),
        )
    tareas_extra_diarias = [
        (plan_heladera, "Limpieza de Estantes y Bandejas de Exhibidora", "Retirar bandejas, lavar con detergente neutro y sanitizar.", juan.legajo, [{"nombre": "Detergente Neutro Espumante", "cantidad": 0.04, "unidad": "L"}]),
        (plan_heladera, "Sanitizacion de Termometro y Panel Digital", "Pasar toallita desinfectante sobre visor y teclas.", marcos.legajo, [{"nombre": "Toallitas Desinfectantes con Alcohol", "cantidad": 1.0, "unidad": "UN"}]),
        (plan_heladera, "Limpieza de Zocalos y Desague de Heladera", "Retirar condensacion y sanitizar rejilla inferior.", lucia.legajo, [{"nombre": "Sanitizante Clorado Liquido", "cantidad": 0.05, "unidad": "L"}]),
        (plan_freezer, "Control y Limpieza de Canastos Interiores", "Retirar escarcha superficial y sanitizar bordes.", lucia.legajo, [{"nombre": "Alcohol Isopropilico 70 Spray", "cantidad": 40.0, "unidad": "ML"}]),
        (plan_freezer, "Higienizacion de Marco Superior y Bisagras", "Limpiar bisagras y burletes superiores con paño sanitizado.", diego.legajo, [{"nombre": "Toallitas Desinfectantes con Alcohol", "cantidad": 1.0, "unidad": "UN"}]),
        (plan_freezer, "Limpieza Perimetral Externa del Freezer", "Repasar laterales y frente exterior con detergente neutro.", valentina.legajo, [{"nombre": "Detergente Neutro Espumante", "cantidad": 0.03, "unidad": "L"}]),
        (plan_camara, "Sanitizacion de Cortina Sanitaria de PVC", "Rociar tiras de PVC con amonio cuaternario y secar.", marcos.legajo, [{"nombre": "Amonio Cuaternario 5ta Generacion", "cantidad": 0.08, "unidad": "L"}]),
        (plan_camara, "Limpieza de Paredes Lavables de Camara", "Fregar zonas de contacto con solucion clorada diluida.", diego.legajo, [{"nombre": "Lavandina Concentrada 55g", "cantidad": 0.08, "unidad": "L"}]),
        (plan_camara, "Desinfeccion de Manija Interna y Alarma", "Sanitizar palanca antipanico y tablero de temperatura.", martin.legajo, [{"nombre": "Alcohol Isopropilico 70 Spray", "cantidad": 35.0, "unidad": "ML"}]),
        (plan_amasadora, "Limpieza de Espiral y Gancho Amasador", "Remover restos de masa adheridos y lavar con enzimatico.", sofia.legajo, [{"nombre": "Detergente en Polvo Enzimatico", "cantidad": 45.0, "unidad": "G"}]),
        (plan_amasadora, "Sanitizacion de Tablero de Comando y Parada", "Limpiar botonera y protector con alcohol isopropilico.", carlos.legajo, [{"nombre": "Alcohol Isopropilico 70 Spray", "cantidad": 30.0, "unidad": "ML"}]),
        (plan_amasadora, "Barrido y Fregado de Base de Amasadora", "Retirar harina residual de la base y fregar el piso.", martin.legajo, [{"nombre": "Detergente Neutro Espumante", "cantidad": 0.04, "unidad": "L"}]),
        (plan_horno, "Limpieza de Bandejas y Latas de Coccion", "Retirar migas carbonizadas y desengrasar bandejas.", carlos.legajo, [{"nombre": "Desengrasante Alcalino Pesado", "cantidad": 0.08, "unidad": "L"}]),
        (plan_horno, "Sanitizacion de Manijas y Perillas del Horno", "Desengrasar mandos y repasar con sanitizante.", valentina.legajo, [{"nombre": "Alcohol Isopropilico 70 Spray", "cantidad": 35.0, "unidad": "ML"}]),
        (plan_horno, "Limpieza de Campana y Filtro Extractor", "Retirar grasa superficial de campana y borde exterior.", sofia.legajo, [{"nombre": "Desengrasante Alcalino Pesado", "cantidad": 0.07, "unidad": "L"}]),
    ]
    tareas_extra_creadas = []
    for plan_e, nom_e, desc_e, leg_e, ins_e in tareas_extra_diarias:
        t_e = crear_tarea(
            db,
            TareaCreate(
                nombre=nom_e,
                descripcion=desc_e,
                frecuencia=Frecuencia.DIARIA,
                plan_id=plan_e.id,
                personal_id=leg_e,
            ),
        )
        tareas_extra_creadas.append((plan_e, t_e, ins_e))

    tareas_turno_refuerzo = [
        (plan_heladera, "Repaso Turno Tarde de Cristales Exhibidora", "Limpiar huellas y condensacion en frente vidriado.", juan.legajo, [{"nombre": "Limpiavidrios Antiestatico", "cantidad": 35.0, "unidad": "ML"}]),
        (plan_camara, "Control y Sanitizacion de Rejillas de Drenaje", "Aplicar sanitizante clorado en rejilla de piso.", marcos.legajo, [{"nombre": "Sanitizante Clorado Liquido", "cantidad": 0.06, "unidad": "L"}]),
        (plan_amasadora, "Sanitizacion Intermedia entre Lotes de Masa", "Retirar residuos secos y rociar batea entre tandas.", sofia.legajo, [{"nombre": "Alcohol Isopropilico 70 Spray", "cantidad": 45.0, "unidad": "ML"}]),
        (plan_horno, "Limpieza de Carros y Guias de Bandejas", "Remover restos secos y repasar rieles metalicos.", carlos.legajo, [{"nombre": "Detergente Neutro Espumante", "cantidad": 0.05, "unidad": "L"}]),
        (plan_freezer, "Verificacion y Limpieza de Termografo Externo", "Limpiar carcasa y zona de lectura de temperatura.", lucia.legajo, [{"nombre": "Toallitas Desinfectantes con Alcohol", "cantidad": 1.0, "unidad": "UN"}]),
        (plan_horno, "Repaso de Mesada Auxiliar de Salida de Horno", "Limpiar y desinfectar mesada de enfriamiento.", valentina.legajo, [{"nombre": "Amonio Cuaternario 5ta Generacion", "cantidad": 0.06, "unidad": "L"}]),
    ]
    tareas_refuerzo_creadas = []
    for plan_r, nom_r, desc_r, leg_r, ins_r in tareas_turno_refuerzo:
        t_r = crear_tarea(
            db,
            TareaCreate(
                nombre=nom_r,
                descripcion=desc_r,
                frecuencia=Frecuencia.DIARIA,
                plan_id=plan_r.id,
                personal_id=leg_r,
            ),
        )
        tareas_refuerzo_creadas.append((plan_r, t_r, ins_r))
    db.commit()

    responsables = [juan, ana, marcos, lucia, sofia, carlos, diego, valentina, martin]
    rng_graf = random.Random(2026)
    prob_por_plan = {
        plan_horno.id: 0.96,
        plan_amasadora.id: 0.94,
        plan_heladera.id: 0.91,
        plan_camara.id: 0.88,
        plan_freezer.id: 0.85,
    }
    motivos_hist = [
        "Equipo en funcionamiento continuo o producción activa",
        "Falta de insumo químico o desinfectante requerido",
        "Equipo fuera de servicio o en mantenimiento preventivo",
        "Priorización operativa por urgencia sanitaria o derrame",
    ]
    factores_periodo = [0.98, 0.91, 1.03, 0.85, 1.01, 0.94, 1.04, 0.88, 0.99, 0.93, 1.02]

    for offset in range(75, 0, -1):
        fecha = hoy.date() - timedelta(days=offset)
        responsable = responsables[offset % len(responsables)]
        checklist = Checklist(fecha=fecha, responsable_legajo=responsable.legajo, activo=True)

        base_dia = 1.45 if fecha.weekday() in (4, 5) else (0.65 if fecha.weekday() == 1 else 1.0)
        onda = 0.78 + 0.44 * ((offset * 13 % 11) / 10.0)
        factor_consumo = round(base_dia * onda * rng_graf.uniform(0.75, 1.35), 2)
        factor_semana = factores_periodo[(offset // 7) % len(factores_periodo)]
        factor_dia_cump = factor_semana * (rng_graf.uniform(0.95, 1.04) if (offset % 11 != 0) else rng_graf.uniform(0.82, 0.91))

        items_del_dia = [
            (
                plan_heladera, t_heladera_diaria,
                [
                    {"nombre": "Alcohol Isopropilico 70 Spray", "cantidad": round(180.0 * factor_consumo, 1), "unidad": "ML"},
                    {"nombre": "Toallitas Desinfectantes con Alcohol", "cantidad": 2.0, "unidad": "UN"},
                ]
            ),
            (
                plan_freezer, t_freezer_diaria,
                [
                    {"nombre": "Alcohol Isopropilico 70 Spray", "cantidad": round(60.0 * factor_consumo, 1), "unidad": "ML"},
                    {"nombre": "Toallitas Desinfectantes con Alcohol", "cantidad": 1.0, "unidad": "UN"},
                ]
            ),
            (
                plan_camara, t_camara_diaria,
                [
                    {"nombre": "Lavandina Concentrada 55g", "cantidad": round(0.3 * factor_consumo, 2), "unidad": "L"},
                    {"nombre": "Detergente Neutro Espumante", "cantidad": round(0.08 * factor_consumo, 2), "unidad": "L"},
                ]
            ),
            (
                plan_amasadora, t_amasadora_diaria,
                [
                    {"nombre": "Detergente en Polvo Enzimatico", "cantidad": round(140.0 * factor_consumo, 1), "unidad": "G"},
                    {"nombre": "Alcohol Isopropilico 70 Spray", "cantidad": round(100.0 * factor_consumo, 1), "unidad": "ML"},
                ]
            ),
            (
                plan_horno, t_horno_diaria,
                [
                    {"nombre": "Limpiavidrios Antiestatico", "cantidad": round(75.0 * factor_consumo, 1), "unidad": "ML"},
                    {"nombre": "Detergente Neutro Espumante", "cantidad": round(0.05 * factor_consumo, 2), "unidad": "L"},
                ]
            ),
        ]

        for plan_e, t_e, ins_e in tareas_extra_creadas:
            ins_escalados = [
                {
                    "nombre": x["nombre"],
                    "cantidad": round(x["cantidad"] * factor_consumo, 2) if x["unidad"] in ("L", "KG") else round(x["cantidad"] * factor_consumo, 1),
                    "unidad": x["unidad"],
                }
                for x in ins_e
            ]
            items_del_dia.append((plan_e, t_e, ins_escalados))

        cant_refuerzo = rng_graf.randint(1, len(tareas_refuerzo_creadas))
        for plan_r, t_r, ins_r in tareas_refuerzo_creadas[:cant_refuerzo]:
            ins_escalados = [
                {
                    "nombre": x["nombre"],
                    "cantidad": round(x["cantidad"] * factor_consumo, 2) if x["unidad"] in ("L", "KG") else round(x["cantidad"] * factor_consumo, 1),
                    "unidad": x["unidad"],
                }
                for x in ins_r
            ]
            items_del_dia.append((plan_r, t_r, ins_escalados))

        if offset % 7 in (0, 3):
            items_del_dia.append((
                plan_heladera, t_heladera_semanal,
                [
                    {"nombre": "Detergente Neutro Espumante", "cantidad": round(0.45 * factor_consumo, 2), "unidad": "L"},
                    {"nombre": "Sanitizante Clorado Liquido", "cantidad": round(0.2 * factor_consumo, 2), "unidad": "L"},
                ]
            ))
            items_del_dia.append((
                plan_camara, t_camara_semanal,
                [
                    {"nombre": "Amonio Cuaternario 5ta Generacion", "cantidad": round(0.4 * factor_consumo, 2), "unidad": "L"},
                ]
            ))
            items_del_dia.append((
                plan_horno, t_horno_semanal,
                [
                    {"nombre": "Desengrasante Alcalino Pesado", "cantidad": round(0.55 * factor_consumo, 2), "unidad": "L"},
                    {"nombre": "Soda Caustica en Escamas", "cantidad": round(0.3 * factor_consumo, 2), "unidad": "KG"},
                ]
            ))
            items_del_dia.append((
                plan_amasadora, t_amasadora_semanal,
                [
                    {"nombre": "Desengrasante Alcalino Pesado", "cantidad": round(0.35 * factor_consumo, 2), "unidad": "L"},
                ]
            ))

        if offset % 25 == 0:
            items_del_dia.append((
                plan_freezer, t_freezer_mensual,
                [
                    {"nombre": "Amonio Cuaternario 5ta Generacion", "cantidad": round(0.25 * factor_consumo, 2), "unidad": "L"},
                    {"nombre": "Polvo Abrasivo Sanitizante", "cantidad": round(180.0 * factor_consumo, 1), "unidad": "G"},
                    {"nombre": "Bloque Desincrustante Quimico", "cantidad": 1.0, "unidad": "UN"},
                    {"nombre": "Desinfectante Concentrado Peracetico", "cantidad": round(200.0 * factor_consumo, 1), "unidad": "ML"},
                    {"nombre": "Pastillas Sanitizantes de Cisterna", "cantidad": 2.0, "unidad": "UN"},
                    {"nombre": "Hipoclorito de Calcio Granulado", "cantidad": round(0.5 * factor_consumo, 2), "unidad": "KG"},
                    {"nombre": "Pastillas Efervescentes Cloradas", "cantidad": round(40.0 * factor_consumo, 1), "unidad": "G"},
                    {"nombre": "Jabon Antibacterial Clorhexidina", "cantidad": round(90.0 * factor_consumo, 1), "unidad": "ML"},
                ]
            ))

        for j, (plan, tarea, insumos) in enumerate(items_del_dia):
            umbral_ok = min(0.98, prob_por_plan.get(plan.id, 0.82) * factor_dia_cump)
            tirada = rng_graf.random()
            if tirada < umbral_ok:
                estado_it = EstadoTareaItem.REALIZADO
                motivo_it = None
            elif tirada < umbral_ok + (1.0 - umbral_ok) * 0.45:
                estado_it = EstadoTareaItem.NO_REALIZADO
                motivo_it = rng_graf.choice(motivos_hist)
            else:
                estado_it = EstadoTareaItem.PENDIENTE
                motivo_it = None
            realizada = estado_it == EstadoTareaItem.REALIZADO
            item = ChecklistItem(
                plan_id=plan.id,
                nombre_plan=plan.nombre,
                tarea_id=tarea.id,
                nombre_tarea=tarea.nombre,
                descripcion_tarea=tarea.descripcion,
                frecuencia=tarea.frecuencia,
                estado=estado_it,
                motivo_no_realizado=motivo_it,
                responsable_legajo=responsable.legajo if estado_it != EstadoTareaItem.PENDIENTE else None,
                insumos_utilizados=json.dumps(insumos, ensure_ascii=False) if realizada else None,
                fecha_hora_fin=datetime.combine(fecha, datetime.min.time()) + timedelta(hours=9, minutes=15 * j) if realizada else None,
            )
            checklist.items.append(item)
        db.add(checklist)
    db.commit()

    insumos_hoy_por_defecto = [
        InsumoUtilizadoPlaceholder(nombre="Alcohol Isopropilico 70 Spray", cantidad=90.0, unidad="ML"),
        InsumoUtilizadoPlaceholder(nombre="Detergente Neutro Espumante", cantidad=0.08, unidad="L"),
    ]
    chk_hoy_martin = None
    for resp_hoy in [marcos, juan, lucia, sofia, carlos, diego, valentina, martin]:
        try:
            chk_hoy = generar_checklist(db, ChecklistGenerar(responsable_legajo=resp_hoy.legajo, fecha=date.today()))
        except Exception:
            continue
        if resp_hoy.legajo == martin.legajo:
            chk_hoy_martin = chk_hoy
        for idx_hoy, it_hoy in enumerate(chk_hoy.items):
            if resp_hoy.legajo == martin.legajo and idx_hoy == len(chk_hoy.items) - 1:
                continue
            completar_tarea(
                db,
                chk_hoy.id,
                it_hoy.id,
                CompletarTareaSchema(
                    responsable_legajo=resp_hoy.legajo,
                    insumos_utilizados=insumos_hoy_por_defecto,
                ),
            )

    if chk_hoy_martin and chk_hoy_martin.items:
        item_no_realizado = chk_hoy_martin.items[-1]
        item_no_realizado.estado = EstadoTareaItem.NO_REALIZADO
        item_no_realizado.motivo_no_realizado = "Equipo en funcionamiento continuo o producción activa"
        db.commit()

        item_hist = ChecklistItemHistorial(
            item_id=item_no_realizado.id,
            fecha_hora=datetime.now() - timedelta(minutes=45),
            accion="NO_REALIZADO",
            detalle="Marcada como no realizada: Equipo en funcionamiento continuo o producción activa",
        )
        db.add(item_hist)

        reasignacion_demo = ReasignacionPendiente(
            item_origen_id=item_no_realizado.id,
            checklist_origen_id=chk_hoy_martin.id,
            nuevo_responsable_legajo=carlos.legajo,
            plan_id=item_no_realizado.plan_id,
            nombre_plan=item_no_realizado.nombre_plan,
            tarea_id=item_no_realizado.tarea_id,
            nombre_tarea=item_no_realizado.nombre_tarea,
            descripcion_tarea=item_no_realizado.descripcion_tarea,
            frecuencia=item_no_realizado.frecuencia,
            fecha_origen=date.today(),
            motivo="Reasignacion operativa para turno tarde",
        )
        db.add(reasignacion_demo)
        db.commit()

    motivos_seed = [
        "Falta de insumo químico o desinfectante requerido",
        "Equipo en funcionamiento continuo o producción activa",
        "Equipo fuera de servicio o en mantenimiento preventivo",
        "Corte temporal de suministro de agua potable",
        "Falta o rotura de elementos de limpieza (esponjas, cepillos, paños)",
        "Sector bloqueado u obstaculizado por tareas de mantenimiento edilicio",
        "Priorización operativa por urgencia sanitaria o derrame",
        "Acceso restringido por sanitización previa o tiempo de contacto químico",
    ]
    for nom_m in motivos_seed:
        if not db.query(MotivoNoRealizado).filter_by(nombre=nom_m).first():
            db.add(MotivoNoRealizado(nombre=nom_m, activo=True))
    db.commit()

    tipos_doc_seed = [
        "Procedimiento Operativo",
        "Manual de Calidad",
        "Registro de Control",
        "Instructivo de Trabajo",
        "Ficha Técnica",
    ]
    for nom_td in tipos_doc_seed:
        if not db.query(TipoDocModel).filter_by(nombre=nom_td).first():
            db.add(TipoDocModel(nombre=nom_td))
    db.commit()

    pdf_poes = UploadFile(file=io.BytesIO(generar_pdf_valido("POES - Sanitizacion General", "Procedimiento Operativo Estandarizado de Saneamiento")), filename="poes_general.pdf")
    crear_documento(
        db,
        titulo="POES - Procedimiento Operativo Estandarizado de Saneamiento",
        tipo="Procedimiento",
        version="1.0",
        file=pdf_poes,
        descripcion="Procedimientos de limpieza y desinfeccion de superficies en contacto con alimentos",
        fecha_vigencia=hoy.date() - timedelta(days=90),
        fecha_vencimiento=hoy.date() + timedelta(days=95),
        responsable_legajo=ana.legajo,
    )

    pdf_mip = UploadFile(file=io.BytesIO(generar_pdf_valido("Plan MIP - Control de Plagas", "Manejo Integrado de Plagas")), filename="plan_mip.pdf")
    crear_documento(
        db,
        titulo="Plan MIP - Manejo Integrado de Plagas",
        tipo="Procedimiento",
        version="1.0",
        file=pdf_mip,
        descripcion="Programa de monitoreo, cebaderas, trampas de luz y barreras fisicas",
        fecha_vigencia=hoy.date() - timedelta(days=60),
        fecha_vencimiento=hoy.date() + timedelta(days=75),
        responsable_legajo=ana.legajo,
    )

    pdf1 = UploadFile(file=io.BytesIO(generar_pdf_valido("Manual de Buenas Practicas de Manufactura", "Version 1.0 (Archivada)")), filename="manual_bpm_v1.pdf")
    doc_bpm = crear_documento(
        db,
        titulo="Manual de Buenas Practicas de Manufactura",
        tipo="Manual de BPM",
        version="1.0",
        file=pdf1,
        descripcion="Procedimientos operativos y sanitarios de produccion",
        fecha_vigencia=hoy.date() - timedelta(days=365),
        fecha_vencimiento=hoy.date() - timedelta(days=60),
        responsable_legajo=ana.legajo,
    )
    pdf2 = UploadFile(file=io.BytesIO(generar_pdf_valido("Manual de Buenas Practicas de Manufactura", "Version 2.0 (Vigente)")), filename="manual_bpm_v2.pdf")
    subir_nueva_version(
        db,
        documento_id=doc_bpm.id,
        version="2.0",
        file=pdf2,
        fecha_vencimiento=hoy.date() + timedelta(days=180),
        responsable_legajo=ana.legajo,
    )

    pdf_recall = UploadFile(file=io.BytesIO(generar_pdf_valido("Procedimiento de Recall y Trazabilidad", "Version 1.0")), filename="procedimiento_recall.pdf")
    crear_documento(
        db,
        titulo="Procedimiento de Trazabilidad y Retiro de Producto",
        tipo="Procedimiento",
        version="1.0",
        file=pdf_recall,
        descripcion="Protocolo de respuesta ante contingencias y retiro de lotes del mercado",
        fecha_vigencia=hoy.date() - timedelta(days=120),
        fecha_vencimiento=hoy.date() + timedelta(days=12),
        responsable_legajo=laura.legajo,
    )

    planes_cal = [
        ("Heladera Exhibidora", 180, 45),
        ("Horno Convector", 180, 60),
        ("Freezer Deposito", 180, 75),
        ("Termometro Pinche", 30, 24),
        ("Balanza Digital de Cuadra", 180, 50),
        ("Camara Frigorifica", 90, 20),
        ("Amasadora Industrial", 365, 90),
        ("Balanza de Precision", 90, 30),
        ("Batidora Planetaria", 365, 110),
    ]
    for nombre_equipo, periodicidad, dias_desde in planes_cal:
        equipo = db.query(Equipo).filter(Equipo.nombre == nombre_equipo).one()
        ultimo = hoy - timedelta(days=dias_desde)
        plan_cal = Plan_de_Calibracion(
            nombre=f"Calibracion {nombre_equipo}",
            fecha_mantenimiento=ultimo,
            fecha_vencimiento=ultimo + timedelta(days=periodicidad),
            periodicidad_De_cambio=periodicidad,
            descripcion=f"Calibracion periodica de {nombre_equipo} contra patron certificado",
            equipo_id=equipo.id,
        )
        db.add(plan_cal)
        db.flush()
        nombre_archivo = f"calibracion_{plan_cal.id}_{ultimo:%Y%m%d}.pdf"
        (carpeta_calibraciones / nombre_archivo).write_bytes(
            generar_pdf_valido(f"Certificado de calibracion: {nombre_equipo}", f"Realizada el {ultimo:%d/%m/%Y}")
        )
        db.add(Calibracion_Realizada(
            fecha_d_realizacion=ultimo,
            formato_archivo=f"/calibracion_realizada/archivos/{nombre_archivo}",
            plan_calibracion_id=plan_cal.id,
        ))
    db.commit()

    cat_equip = crear_categoria(db, CategoriaIncidenteCreate(nombre="Equipamiento / Maquinaria", descripcion="Fallas mecánicas, eléctricas o desvíos térmicos en maquinarias de elaboración"))
    cat_hig = crear_categoria(db, CategoriaIncidenteCreate(nombre="Higiene y Limpieza", descripcion="Desvíos en POES, derrames, falta de sanitización o suciedad acumulada"))
    cat_edil = crear_categoria(db, CategoriaIncidenteCreate(nombre="Edilicio e Infraestructura", descripcion="Pérdidas de agua, rotura de vidrios, problemas de iluminación o desagües"))
    cat_mat = crear_categoria(db, CategoriaIncidenteCreate(nombre="Materia Prima e Insumos", descripcion="Desvíos en materias primas, rotulación, embalajes o conservación"))
    cat_plagas = crear_categoria(db, CategoriaIncidenteCreate(nombre="Control de Plagas", descripcion="Detección o indicios de vectores y problemas en barreras físicas"))
    cat_bpm = crear_categoria(db, CategoriaIncidenteCreate(nombre="Conducta y Buenas Prácticas", descripcion="Incumplimiento de indumentaria, cofia, higiene de manos o protocolos sanitarios"))

    incidentes_data = [
        ("Se detecto una perdida leve de agua debajo de la bacha del sector de lavado.", EstadoIncidente.PENDIENTE, 1.0, juan, None, None, None, TipoIncidente.EDILICIO, cat_edil.id),
        ("Desvio menor en la medicion de humedad en camara de fermentacion de cuadra.", EstadoIncidente.EN_REVISION, 3.0, marcos, None, None, None, TipoIncidente.EQUIPAMIENTO, cat_equip.id),
        ("Falta de jabon antibacterial en el lavamanos de la cocina.", EstadoIncidente.CERRADO, 9.0, marcos, ana, "Se repuso el jabon antibacterial y se agrego control al checklist diario.", None, TipoIncidente.LIMPIEZA, cat_hig.id),
        ("Envase de desengrasante con rotulo secundario semiborrado.", EstadoIncidente.CERRADO, 21.0, marcos, ana, "Se reimprimio y coloco etiqueta normalizada segun norma SGA.", None, TipoIncidente.LIMPIEZA, cat_hig.id),
        ("Luminaria del sector cuadra con parpadeo constante.", EstadoIncidente.CERRADO, 28.0, carlos, laura, "Se reemplazo el tubo LED estanco por mantenimiento interno.", None, TipoIncidente.EDILICIO, cat_edil.id),
    ]

    plantillas_inc_hist = [
        ("Desajuste de temperatura en horno convector durante turno mañana.", TipoIncidente.EQUIPAMIENTO, cat_equip.id, "Se recalibro sensor y se verifico curva termica."),
        ("Acumulacion de harina en canaleta trasera de amasadora.", TipoIncidente.LIMPIEZA, cat_hig.id, "Se realizo limpieza profunda y se refuerza control POES."),
        ("Sello de puerta de camara frigorifica con desgaste leve.", TipoIncidente.EDILICIO, cat_edil.id, "Se reemplazo burlete perimetral."),
        ("Bolsa de harina recibida con rotura parcial en paleta.", TipoIncidente.MATERIA_PRIMA, cat_mat.id, "Se rechazo bulto danado y se notifico al proveedor."),
        ("Trampa adhesiva de monitoreo de plagas desplazada en deposito.", TipoIncidente.PLAGAS, cat_plagas.id, "Se reposiciono cebadera y se registro visita de control."),
        ("Falta de registro de lavado de manos al cambio de turno.", TipoIncidente.CONDUCTA, cat_bpm.id, "Se realizo recordatorio operativo de BPM al equipo."),
        ("Goteo en valvula de desague de bacha principal.", TipoIncidente.EDILICIO, cat_edil.id, "Se cambio junta y se probo estanqueidad."),
        ("Variacion en peso de balanza de precision previo a control.", TipoIncidente.EQUIPAMIENTO, cat_equip.id, "Se ajusto tara y se programo verificacion externa."),
    ]
    cantidades_por_mes_atras = [(1, 2), (2, 3), (3, 1), (4, 2), (5, 1)]
    for meses_atras, cant_m in cantidades_por_mes_atras:
        for k_inc in range(cant_m):
            desc_h, tipo_h, cat_h, acc_h = plantillas_inc_hist[(meses_atras * 3 + k_inc) % len(plantillas_inc_hist)]
            dias_atras = meses_atras * 30 + rng_graf.randint(1, 25)
            rep_h = responsables[(meses_atras + k_inc) % len(responsables)]
            est_h = EstadoIncidente.DESCARTADO if (k_inc % 7 == 6) else EstadoIncidente.CERRADO
            incidentes_data.append((f"{desc_h} (Reg. M-{meses_atras}.{k_inc + 1})", est_h, float(dias_atras), rep_h, ana if k_inc % 2 == 0 else laura, acc_h, None, tipo_h, cat_h))

    for desc, estado, dias, reporta, resuelve, accion, motivo, tipo_inc, cat_id in incidentes_data:
        creado = hoy - timedelta(days=dias)
        cerrado = creado + timedelta(days=1) if estado in (EstadoIncidente.CERRADO, EstadoIncidente.DESCARTADO) else None
        db.add(Incidente(
            descripcion=desc,
            tipo=tipo_inc,
            categoria_id=cat_id,
            estado=estado,
            creado_el=creado,
            reportado_por_id=reporta.legajo,
            accion_correctiva=accion,
            cerrado_el=cerrado,
            resuelto_por_id=resuelve.legajo if resuelve else None,
            motivo_reapertura=motivo,
        ))
    db.commit()

    t_manip = crear_tipo_certificado(db, "Carnet de Manipulacion de Alimentos")
    t_libreta = crear_tipo_certificado(db, "Libreta Sanitaria")
    t_curso = crear_tipo_certificado(db, "Curso de BPM")
    t_hs = crear_tipo_certificado(db, "Capacitacion en Higiene y Seguridad")
    t_primeros = crear_tipo_certificado(db, "Primeros Auxilios y Evacuacion")

    def pdf_certificado(titulo: str, persona) -> UploadFile:
        contenido = generar_pdf_valido(titulo, f"{persona.nombre} {persona.apellido} - Legajo {persona.legajo}")
        return UploadFile(file=io.BytesIO(contenido), filename=f"{titulo.lower().replace(' ', '_')}.pdf")

    certificados = [
        (marcos, t_manip, 120, True),
        (sofia, t_hs, 165, True),
        (carlos, t_libreta, 95, True),
        (juan, t_libreta, 85, False),
        (lucia, t_libreta, 8, True),
        (diego, t_manip, 110, True),
        (juan, t_manip, 180, True),
        (ana, t_manip, 270, True),
        (ana, t_curso, 90, True),
        (marcos, t_hs, 65, False),
        (lucia, t_curso, 350, True),
        (sofia, t_manip, 130, False),
        (laura, t_libreta, 200, True),
        (laura, t_hs, 150, True),
        (valentina, t_manip, 310, True),
        (valentina, t_curso, 220, True),
        (martin, t_manip, 140, True),
        (martin, t_primeros, 60, True),
    ]
    for persona, tipo, dias, con_archivo in certificados:
        crear_certificado(
            db,
            id_tipo=tipo.id,
            fechaVencimiento=hoy + timedelta(days=dias),
            legajo_persona=persona.legajo,
            archivo=pdf_certificado(tipo.nombre, persona) if con_archivo else None,
        )
    db.commit()

    pdf_amb_plagas = UploadFile(file=io.BytesIO(generar_pdf_valido("Certificado de Desinsectacion y Desratizacion", "Servicio Mensual de Control de Plagas")), filename="control_plagas.pdf")
    crear_control_ambiental(
        db,
        tipo=TipoControlAmbiental.PLAGAS,
        periodicidad_dias=30,
        observaciones="Servicio periódico realizado por Fumigaciones Ambientales SRL. Cebaderas operativas y sin novedades.",
        fecha_realizacion_inicial=hoy.date() - timedelta(days=8),
        file=pdf_amb_plagas,
    )

    pdf_amb_agua = UploadFile(file=io.BytesIO(generar_pdf_valido("Analisis Fisico-Quimico y Microbiologico de Agua", "Laboratorio Central de Aguas")), filename="analisis_agua.pdf")
    crear_control_ambiental(
        db,
        tipo=TipoControlAmbiental.AGUA,
        periodicidad_dias=180,
        observaciones="Muestreo de red y pozo apto para consumo humano segun CAA Articulo 982.",
        fecha_realizacion_inicial=hoy.date() - timedelta(days=40),
        file=pdf_amb_agua,
    )

    pdf_amb_tanque = UploadFile(file=io.BytesIO(generar_pdf_valido("Certificado de Limpieza y Desinfeccion de Tanques", "Tanques de Reserva Agua Potable")), filename="limpieza_tanque.pdf")
    crear_control_ambiental(
        db,
        tipo=TipoControlAmbiental.TANQUE,
        periodicidad_dias=180,
        observaciones="Limpieza de sedimentos, lavado a presion y cloracion de cisternas y tanques elevados.",
        fecha_realizacion_inicial=hoy.date() - timedelta(days=65),
        file=pdf_amb_tanque,
    )

    notificaciones_seed = [
        (juan.legajo, "Tarea de Limpieza Asignada", "Tiene asignada la tarea Desinfeccion de Superficies en Heladera Exhibidora.", "TAREA", hoy - timedelta(hours=2), False),
        (juan.legajo, "Vencimiento Próximo de Materia Prima", "El insumo Queso de Maquina vence en 8 días.", "VENCIMIENTO", hoy - timedelta(hours=5), True),
        (ana.legajo, "Nuevo Incidente Reportado", "Se reportó pérdida de agua en Bacha del sector de lavado.", "INCIDENTE", hoy - timedelta(hours=3), False),
        (ana.legajo, "Documento Vencido", "El documento POES General ha vencido hace 8 días.", "VENCIMIENTO", hoy - timedelta(days=1), False),
        (marcos.legajo, "Calibración Requerida", "La Heladera Exhibidora se encuentra con calibración vencida.", "CALIBRACION", hoy - timedelta(days=2), True),
        (marcos.legajo, "Lote Registrado Exitosamente", "Se registró el lote de Pan de Campo.", "PRODUCCION", hoy - timedelta(hours=6), False),
        (lucia.legajo, "Inspección Programada", "Recordatorio de control de temperaturas de cámaras frigoríficas.", "TAREA", hoy - timedelta(hours=1), False),
        (sofia.legajo, "Actualización de Libreta Sanitaria", "Su Libreta Sanitaria vence en 4 días.", "VENCIMIENTO", hoy - timedelta(days=1), False),
        (carlos.legajo, "Tarea de Sanitización Asignada", "Limpieza de Vidrio y Burlete Frontal del Horno Convector asignada.", "TAREA", hoy - timedelta(hours=4), False),
        (laura.legajo, "Alerta de Stock Crítico", "El insumo Crema de Leche ha alcanzado el nivel de reposición.", "STOCK", hoy - timedelta(days=2), True),
    ]
    if operador_user:
        notificaciones_seed.append((operador_user.legajo, "Checklist Diario Asignado", "Tiene checklist pendiente de sanitización asignado para hoy.", "TAREA", hoy - timedelta(hours=1), False))
    if adminopp_user:
        notificaciones_seed.append((adminopp_user.legajo, "Control Ambiental Vencido", "El control de Limpieza de Tanque se encuentra vencido y requiere visita técnica.", "VENCIMIENTO", hoy - timedelta(days=1), False))

    for uid, tit, msg, tip, fec, lei in notificaciones_seed:
        db.add(Notificacion(
            usuario_id=uid,
            titulo=tit,
            mensaje=msg,
            tipo=tip,
            fecha=fec,
            leida=lei,
            leida_el=fec + timedelta(minutes=10) if lei else None,
        ))
    db.commit()

    p_pan = Producto(nombre="Pan de Campo", descripcion="Pan rústico de masa madre 500g", unidad_medida_id=unidades_map["kilogramos"], equivalencia_gramos_unidad=1000.0, cantidad_por_envase=0.5, peso_unidad_g=500.0, tamano_porcion_g=50.0, descripcion_porcion="1 rebanada (50g)", medida_casera="1 rebanada", conservacion="Conservar en lugar fresco y seco. Una vez abierto consumir dentro de las 72 horas.", aplica_rotulado=True, activo=True, visible_publico=True)
    p_medialunas = Producto(nombre="Medialunas de Manteca", descripcion="Medialunas dulces hojaldradas (50g por unidad)", unidad_medida_id=unidades_map["gramos"], equivalencia_gramos_unidad=1.0, cantidad_por_envase=50.0, peso_unidad_g=50.0, tamano_porcion_g=50.0, descripcion_porcion="1 medialuna (50g)", medida_casera="1 unidad", conservacion="Conservar en lugar fresco y seco hasta 48 horas o refrigerar entre 2°C y 6°C.", aplica_rotulado=True, activo=True, visible_publico=True)
    p_baguette = Producto(nombre="Baguette Tradicional", descripcion="Baguette artesanal crujiente 250g", unidad_medida_id=unidades_map["gramos"], equivalencia_gramos_unidad=1.0, cantidad_por_envase=250.0, peso_unidad_g=250.0, tamano_porcion_g=50.0, descripcion_porcion="1 trozo (50g)", medida_casera="1 trozo", conservacion="Mantener en bolsa de papel en ambiente fresco y seco.", aplica_rotulado=True, activo=True, visible_publico=True)
    p_torta = Producto(nombre="Torta de Chocolate", descripcion="Torta artesanal húmeda con cobertura semiamarga 1,2 kg", unidad_medida_id=unidades_map["kilogramos"], equivalencia_gramos_unidad=1000.0, cantidad_por_envase=1.2, peso_unidad_g=1200.0, tamano_porcion_g=60.0, descripcion_porcion="1 porción (60g)", medida_casera="1 porción", conservacion="Mantener refrigerado entre 2°C y 6°C. Consumir preferentemente dentro de los 5 días.", aplica_rotulado=True, activo=True, visible_publico=True)
    p_lactal = Producto(nombre="Pan Lactal Blanco", descripcion="Pan de molde enriquecido con leche 450g", unidad_medida_id=unidades_map["gramos"], equivalencia_gramos_unidad=1.0, cantidad_por_envase=450.0, peso_unidad_g=450.0, tamano_porcion_g=50.0, descripcion_porcion="2 rebanadas (50g)", medida_casera="2 rebanadas", conservacion="Conservar en envase bien cerrado en lugar fresco y seco.", aplica_rotulado=True, activo=True, visible_publico=True)
    p_salvado = Producto(nombre="Pan de Salvado y Semillas", descripcion="Pan integral con mix de semillas 450g", unidad_medida_id=unidades_map["gramos"], equivalencia_gramos_unidad=1.0, cantidad_por_envase=450.0, peso_unidad_g=450.0, tamano_porcion_g=50.0, descripcion_porcion="2 rebanadas (50g)", medida_casera="2 rebanadas", conservacion="Conservar en lugar fresco y seco protegido de la luz solar.", aplica_rotulado=True, activo=True, visible_publico=True)
    p_facturas = Producto(nombre="Facturas Surtidas", descripcion="Docena de facturas surtidas (0,6 kg)", unidad_medida_id=unidades_map["kilogramos"], equivalencia_gramos_unidad=1000.0, cantidad_por_envase=0.6, peso_unidad_g=600.0, conservacion="Conservar a temperatura ambiente y consumir en el día.", aplica_rotulado=True, activo=True, visible_publico=True)
    p_budin = Producto(nombre="Budin de Limon y Glaseado", descripcion="Budín esponjoso con glaseado de limón 350g", unidad_medida_id=unidades_map["gramos"], equivalencia_gramos_unidad=1.0, cantidad_por_envase=350.0, peso_unidad_g=350.0, tamano_porcion_g=60.0, descripcion_porcion="1 rebanada (60g)", medida_casera="1 rebanada", conservacion="Conservar en lugar fresco y seco hasta 7 días.", aplica_rotulado=True, activo=True, visible_publico=False)
    p_chipa = Producto(nombre="Chipa Tradicional", descripcion="Bolsa de chipá de queso y almidón de mandioca 0,5 kg", unidad_medida_id=unidades_map["kilogramos"], equivalencia_gramos_unidad=1000.0, cantidad_por_envase=0.5, peso_unidad_g=500.0, conservacion="Mantener refrigerado a 4°C o congelado a -18°C.", aplica_rotulado=True, activo=True, visible_publico=True)
    p_ciabatta = Producto(nombre="Ciabatta Rústica", descripcion="Pan italiano de alta hidratación 300g (venta directa sin envase)", unidad_medida_id=unidades_map["gramos"], equivalencia_gramos_unidad=1.0, cantidad_por_envase=300.0, peso_unidad_g=300.0, tamano_porcion_g=50.0, medida_casera="1 trozo", conservacion="Consumir preferentemente en el día.", aplica_rotulado=False, activo=True, visible_publico=False)
    p_milanesa = Producto(nombre="Milanesa de Pollo", descripcion="Milanesas de pollo rebozadas acondicionadas en bandejas de 2 kg (lapso de aptitud 72 hs)", unidad_medida_id=unidades_map["kilogramos"], equivalencia_gramos_unidad=1000.0, cantidad_por_envase=2.0, peso_unidad_g=2000.0, tamano_porcion_g=130.0, porciones_por_envase=15.38, descripcion_porcion="130 g (1/2 unidad)", medida_casera="1/2 unidad", conservacion="Conservar refrigerado, entre 0 y 5°C. Cocinar completamente antes de consumir. Al final de cocción, no se deberán desprender jugos rosados ni vestigios de tal color en la superficie de corte.", aplica_rotulado=True, activo=True, visible_publico=True)
    p_limonada = Producto(nombre="Limonada Artesanal", descripcion="Bebida refrescante de limón en botella de 2 L", unidad_medida_id=unidades_map["litros"], equivalencia_gramos_unidad=1020.0, cantidad_por_envase=2.0, peso_unidad_g=2040.0, tamano_porcion_g=200.0, descripcion_porcion="1 vaso (200 g)", medida_casera="1 vaso", conservacion="Conservar refrigerado entre 2°C y 6°C. Una vez abierto consumir dentro de las 48 horas.", aplica_rotulado=True, activo=True, visible_publico=True)

    p_pan.alergenos_precaucion = [alergenos_map["Granos de sésamo"], alergenos_map["Soja"]]
    p_medialunas.alergenos_precaucion = [alergenos_map["Frutos de cáscara"], alergenos_map["Soja"]]
    p_torta.alergenos_precaucion = [alergenos_map["Frutos de cáscara"], alergenos_map["Cacahuete / Maní"]]
    p_lactal.alergenos_precaucion = [alergenos_map["Huevo"], alergenos_map["Soja"]]
    p_salvado.alergenos_precaucion = [alergenos_map["Frutos de cáscara"], alergenos_map["Lácteos"]]

    db.add_all([p_pan, p_medialunas, p_baguette, p_torta, p_lactal, p_salvado, p_facturas, p_budin, p_chipa, p_ciabatta, p_milanesa, p_limonada])
    db.commit()

    insumos_map = {i.nombre: i for i in db.query(Insumo).all()}

    asegurar_parametros_defecto(db)

    receta_pan = Receta(
        nombre="Pan de Campo",
        rendimiento_final=2.8,
        id_producto=p_pan.id,
        operario_legajo=juan.legajo,
        activo=True,
    )
    db.add(receta_pan)
    db.flush()

    version_pan_v1 = VersionReceta(
        receta_id=receta_pan.id,
        version=1,
        rendimiento_final=2.76,
        archivado=True,
        es_vigente=False,
        fecha_vigencia=hoy - timedelta(days=90),
        fecha_vencimiento=hoy - timedelta(days=15),
        creado_por_legajo=juan.legajo,
        creado_por_usuario="Juan Perez",
        creado_el=hoy - timedelta(days=90),
    )
    db.add(version_pan_v1)
    db.flush()

    db.add_all([
        RecetaDetalle(
            nombre="Pesado de Harina 000",
            version_receta_id=version_pan_v1.id,
            tipo_insumo_id=insumos_map["Harina 000"].tipo_insumo_id,
            cantidad=1000.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Pesar harina de trigo 000.",
        ),
        RecetaDetalle(
            nombre="Hidratación inicial",
            version_receta_id=version_pan_v1.id,
            tipo_insumo_id=insumos_map["Agua Potable"].tipo_insumo_id,
            cantidad=580.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Incorporar agua potable a temperatura ambiente.",
        ),
        RecetaDetalle(
            nombre="Agregado de Sal fina",
            version_receta_id=version_pan_v1.id,
            tipo_insumo_id=insumos_map["Sal Fina"].tipo_insumo_id,
            cantidad=22.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Incorporar sal fina hacia el final del amasado.",
        ),
    ])

    version_pan = VersionReceta(
        receta_id=receta_pan.id,
        version=2,
        rendimiento_final=2.8,
        archivado=False,
        es_vigente=True,
        fecha_vigencia=hoy - timedelta(days=14),
        creado_por_legajo=juan.legajo,
        creado_por_usuario="Juan Perez",
        creado_el=hoy - timedelta(days=14),
    )
    db.add(version_pan)
    db.flush()

    detalles_pan = [
        RecetaDetalle(
            nombre="Pesado y tamizado de Harina 000",
            version_receta_id=version_pan.id,
            tipo_insumo_id=insumos_map["Harina 000"].tipo_insumo_id,
            cantidad=1000.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Pesar harina de trigo 000 y tamizar.",
            parametros_control_json=json.dumps([{"nombre_dato": "Humedad relativa ambiente", "unidad_medida": "%", "umbral_minimo": 45.0, "umbral_maximo": 65.0}]),
        ),
        RecetaDetalle(
            nombre="Incorporacion de Agua potable",
            version_receta_id=version_pan.id,
            tipo_insumo_id=insumos_map["Agua Potable"].tipo_insumo_id,
            cantidad=600.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Incorporar agua a temperatura ambiente.",
            parametros_control_json=json.dumps([{"nombre_dato": "Temperatura del agua", "unidad_medida": "°C", "umbral_minimo": 18.0, "umbral_maximo": 24.0}]),
        ),
        RecetaDetalle(
            nombre="Disolucion de Levadura fresca",
            version_receta_id=version_pan.id,
            tipo_insumo_id=insumos_map["Levadura Fresca"].tipo_insumo_id,
            cantidad=30.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Disolver la levadura fresca en parte del agua.",
            parametros_control_json=json.dumps([{"nombre_dato": "Tiempo de fermentación", "unidad_medida": "min", "umbral_minimo": 40.0, "umbral_maximo": 60.0}]),
        ),
        RecetaDetalle(
            nombre="Agregado de Sal fina",
            version_receta_id=version_pan.id,
            tipo_insumo_id=insumos_map["Sal Fina"].tipo_insumo_id,
            cantidad=20.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Incorporar la sal hacia el final del amasado.",
        ),
        RecetaDetalle(
            nombre="Incorporacion de Aceite de girasol",
            version_receta_id=version_pan.id,
            tipo_insumo_id=insumos_map["Aceite de Girasol"].tipo_insumo_id,
            cantidad=20.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Agregar el aceite para mejorar elasticidad y conservacion.",
            parametros_control_json=json.dumps([{"nombre_dato": "Temperatura de horneado", "unidad_medida": "°C", "umbral_minimo": 200.0, "umbral_maximo": 220.0}]),
        ),
    ]
    db.add_all(detalles_pan)
    db.commit()

    p_pan.peso_unidad_g = 500.0
    p_pan.tamano_porcion_g = 50.0
    p_pan.porciones_por_envase = 10.0
    p_pan.descripcion_porcion = "1 rebanada (50g)"
    db.commit()

    calcular_informacion_nutricional(db, p_pan.id, receta_id=receta_pan.id, usuario_actual="Juan Perez")

    receta_medialunas = Receta(
        nombre="Medialunas de Manteca",
        rendimiento_final=22.0,
        id_producto=p_medialunas.id,
        operario_legajo=marcos.legajo,
        activo=True,
    )
    db.add(receta_medialunas)
    db.flush()

    version_medialunas = VersionReceta(
        receta_id=receta_medialunas.id,
        version=1,
        rendimiento_final=22.0,
        archivado=False,
        es_vigente=True,
        creado_por_legajo=marcos.legajo,
        creado_por_usuario="Marcos Diaz",
    )
    db.add(version_medialunas)
    db.flush()

    detalles_medialunas = [
        RecetaDetalle(
            nombre="Tamizado de Harina 0000",
            version_receta_id=version_medialunas.id,
            tipo_insumo_id=insumos_map["Harina 0000"].tipo_insumo_id,
            cantidad=500.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Tamizar harina 0000 para hojaldre liviano.",
        ),
        RecetaDetalle(
            nombre="Empaste con Manteca de primera calidad",
            version_receta_id=version_medialunas.id,
            tipo_insumo_id=insumos_map["Manteca"].tipo_insumo_id,
            cantidad=250.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Preparar el empaste de manteca para las vueltas de hojaldre.",
        ),
        RecetaDetalle(
            nombre="Amasijo con Leche Entera",
            version_receta_id=version_medialunas.id,
            tipo_insumo_id=insumos_map["Leche Entera"].tipo_insumo_id,
            cantidad=200.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Incorporar leche tibia al amasijo.",
        ),
        RecetaDetalle(
            nombre="Endulzado con Azucar Comun",
            version_receta_id=version_medialunas.id,
            tipo_insumo_id=insumos_map["Azucar Comun"].tipo_insumo_id,
            cantidad=100.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Disolver azucar con los liquidos.",
        ),
        RecetaDetalle(
            nombre="Huevos frescos",
            version_receta_id=version_medialunas.id,
            tipo_insumo_id=insumos_map["Huevos"].tipo_insumo_id,
            cantidad=1.0,
            unidad_medida="UNIDADES",
            es_aditivo=False,
            descripcion_pasos="Agregar huevo entero pasteurizado.",
        ),
        RecetaDetalle(
            nombre="Fermentacion con Levadura Fresca",
            version_receta_id=version_medialunas.id,
            tipo_insumo_id=insumos_map["Levadura Fresca"].tipo_insumo_id,
            cantidad=25.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Disolver e incorporar levadura fresca.",
        ),
        RecetaDetalle(
            nombre="Realce de sabor con Sal Fina",
            version_receta_id=version_medialunas.id,
            tipo_insumo_id=insumos_map["Sal Fina"].tipo_insumo_id,
            cantidad=10.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Agregar sal para equilibrar dulzor.",
        ),
        RecetaDetalle(
            nombre="Aromatizado con Esencia de Vainilla",
            version_receta_id=version_medialunas.id,
            tipo_insumo_id=insumos_map["Esencia de Vainilla"].tipo_insumo_id,
            cantidad=10.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Perfumar la masa con esencia de vainilla natural.",
        ),
    ]
    db.add_all(detalles_medialunas)
    db.commit()

    p_medialunas.peso_unidad_g = 50.0
    p_medialunas.tamano_porcion_g = 50.0
    p_medialunas.porciones_por_envase = 1.0
    p_medialunas.descripcion_porcion = "1 medialuna (50g)"
    db.commit()

    calcular_informacion_nutricional(db, p_medialunas.id, receta_id=receta_medialunas.id, usuario_actual="Marcos Diaz")

    receta_baguette = Receta(
        nombre="Baguette Tradicional",
        rendimiento_final=3.0,
        id_producto=p_baguette.id,
        operario_legajo=carlos.legajo,
        activo=True,
    )
    db.add(receta_baguette)
    db.flush()

    version_baguette = VersionReceta(
        receta_id=receta_baguette.id,
        version=1,
        rendimiento_final=3.0,
        archivado=False,
        es_vigente=True,
        creado_por_legajo=carlos.legajo,
        creado_por_usuario="Carlos Ruiz",
    )
    db.add(version_baguette)
    db.flush()

    detalles_baguette = [
        RecetaDetalle(
            nombre="Harina 000 de fuerza",
            version_receta_id=version_baguette.id,
            tipo_insumo_id=insumos_map["Harina 000"].tipo_insumo_id,
            cantidad=500.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Cargar harina 000 en la batea.",
        ),
        RecetaDetalle(
            nombre="Agua potable fria",
            version_receta_id=version_baguette.id,
            tipo_insumo_id=insumos_map["Agua Potable"].tipo_insumo_id,
            cantidad=330.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Autolisis inicial con agua fria.",
        ),
        RecetaDetalle(
            nombre="Levadura fresca",
            version_receta_id=version_baguette.id,
            tipo_insumo_id=insumos_map["Levadura Fresca"].tipo_insumo_id,
            cantidad=15.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Agregar levadura y amasar.",
        ),
        RecetaDetalle(
            nombre="Sal fina",
            version_receta_id=version_baguette.id,
            tipo_insumo_id=insumos_map["Sal Fina"].tipo_insumo_id,
            cantidad=10.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Incorporar sal al finalizar el amasado.",
        ),
    ]
    db.add_all(detalles_baguette)
    db.commit()

    p_baguette.peso_unidad_g = 250.0
    p_baguette.tamano_porcion_g = 50.0
    p_baguette.porciones_por_envase = 5.0
    p_baguette.descripcion_porcion = "1 trozo (50g)"
    db.commit()

    calcular_informacion_nutricional(db, p_baguette.id, receta_id=receta_baguette.id, usuario_actual="Carlos Ruiz")

    receta_lactal = Receta(
        nombre="Pan Lactal Blanco",
        rendimiento_final=2.0,
        id_producto=p_lactal.id,
        operario_legajo=juan.legajo,
        activo=True,
    )
    db.add(receta_lactal)
    db.flush()

    version_lactal = VersionReceta(
        receta_id=receta_lactal.id,
        version=1,
        rendimiento_final=2.0,
        archivado=False,
        es_vigente=True,
        creado_por_legajo=juan.legajo,
        creado_por_usuario="Juan Perez",
    )
    db.add(version_lactal)
    db.flush()

    detalles_lactal = [
        RecetaDetalle(
            nombre="Harina de trigo 000",
            version_receta_id=version_lactal.id,
            tipo_insumo_id=insumos_map["Harina 000"].tipo_insumo_id,
            cantidad=600.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Cargar harina en amasadora.",
        ),
        RecetaDetalle(
            nombre="Leche entera fluida",
            version_receta_id=version_lactal.id,
            tipo_insumo_id=insumos_map["Leche Entera"].tipo_insumo_id,
            cantidad=350.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Hidratar con leche entera para miga suave.",
        ),
        RecetaDetalle(
            nombre="Manteca blanda",
            version_receta_id=version_lactal.id,
            tipo_insumo_id=insumos_map["Manteca"].tipo_insumo_id,
            cantidad=40.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Incorporar manteca pomada al amasijo.",
        ),
        RecetaDetalle(
            nombre="Azucar comun",
            version_receta_id=version_lactal.id,
            tipo_insumo_id=insumos_map["Azucar Comun"].tipo_insumo_id,
            cantidad=25.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Agregar azucar para corteza dorada y fermentacion.",
        ),
        RecetaDetalle(
            nombre="Levadura fresca",
            version_receta_id=version_lactal.id,
            tipo_insumo_id=insumos_map["Levadura Fresca"].tipo_insumo_id,
            cantidad=25.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Incorporar levadura fresca prensada.",
        ),
        RecetaDetalle(
            nombre="Sal fina",
            version_receta_id=version_lactal.id,
            tipo_insumo_id=insumos_map["Sal Fina"].tipo_insumo_id,
            cantidad=12.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Agregar sal al final del amasado.",
        ),
    ]
    db.add_all(detalles_lactal)
    db.commit()

    p_lactal.peso_unidad_g = 450.0
    p_lactal.tamano_porcion_g = 50.0
    p_lactal.porciones_por_envase = 9.0
    p_lactal.descripcion_porcion = "2 rebanadas (50g)"
    db.commit()

    calcular_informacion_nutricional(db, p_lactal.id, receta_id=receta_lactal.id, usuario_actual="Juan Perez")

    receta_salvado = Receta(
        nombre="Pan de Salvado y Semillas",
        rendimiento_final=2.0,
        id_producto=p_salvado.id,
        operario_legajo=juan.legajo,
        activo=True,
    )
    db.add(receta_salvado)
    db.flush()

    version_salvado = VersionReceta(
        receta_id=receta_salvado.id,
        version=1,
        rendimiento_final=2.0,
        archivado=False,
        es_vigente=True,
        creado_por_legajo=juan.legajo,
        creado_por_usuario="Juan Perez",
    )
    db.add(version_salvado)
    db.flush()

    detalles_salvado = [
        RecetaDetalle(
            nombre="Harina Integral Fina rica en fibra",
            version_receta_id=version_salvado.id,
            tipo_insumo_id=insumos_map["Harina Integral Fina"].tipo_insumo_id,
            cantidad=400.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Cargar harina integral para aporte de fibra.",
        ),
        RecetaDetalle(
            nombre="Harina 000 para soporte estructural",
            version_receta_id=version_salvado.id,
            tipo_insumo_id=insumos_map["Harina 000"].tipo_insumo_id,
            cantidad=200.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Mezclar con harina blanca para red de gluten.",
        ),
        RecetaDetalle(
            nombre="Agua potable",
            version_receta_id=version_salvado.id,
            tipo_insumo_id=insumos_map["Agua Potable"].tipo_insumo_id,
            cantidad=380.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Hidratar masa integral.",
        ),
        RecetaDetalle(
            nombre="Semillas de Sesamo",
            version_receta_id=version_salvado.id,
            tipo_insumo_id=insumos_map["Semillas de Sesamo"].tipo_insumo_id,
            cantidad=30.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Incorporar semillas de sesamo blanco tostado.",
        ),
        RecetaDetalle(
            nombre="Semillas de Lino",
            version_receta_id=version_salvado.id,
            tipo_insumo_id=insumos_map["Semillas de Lino"].tipo_insumo_id,
            cantidad=30.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Incorporar semillas de lino marron.",
        ),
        RecetaDetalle(
            nombre="Aceite de girasol",
            version_receta_id=version_salvado.id,
            tipo_insumo_id=insumos_map["Aceite de Girasol"].tipo_insumo_id,
            cantidad=25.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Agregar aceite vegetal para terneza.",
        ),
        RecetaDetalle(
            nombre="Levadura fresca",
            version_receta_id=version_salvado.id,
            tipo_insumo_id=insumos_map["Levadura Fresca"].tipo_insumo_id,
            cantidad=20.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Disolver e integrar levadura fresca.",
        ),
        RecetaDetalle(
            nombre="Sal fina",
            version_receta_id=version_salvado.id,
            tipo_insumo_id=insumos_map["Sal Fina"].tipo_insumo_id,
            cantidad=10.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Agregar sal al final del amasado.",
        ),
        RecetaDetalle(
            nombre="Conservante Propionato de calcio",
            version_receta_id=version_salvado.id,
            tipo_insumo_id=tipos_dict["Propionato de calcio"],
            cantidad=2.0,
            unidad_medida="GRAMOS",
            es_aditivo=True,
            clase_funcional="Conservante",
            numero_ins="INS 282",
            descripcion_pasos="Incorporar propionato de calcio junto a los ingredientes secos para extender vida útil.",
        ),
    ]
    db.add_all(detalles_salvado)
    db.commit()

    p_salvado.peso_unidad_g = 450.0
    p_salvado.tamano_porcion_g = 50.0
    p_salvado.porciones_por_envase = 9.0
    p_salvado.descripcion_porcion = "2 rebanadas (50g)"
    db.commit()

    calcular_informacion_nutricional(db, p_salvado.id, receta_id=receta_salvado.id, usuario_actual="Juan Perez")

    receta_torta = Receta(
        nombre="Torta de Chocolate",
        rendimiento_final=1.0,
        id_producto=p_torta.id,
        operario_legajo=marcos.legajo,
        activo=True,
    )
    db.add(receta_torta)
    db.flush()

    version_torta = VersionReceta(
        receta_id=receta_torta.id,
        version=1,
        rendimiento_final=1.0,
        archivado=False,
        es_vigente=True,
        creado_por_legajo=marcos.legajo,
        creado_por_usuario="Marcos Diaz",
    )
    db.add(version_torta)
    db.flush()

    detalles_torta = [
        RecetaDetalle(
            nombre="Harina 0000 de reposteria",
            version_receta_id=version_torta.id,
            tipo_insumo_id=insumos_map["Harina 0000"].tipo_insumo_id,
            cantidad=350.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Tamizar harina pastelera 0000.",
        ),
        RecetaDetalle(
            nombre="Azucar comun para batido",
            version_receta_id=version_torta.id,
            tipo_insumo_id=insumos_map["Azucar Comun"].tipo_insumo_id,
            cantidad=300.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Batir con manteca hasta cremar.",
        ),
        RecetaDetalle(
            nombre="Chocolate Cobertura Semiamargo",
            version_receta_id=version_torta.id,
            tipo_insumo_id=insumos_map["Chocolate Cobertura Semiamargo"].tipo_insumo_id,
            cantidad=200.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Fundir a baño maria e integrar a la mezcla.",
        ),
        RecetaDetalle(
            nombre="Manteca pomada",
            version_receta_id=version_torta.id,
            tipo_insumo_id=insumos_map["Manteca"].tipo_insumo_id,
            cantidad=180.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Cremar junto al azucar comun.",
        ),
        RecetaDetalle(
            nombre="Huevos enteros",
            version_receta_id=version_torta.id,
            tipo_insumo_id=insumos_map["Huevos"].tipo_insumo_id,
            cantidad=3.0,
            unidad_medida="UNIDADES",
            es_aditivo=False,
            descripcion_pasos="Incorporar de a uno batiendo enérgicamente.",
        ),
        RecetaDetalle(
            nombre="Leche entera",
            version_receta_id=version_torta.id,
            tipo_insumo_id=insumos_map["Leche Entera"].tipo_insumo_id,
            cantidad=150.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Alternar leche con secos en el batido.",
        ),
        RecetaDetalle(
            nombre="Cacao amargo en polvo",
            version_receta_id=version_torta.id,
            tipo_insumo_id=insumos_map["Cacao Amargo en Polvo"].tipo_insumo_id,
            cantidad=50.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Tamizar junto a la harina para intenso sabor chocolate.",
        ),
        RecetaDetalle(
            nombre="Polvo de hornear leudante",
            version_receta_id=version_torta.id,
            tipo_insumo_id=insumos_map["Polvo de Hornear"].tipo_insumo_id,
            cantidad=15.0,
            unidad_medida="GRAMOS",
            es_aditivo=True,
            clase_funcional="Leudante químico",
            numero_ins="INS 500ii",
            descripcion_pasos="Tamizar con la harina para esponjosidad.",
        ),
        RecetaDetalle(
            nombre="Aromatizado con Esencia de vainilla natural",
            version_receta_id=version_torta.id,
            tipo_insumo_id=tipos_dict["Esencia de vainilla natural"],
            cantidad=10.0,
            unidad_medida="MILILITROS",
            es_aditivo=True,
            clase_funcional="Aromatizante",
            numero_ins=None,
            descripcion_pasos="Incorporar esencia de vainilla al batido húmedo antes de integrar los secos.",
        ),
    ]
    db.add_all(detalles_torta)
    db.commit()

    receta_budin = Receta(
        nombre="Budin de Limon y Glaseado",
        rendimiento_final=2.0,
        id_producto=p_budin.id,
        operario_legajo=sofia.legajo,
        activo=True,
    )
    db.add(receta_budin)
    db.flush()

    version_budin = VersionReceta(
        receta_id=receta_budin.id,
        version=1,
        rendimiento_final=2.0,
        archivado=False,
        es_vigente=True,
        creado_por_legajo=sofia.legajo,
        creado_por_usuario="Sofia Gomez",
    )
    db.add(version_budin)
    db.flush()

    db.add_all([
        RecetaDetalle(
            nombre="Tamizado de Harina 0000",
            version_receta_id=version_budin.id,
            tipo_insumo_id=insumos_map["Harina 0000"].tipo_insumo_id,
            cantidad=280.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Tamizar harina 0000 con polvo de hornear.",
        ),
        RecetaDetalle(
            nombre="Batido de Azucar Comun y Huevos",
            version_receta_id=version_budin.id,
            tipo_insumo_id=insumos_map["Azucar Comun"].tipo_insumo_id,
            cantidad=180.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Blanquear azucar comun con huevos frescos.",
        ),
        RecetaDetalle(
            nombre="Incorporacion de Manteca fundida",
            version_receta_id=version_budin.id,
            tipo_insumo_id=insumos_map["Manteca"].tipo_insumo_id,
            cantidad=120.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Sumar manteca pomada al batido.",
        ),
        RecetaDetalle(
            nombre="Aromatizado con Canela Molida",
            version_receta_id=version_budin.id,
            tipo_insumo_id=insumos_map["Canela Molida"].tipo_insumo_id,
            cantidad=12.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Espolvorear canela molida para perfumar la miga.",
        ),
        RecetaDetalle(
            nombre="Leudante Bicarbonato de sodio",
            version_receta_id=version_budin.id,
            tipo_insumo_id=tipos_dict["Bicarbonato de sodio"],
            cantidad=8.0,
            unidad_medida="GRAMOS",
            es_aditivo=True,
            clase_funcional="Leudante químico",
            numero_ins="INS 500ii",
            descripcion_pasos="Tamizar bicarbonato de sodio junto a la harina 0000.",
        ),
        RecetaDetalle(
            nombre="Acidulante Ácido cítrico",
            version_receta_id=version_budin.id,
            tipo_insumo_id=tipos_dict["Ácido cítrico"],
            cantidad=3.0,
            unidad_medida="GRAMOS",
            es_aditivo=True,
            clase_funcional="Acidulante",
            numero_ins="INS 330",
            descripcion_pasos="Disolver ácido cítrico en el glaseado de limón para ajustar acidez.",
        ),
        RecetaDetalle(
            etapa="Preparación",
            nombre="Conservante Sorbato de potasio",
            version_receta_id=version_budin.id,
            tipo_insumo_id=tipos_dict["Sorbato de potasio"],
            cantidad=1.5,
            unidad_medida="GRAMOS",
            es_aditivo=True,
            clase_funcional="Conservante",
            numero_ins="INS 202",
            descripcion_pasos="Integrar sorbato de potasio al batido final para conservación.",
        ),
        RecetaDetalle(
            etapa="Cocción",
            nombre="Horneado controlado",
            version_receta_id=version_budin.id,
            tipo_insumo_id=None,
            cantidad=0.0,
            unidad_medida="UNIDADES",
            es_aditivo=False,
            descripcion_pasos="Hornear los budines hasta dorar y verificar temperatura interna y tiempo exacto.",
            parametros_control_json=json.dumps([
                {"nombre_dato": "Temperatura de horno", "unidad_medida": "°C", "condicion": "RANGO", "umbral_minimo": 175.0, "umbral_maximo": 185.0},
                {"nombre_dato": "Tiempo de cocción", "unidad_medida": "min", "condicion": "EXACTO", "umbral_minimo": 45.0, "umbral_maximo": 45.0},
            ]),
        ),
        RecetaDetalle(
            etapa="Guardado",
            nombre="Enfriado y conservación",
            version_receta_id=version_budin.id,
            tipo_insumo_id=None,
            cantidad=0.0,
            unidad_medida="UNIDADES",
            es_aditivo=False,
            descripcion_pasos="Enfriar sobre rejilla antes de envasar y verificar temperatura del producto.",
            parametros_control_json=json.dumps([
                {"nombre_dato": "Temperatura al envasar", "unidad_medida": "°C", "condicion": "MENOR_QUE", "umbral_minimo": None, "umbral_maximo": 25.0},
            ]),
        ),
    ])
    db.commit()

    calcular_informacion_nutricional(db, p_budin.id, receta_id=receta_budin.id, usuario_actual="Sofia Martinez")

    p_torta.peso_unidad_g = 1200.0
    p_torta.tamano_porcion_g = 60.0
    p_torta.porciones_por_envase = 20.0
    p_torta.descripcion_porcion = "1 porción (60g)"
    db.commit()

    calcular_informacion_nutricional(db, p_torta.id, receta_id=receta_torta.id, usuario_actual="Marcos Diaz")

    op_milanesa = operador_user if operador_user else juan
    receta_milanesa = Receta(
        nombre="Milanesa de Pollo",
        rendimiento_final=1.1575,
        tiempo_maximo_dias=3,
        id_producto=p_milanesa.id,
        operario_legajo=op_milanesa.legajo,
        activo=True,
    )
    db.add(receta_milanesa)
    db.flush()

    version_milanesa = VersionReceta(
        receta_id=receta_milanesa.id,
        version=1,
        rendimiento_final=1.1575,
        tiempo_maximo_dias=3,
        archivado=False,
        es_vigente=True,
        creado_por_legajo=op_milanesa.legajo,
        creado_por_usuario=f"{op_milanesa.nombre} {op_milanesa.apellido}".strip(),
    )
    db.add(version_milanesa)
    db.flush()

    db.add_all([
        RecetaDetalle(
            etapa="Preparación",
            nombre="Fileteado y pesado de Carne de pollo",
            version_receta_id=version_milanesa.id,
            tipo_insumo_id=insumos_map["Carne de Pollo"].tipo_insumo_id,
            cantidad=1000.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Pesar 1 kg de carne de pollo refrigerada (0 a 5°C) y cortar en filetes parejos.",
            parametros_control_json=json.dumps([{"nombre_dato": "Temperatura interna carne", "unidad_medida": "°C", "condicion": "RANGO", "umbral_minimo": 0.0, "umbral_maximo": 5.0}]),
        ),
        RecetaDetalle(
            etapa="Preparación",
            nombre="Hidratación del rebozador con Agua",
            version_receta_id=version_milanesa.id,
            tipo_insumo_id=insumos_map["Agua Potable"].tipo_insumo_id,
            cantidad=280.0,
            unidad_medida="MILILITROS",
            es_aditivo=False,
            descripcion_pasos="Medir 280 ml de agua potable fría para preparar el ligue del butter.",
        ),
        RecetaDetalle(
            etapa="Preparación",
            nombre="Preparación del ligue con Butter",
            version_receta_id=version_milanesa.id,
            tipo_insumo_id=insumos_map["Butter (Rebozador con Sal)"].tipo_insumo_id,
            cantidad=35.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Disolver 0,035 kg de butter (sal, huevo entero en polvo, especias, harina de soja, almidón de trigo, potenciador de sabor INS 621) en el agua y sumergir el pollo.",
        ),
        RecetaDetalle(
            etapa="Empanado y Guardado",
            nombre="Empanado con Pan rallado",
            version_receta_id=version_milanesa.id,
            tipo_insumo_id=insumos_map["Pan Rallado"].tipo_insumo_id,
            cantidad=1000.0,
            unidad_medida="GRAMOS",
            es_aditivo=False,
            descripcion_pasos="Empanar con 1 kg de pan rallado (harina de trigo enriquecida Ley 25630, agua, levadura y sal) y acondicionar en bandejas de 2 kg refrigeradas entre 0 y 5°C.",
            parametros_control_json=json.dumps([{"nombre_dato": "Temperatura de almacenamiento", "unidad_medida": "°C", "condicion": "RANGO", "umbral_minimo": 0.0, "umbral_maximo": 5.0}]),
        ),
    ])
    db.commit()

    calcular_informacion_nutricional(db, p_milanesa.id, receta_id=receta_milanesa.id, usuario_actual="Marcos Diaz")

    lotes_cronograma = []
    estacionalidad_mes = {1: 0.52, 2: 0.64, 3: 0.88, 4: 1.05, 5: 1.32, 6: 1.18, 7: 1.46, 8: 0.94, 9: 0.82, 10: 1.28, 11: 1.52, 12: 1.65}

    for d in range(30):
        f_dia = hoy.date() - timedelta(days=29 - d)
        pico_finde = 1.55 if f_dia.weekday() in (4, 5) else (0.58 if f_dia.weekday() == 0 else 1.0)
        lotes_cronograma.append((p_pan, f_dia, float(round(rng_graf.uniform(28.0, 95.0) * pico_finde)), juan.legajo, [("Harina 000", 32.0), ("Levadura Fresca", 1.1), ("Sal Fina", 0.7)]))
        lotes_cronograma.append((p_medialunas, f_dia, float(round(rng_graf.uniform(75.0, 260.0) * pico_finde)), marcos.legajo, [("Harina 0000", 22.0), ("Manteca", 9.0), ("Azucar Comun", 5.5), ("Huevos", 30.0)]))
        if d % 2 == 0:
            lotes_cronograma.append((p_baguette, f_dia, float(round(rng_graf.uniform(35.0, 125.0) * pico_finde)), carlos.legajo, [("Harina 000", 18.0), ("Levadura Fresca", 0.5), ("Sal Fina", 0.4)]))
        else:
            lotes_cronograma.append((p_facturas, f_dia, float(round(rng_graf.uniform(50.0, 190.0) * pico_finde)), sofia.legajo, [("Harina 0000", 16.0), ("Manteca", 6.5), ("Dulce de Leche Repostero", 4.5)]))
        if d % 3 == 0:
            lotes_cronograma.append((p_torta, f_dia, float(round(rng_graf.uniform(8.0, 42.0) * pico_finde)), marcos.legajo, [("Harina 0000", 7.5), ("Chocolate Cobertura Semiamargo", 5.5), ("Huevos", 18.0)]))
        elif d % 3 == 1:
            lotes_cronograma.append((p_lactal, f_dia, float(round(rng_graf.uniform(30.0, 115.0) * pico_finde)), ana.legajo, [("Harina 0000", 18.0), ("Leche Entera", 5.5), ("Manteca", 2.8)]))
        else:
            lotes_cronograma.append((p_chipa, f_dia, float(round(rng_graf.uniform(18.0, 68.0) * pico_finde)), diego.legajo, [("Almidon de Maiz", 15.0), ("Queso de Maquina", 6.0), ("Huevos", 20.0)]))
        if d % 4 == 0:
            lotes_cronograma.append((p_salvado, f_dia, float(round(rng_graf.uniform(22.0, 78.0) * pico_finde)), diego.legajo, [("Harina Integral Fina", 20.0), ("Semillas de Sesamo", 2.0)]))
        elif d % 4 == 2:
            lotes_cronograma.append((p_ciabatta, f_dia, float(round(rng_graf.uniform(25.0, 88.0) * pico_finde)), carlos.legajo, [("Harina 000", 20.0), ("Aceite de Girasol", 1.5)]))

    for m in range(1, hoy.month):
        mult_m = estacionalidad_mes.get(m, 1.0)
        dias_mes = [4, 11, 18, 25]
        for idx_d, dia_num in enumerate(dias_mes):
            f_mes = date(hoy.year, m, dia_num)
            if f_mes >= hoy.date() - timedelta(days=29):
                continue
            lotes_cronograma.append((p_pan, f_mes, float(round(rng_graf.uniform(45.0, 115.0) * mult_m)), juan.legajo, [("Harina 000", 40.0), ("Levadura Fresca", 1.3)]))
            lotes_cronograma.append((p_medialunas, f_mes, float(round(rng_graf.uniform(110.0, 290.0) * mult_m)), marcos.legajo, [("Harina 0000", 28.0), ("Manteca", 11.0)]))
            if idx_d % 2 == 0:
                lotes_cronograma.append((p_baguette, f_mes, float(round(rng_graf.uniform(40.0, 130.0) * mult_m)), carlos.legajo, [("Harina 000", 22.0), ("Sal Fina", 0.5)]))
                lotes_cronograma.append((p_torta, f_mes, float(round(rng_graf.uniform(12.0, 48.0) * mult_m)), sofia.legajo, [("Harina 0000", 9.0), ("Chocolate Cobertura Semiamargo", 7.0)]))
            else:
                lotes_cronograma.append((p_lactal, f_mes, float(round(rng_graf.uniform(45.0, 125.0) * mult_m)), ana.legajo, [("Harina 0000", 21.0), ("Leche Entera", 6.0)]))
                lotes_cronograma.append((p_facturas, f_mes, float(round(rng_graf.uniform(70.0, 210.0) * mult_m)), marcos.legajo, [("Harina 0000", 19.0), ("Manteca", 7.5)]))

    for idx, (prod, f_lote, cant, resp, ins_lista) in enumerate(lotes_cronograma, start=1):
        cod = f"L-{f_lote:%Y%m%d}-{idx:02d}"
        ver_prod_id = None
        if prod.receta:
            rec_obj = prod.receta[0] if isinstance(prod.receta, list) else prod.receta
            if rec_obj and rec_obj.version_actual:
                ver_prod_id = rec_obj.version_actual.id
        lote_obj = LoteProduccion(
            codigo=cod,
            producto_id=prod.id,
            fecha=f_lote,
            cantidad=cant,
            responsable_legajo=resp,
            version_receta_id=ver_prod_id,
        )
        for nom_ins, cant_ins in ins_lista:
            ins_db = insumos_map.get(nom_ins)
            if ins_db:
                lote_obj.insumos.append(InsumoLote(insumo=ins_db, cantidad=cant_ins))
        db.add(lote_obj)
    db.commit()

    ultimo_lote_pan = db.query(LoteProduccion).filter(LoteProduccion.producto_id == p_pan.id).order_by(LoteProduccion.fecha.desc()).first()
    chk_receta_completado = ChecklistReceta(
        fecha=hoy.date() - timedelta(days=1),
        activo=True,
        responsable_legajo=juan.legajo,
        id_producto=p_pan.id,
        receta_id=receta_pan.id,
        version_receta_id=version_pan.id,
        cantidad_objetivo=60.0,
        tiempo_maximo_dias=2,
        lote_produccion_id=ultimo_lote_pan.id if ultimo_lote_pan else None,
    )
    db.add(chk_receta_completado)
    db.flush()

    insumo_por_tipo = {}
    for ins_i in insumos_map.values():
        if ins_i.tipo_insumo_id and ins_i.tipo_insumo_id not in insumo_por_tipo:
            insumo_por_tipo[ins_i.tipo_insumo_id] = ins_i.id

    for orden_i, det_p in enumerate(detalles_pan, start=1):
        vals_reg = None
        if det_p.parametros_control_json:
            params_p = json.loads(det_p.parametros_control_json)
            vals_reg = json.dumps([
                {
                    "nombre_dato": p["nombre_dato"],
                    "unidad_medida": p["unidad_medida"],
                    "valor_registrado": str(round((p["umbral_minimo"] + p["umbral_maximo"]) / 2, 1)),
                    "umbral_minimo": p["umbral_minimo"],
                    "umbral_maximo": p["umbral_maximo"],
                    "cumple_umbral": True,
                }
                for p in params_p
            ])
        ins_usado_p = insumo_por_tipo.get(det_p.tipo_insumo_id)
        db.add(ChecklistRecetaItem(
            checklist_id=chk_receta_completado.id,
            orden=orden_i,
            receta_id=receta_pan.id,
            version_receta_id=version_pan.id,
            nombre_receta=receta_pan.nombre,
            detalle_id=det_p.id,
            etapa=det_p.etapa or "Preparación",
            nombre_etapa=det_p.nombre,
            descripcion_pasos=det_p.descripcion_pasos,
            ingrediente_id=ins_usado_p,
            tipo_insumo_id=det_p.tipo_insumo_id,
            lote_insumo_usado_id=ins_usado_p,
            cantidad=det_p.cantidad,
            unidad_medida_id=det_p.unidad_medida_id,
            parametros_control_json=det_p.parametros_control_json,
            valores_registrados_json=vals_reg,
            estado=EstadoEtapaRecetaItem.REALIZADO,
            responsable_legajo=juan.legajo,
            observaciones="Etapa ejecutada dentro de parámetros estándar.",
            fecha_hora_fin=hoy - timedelta(days=1, hours=2),
        ))

    chk_receta_pendiente = ChecklistReceta(
        fecha=hoy.date(),
        activo=True,
        responsable_legajo=marcos.legajo,
        id_producto=p_medialunas.id,
        receta_id=receta_medialunas.id,
        version_receta_id=version_medialunas.id,
        cantidad_objetivo=150.0,
        tiempo_maximo_dias=2,
    )
    db.add(chk_receta_pendiente)
    db.flush()

    for orden_m, det_m in enumerate(detalles_medialunas, start=1):
        es_hecho = orden_m <= 3
        ins_usado_m = insumo_por_tipo.get(det_m.tipo_insumo_id)
        db.add(ChecklistRecetaItem(
            checklist_id=chk_receta_pendiente.id,
            orden=orden_m,
            receta_id=receta_medialunas.id,
            version_receta_id=version_medialunas.id,
            nombre_receta=receta_medialunas.nombre,
            detalle_id=det_m.id,
            etapa=det_m.etapa or "Preparación",
            nombre_etapa=det_m.nombre,
            descripcion_pasos=det_m.descripcion_pasos,
            ingrediente_id=ins_usado_m,
            tipo_insumo_id=det_m.tipo_insumo_id,
            lote_insumo_usado_id=ins_usado_m if es_hecho else None,
            cantidad=det_m.cantidad,
            unidad_medida_id=det_m.unidad_medida_id,
            parametros_control_json=det_m.parametros_control_json,
            estado=EstadoEtapaRecetaItem.REALIZADO if es_hecho else EstadoEtapaRecetaItem.PENDIENTE,
            responsable_legajo=marcos.legajo if es_hecho else None,
            observaciones="Completado en turno mañana." if es_hecho else None,
            fecha_hora_fin=hoy - timedelta(hours=1) if es_hecho else None,
        ))
    db.commit()

    id_qr = str(uuid.uuid4())
    db.add(IndentificadorUnico(
        id_alfanumerico=id_qr,
        estado=True,
        urldelQR=f"http://localhost:5173/publico/{id_qr}",
        ver_grafico=True,
        verAcercaDeNosotros=True,
        verProductos=True,
        ver_dias_sin_incidentes=True,
        ver_total_lotes=True,
        ver_volumen_fabricado=True,
        ver_producto_mas_elaborado=True,
        ver_grafico_totales_productos=True,
        ver_grafico_red_arana=True,
    ))

    db.add(AcercaDeNosotros(
        id=1,
        descripcion="Somos una panificadora y elaboradora de alimentos artesanales comprometida con los más altos estándares de inocuidad alimentaria, trazabilidad de materias primas y buenas prácticas de manufactura (BPM).",
    ))
    db.commit()

    guardar_lista_rotulo(
        db=db,
        producto_id=p_pan.id,
        datos=rotulado_schemas.ListaIngredientesCreate(
            formato_aditivos=FormatoDeclaracionAditivos.INS_Y_NOMBRE,
            ajustado_manualmente=False,
            items=[
                rotulado_schemas.ItemIngredienteCreate(nombre="Harina 000", denominacion_rotulo="Harina de trigo enriquecida Ley 25630", porcentaje=60.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Agua Potable", denominacion_rotulo="Agua potable", porcentaje=34.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Levadura Fresca", denominacion_rotulo="Levadura biológica", porcentaje=3.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Aceite de Girasol", denominacion_rotulo="Aceite vegetal", porcentaje=1.8, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Sal Fina", denominacion_rotulo="Sal", porcentaje=1.2, es_aditivo=False),
            ],
        ),
        usuario=juan,
    )

    guardar_lista_rotulo(
        db=db,
        producto_id=p_medialunas.id,
        datos=rotulado_schemas.ListaIngredientesCreate(
            formato_aditivos=FormatoDeclaracionAditivos.INS_Y_NOMBRE,
            ajustado_manualmente=False,
            items=[
                rotulado_schemas.ItemIngredienteCreate(nombre="Harina 0000", denominacion_rotulo="Harina de trigo 0000", porcentaje=45.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Manteca", denominacion_rotulo="Manteca", porcentaje=22.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Leche Entera", denominacion_rotulo="Leche", porcentaje=18.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Azucar Comun", denominacion_rotulo="Azúcar", porcentaje=9.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Huevos", denominacion_rotulo="Huevo pasteurizado", porcentaje=4.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Levadura Fresca", denominacion_rotulo="Levadura", porcentaje=1.2, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Esencia de Vainilla", denominacion_rotulo="Aroma a vainilla", porcentaje=0.5, es_aditivo=True, funcion="Aromatizante", es_aromatizante=True),
                rotulado_schemas.ItemIngredienteCreate(nombre="Sal Fina", denominacion_rotulo="Sal", porcentaje=0.3, es_aditivo=False),
            ],
        ),
        usuario=marcos,
    )

    guardar_lista_rotulo(
        db=db,
        producto_id=p_baguette.id,
        datos=rotulado_schemas.ListaIngredientesCreate(
            formato_aditivos=FormatoDeclaracionAditivos.INS_Y_NOMBRE,
            ajustado_manualmente=False,
            items=[
                rotulado_schemas.ItemIngredienteCreate(nombre="Harina 000", denominacion_rotulo="Harina de trigo enriquecida Ley 25630", porcentaje=61.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Agua Potable", denominacion_rotulo="Agua potable", porcentaje=35.5, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Levadura Fresca", denominacion_rotulo="Levadura biológica", porcentaje=2.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Sal Fina", denominacion_rotulo="Sal", porcentaje=1.5, es_aditivo=False),
            ],
        ),
        usuario=carlos,
    )

    guardar_lista_rotulo(
        db=db,
        producto_id=p_lactal.id,
        datos=rotulado_schemas.ListaIngredientesCreate(
            formato_aditivos=FormatoDeclaracionAditivos.INS_Y_NOMBRE,
            ajustado_manualmente=False,
            items=[
                rotulado_schemas.ItemIngredienteCreate(nombre="Harina 0000", denominacion_rotulo="Harina de trigo 0000 enriquecida Ley 25630", porcentaje=56.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Agua Potable", denominacion_rotulo="Agua potable", porcentaje=24.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Leche Entera", denominacion_rotulo="Leche entera", porcentaje=10.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Manteca", denominacion_rotulo="Manteca", porcentaje=4.5, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Azucar Comun", denominacion_rotulo="Azúcar", porcentaje=3.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Levadura Fresca", denominacion_rotulo="Levadura", porcentaje=1.5, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Sal Fina", denominacion_rotulo="Sal", porcentaje=1.0, es_aditivo=False),
            ],
        ),
        usuario=juan,
    )

    guardar_lista_rotulo(
        db=db,
        producto_id=p_salvado.id,
        datos=rotulado_schemas.ListaIngredientesCreate(
            formato_aditivos=FormatoDeclaracionAditivos.INS_Y_NOMBRE,
            ajustado_manualmente=False,
            items=[
                rotulado_schemas.ItemIngredienteCreate(nombre="Harina Integral Fina", denominacion_rotulo="Harina integral de trigo", porcentaje=45.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Agua Potable", denominacion_rotulo="Agua potable", porcentaje=28.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Harina 000", denominacion_rotulo="Harina de trigo enriquecida Ley 25630", porcentaje=15.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Avena Arrollada Fina", denominacion_rotulo="Avena arrollada", porcentaje=5.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Semillas de Sesamo", denominacion_rotulo="Semillas de sésamo", porcentaje=2.5, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Semillas de Lino", denominacion_rotulo="Semillas de lino", porcentaje=2.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Levadura Fresca", denominacion_rotulo="Levadura", porcentaje=1.5, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Sal Fina", denominacion_rotulo="Sal", porcentaje=1.0, es_aditivo=False),
            ],
        ),
        usuario=juan,
    )

    guardar_lista_rotulo(
        db=db,
        producto_id=p_torta.id,
        datos=rotulado_schemas.ListaIngredientesCreate(
            formato_aditivos=FormatoDeclaracionAditivos.INS_Y_NOMBRE,
            ajustado_manualmente=False,
            items=[
                rotulado_schemas.ItemIngredienteCreate(nombre="Chocolate Cobertura Semiamargo", denominacion_rotulo="Chocolate semiamargo", porcentaje=26.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Harina 0000", denominacion_rotulo="Harina de trigo 0000", porcentaje=22.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Azucar Comun", denominacion_rotulo="Azúcar", porcentaje=18.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Huevos", denominacion_rotulo="Huevo", porcentaje=14.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Manteca", denominacion_rotulo="Manteca", porcentaje=12.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Cacao Amargo en Polvo", denominacion_rotulo="Cacao en polvo", porcentaje=6.0, es_aditivo=False),
                rotulado_schemas.ItemIngredienteCreate(nombre="Polvo de Hornear", denominacion_rotulo="Leudante químico (bicarbonato de sodio)", porcentaje=1.5, es_aditivo=True, funcion="Leudante químico", codigo_ins="INS 500ii"),
                rotulado_schemas.ItemIngredienteCreate(nombre="Esencia de Vainilla", denominacion_rotulo="Aromatizante vainilla", porcentaje=0.5, es_aditivo=True, funcion="Aromatizante", es_aromatizante=True),
            ],
        ),
        usuario=marcos,
    )

    receta_limonada = Receta(
        nombre="Limonada Artesanal",
        rendimiento_final=5.0,
        id_producto=p_limonada.id,
        operario_legajo=sofia.legajo,
        activo=True,
    )
    db.add(receta_limonada)
    db.flush()

    version_limonada = VersionReceta(
        receta_id=receta_limonada.id,
        version=1,
        rendimiento_final=5.0,
        archivado=False,
        es_vigente=True,
        creado_por_legajo=sofia.legajo,
        creado_por_usuario="Sofia Gomez",
    )
    db.add(version_limonada)
    db.flush()

    db.add_all([
        RecetaDetalle(
            nombre="Dilución de Agua Potable filtrada",
            version_receta_id=version_limonada.id,
            tipo_insumo_id=insumos_map["Agua Potable"].tipo_insumo_id,
            cantidad=9.0,
            unidad_medida="LITROS",
            es_aditivo=False,
            descripcion_pasos="Cargar agua potable filtrada en tanque de mezcla.",
            parametros_control_json=json.dumps([
                {"nombre_dato": "Temperatura agua", "unidad_medida": "°C", "condicion": "RANGO", "umbral_minimo": 4.0, "umbral_maximo": 12.0}
            ]),
        ),
        RecetaDetalle(
            nombre="Disolución de Azúcar Común",
            version_receta_id=version_limonada.id,
            tipo_insumo_id=insumos_map["Azucar Comun"].tipo_insumo_id,
            cantidad=1.1,
            unidad_medida="KILOGRAMOS",
            es_aditivo=False,
            descripcion_pasos="Disolver completamente el azúcar con agitación constante.",
        ),
        RecetaDetalle(
            nombre="Ajuste de acidez con Ácido cítrico",
            version_receta_id=version_limonada.id,
            tipo_insumo_id=tipos_dict["Ácido cítrico"],
            cantidad=100.0,
            unidad_medida="GRAMOS",
            es_aditivo=True,
            clase_funcional="Acidulante",
            numero_ins="330",
            descripcion_pasos="Agregar ácido cítrico y verificar pH final antes de embotellar.",
            parametros_control_json=json.dumps([
                {"nombre_dato": "pH final", "unidad_medida": "pH", "condicion": "RANGO", "umbral_minimo": 2.5, "umbral_maximo": 3.2}
            ]),
        ),
    ])
    db.commit()

    lote_budin_seed = LoteProduccion(
        codigo=f"L-{hoy.strftime('%Y%m%d')}-901",
        producto_id=p_budin.id,
        fecha=hoy.date() - timedelta(days=1),
        cantidad=6.0,
        responsable_legajo=sofia.legajo,
    )
    lote_limonada_seed = LoteProduccion(
        codigo=f"L-{hoy.strftime('%Y%m%d')}-902",
        producto_id=p_limonada.id,
        fecha=hoy.date(),
        cantidad=10.0,
        responsable_legajo=sofia.legajo,
    )
    db.add_all([lote_budin_seed, lote_limonada_seed])
    db.flush()

    db.add_all([
        InsumoLote(lote_id=lote_budin_seed.id, insumo_id=insumos_map["Harina 0000"].id, cantidad=0.84),
        InsumoLote(lote_id=lote_budin_seed.id, insumo_id=insumos_map["Azucar Comun"].id, cantidad=0.54),
        InsumoLote(lote_id=lote_budin_seed.id, insumo_id=insumos_map["Manteca"].id, cantidad=0.36),
        InsumoLote(lote_id=lote_budin_seed.id, insumo_id=insumos_map["Canela Molida"].id, cantidad=0.03),
        InsumoLote(lote_id=lote_limonada_seed.id, insumo_id=insumos_map["Agua Potable"].id, cantidad=18.0),
        InsumoLote(lote_id=lote_limonada_seed.id, insumo_id=insumos_map["Azucar Comun"].id, cantidad=2.2),
    ])
    db.commit()

    calcular_informacion_nutricional(db, p_limonada.id, receta_id=receta_limonada.id, usuario_actual="Sofia Gomez")

    from src.rotulado.services import sincronizar_rotulo_desde_receta
    sincronizar_rotulo_desde_receta(db, p_budin.id, usuario=marcos)
    sincronizar_rotulo_desde_receta(db, p_milanesa.id, usuario=marcos)
    sincronizar_rotulo_desde_receta(db, p_limonada.id, usuario=marcos)

    asegurar_rotulado_frontal(db)
    for prod_rotulo in [p_pan, p_medialunas, p_baguette, p_lactal, p_salvado, p_torta, p_budin, p_milanesa, p_limonada]:
        calcular_desde_nutricion_producto(db, prod_rotulo.id, usuario=marcos)
        obtener_o_crear_borrador(db, prod_rotulo.id)
        autocompletar_datos_borrador(db, prod_rotulo.id, usuario=marcos)

    from src.produccion.services import construir_snapshot_rotulado_lote
    cache_snapshots_prod = {}
    for lote_seed in db.query(LoteProduccion).all():
        if lote_seed.rotulado_snapshot_json:
            continue
        pid = lote_seed.producto_id
        if pid not in cache_snapshots_prod:
            raw_snap = construir_snapshot_rotulado_lote(db, pid, lote_seed.codigo, version_receta_id=lote_seed.version_receta_id)
            cache_snapshots_prod[pid] = json.loads(raw_snap) if raw_snap else None
        base_snap = cache_snapshots_prod.get(pid)
        if base_snap:
            snap_lote = dict(base_snap)
            snap_lote["codigo_lote"] = lote_seed.codigo
            snap_lote["fecha_snapshot"] = datetime.combine(lote_seed.fecha, datetime.min.time()).isoformat()
            if isinstance(snap_lote.get("rotulo"), dict):
                snap_lote["rotulo"] = {**snap_lote["rotulo"], "lote": lote_seed.codigo}
            lote_seed.rotulado_snapshot_json = json.dumps(snap_lote, ensure_ascii=False)
    db.commit()

    from src.insumos.migraciones import migrar_columnas_nutricionales_insumos
    migrar_columnas_nutricionales_insumos(db)

    auditorias = [
        Auditoria(
            tabla="personal",
            registro_id=juan.legajo,
            accion=AccionAuditoria.CREAR,
            campo=None,
            valor_previo=None,
            valor_posterior="Juan Perez (operador)",
            creado_el=hoy - timedelta(days=60),
        ),
        Auditoria(
            tabla="documentos",
            registro_id=doc_bpm.id,
            accion=AccionAuditoria.MODIFICAR,
            campo="version_vigente",
            valor_previo="1.0",
            valor_posterior="2.0",
            creado_el=hoy - timedelta(days=10),
        ),
        Auditoria(
            tabla="controles_ambientales",
            registro_id=1,
            accion=AccionAuditoria.CREAR,
            campo=None,
            valor_previo=None,
            valor_posterior="Control de Plagas registrado",
            creado_el=hoy - timedelta(days=10),
        ),
        Auditoria(
            tabla="incidentes",
            registro_id=11,
            accion=AccionAuditoria.MODIFICAR,
            campo="estado",
            valor_previo="PENDIENTE",
            valor_posterior="CERRADO",
            creado_el=hoy - timedelta(days=8),
        ),
    ]
    db.add_all(auditorias)
    db.commit()

    regenerar_snapshot_seguro(db)
    _obtener_o_crear_config_pdf(db)

    db.close()

    backend_dir = Path(__file__).resolve().parent.parent
    root_dir = backend_dir.parent

    db_paths_to_sync = [
        backend_dir / "db.sqlite3",
        backend_dir / "app.db",
        root_dir / "db.sqlite3",
        root_dir / "app.db",
    ]

    source_db = Path(engine.url.database).resolve()
    if source_db.exists():
        for target in db_paths_to_sync:
            if target.resolve() != source_db:
                shutil.copy2(source_db, target)
        print(f"Base de datos sincronizada desde {source_db} hacia todas las ubicaciones.")

    print("Base de datos regenerada exitosamente con datos consistentes y completos para todas las entidades.")

if __name__ == "__main__":
    main()
