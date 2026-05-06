from sqlalchemy.orm import Session
from app.gestion import models, schemas
import json

def create_laboratorio(db: Session, laboratorio: schemas.LaboratorioCreate):
    # Validar unicidad usando los datos reales enviados por el frontend
    existe = db.query(models.Laboratorio).filter(
        (models.Laboratorio.uuid_sistema == laboratorio.uuid_sistema) |
        (models.Laboratorio.numero_serie == laboratorio.numero_serie)
    ).first()

    if existe:
        raise ValueError("Es la misma computadora: ya existe un laboratorio registrado con este UUID o número de serie")

    inventario_str = None
    if laboratorio.datos_inventario:
        inventario_str = json.dumps(laboratorio.datos_inventario, ensure_ascii=False)

    # Crear el registro del laboratorio
    db_lab = models.Laboratorio(
        nombre=laboratorio.nombre,
        descripcion=laboratorio.descripcion,
        uuid_sistema=laboratorio.uuid_sistema,
        numero_serie=laboratorio.numero_serie,
        nombre_equipo=laboratorio.nombre_equipo,
        fabricante=laboratorio.fabricante,
        modelo=laboratorio.modelo,
        datos_inventario=inventario_str
    )
    db.add(db_lab)
    db.commit()
    db.refresh(db_lab)

    # Crear automáticamente el ítem de inventario para la PC principal
    from app.inventario.models import InventarioItem
    
    hw = laboratorio.datos_inventario.get('hardware', {}) if laboratorio.datos_inventario else {}
    so = laboratorio.datos_inventario.get('sistema_operativo', {}) if laboratorio.datos_inventario else {}
    
    ram_val = hw.get('memoria_ram')
    discos = hw.get('discos', [])
    disco_val = " | ".join([f"{d.get('unidad','')} {d.get('tamaño_total_gb','')}GB" for d in discos]) if discos else None
    os_val = f"{so.get('nombre', '')} {so.get('version', '')}".strip() or None
    
    item_principal = InventarioItem(
        maquina_numero=1,
        laboratorio_id=db_lab.id,
        ram=ram_val,
        disco_duro=disco_val,
        sistema_operativo=os_val
    )
    db.add(item_principal)
    db.commit()

    return db_lab

def get_laboratorios(db: Session):
    return db.query(models.Laboratorio).all()

def get_laboratorio(db: Session, laboratorio_id: int):
    return db.query(models.Laboratorio).filter(models.Laboratorio.id == laboratorio_id).first()

def update_laboratorio(db: Session, laboratorio_id: int, laboratorio: schemas.LaboratorioCreate):
    db_lab = get_laboratorio(db, laboratorio_id)
    if db_lab:
        if laboratorio.nombre:
            db_lab.nombre = laboratorio.nombre
        db_lab.descripcion = laboratorio.descripcion
        db.commit()
        db.refresh(db_lab)
    return db_lab

def delete_laboratorio(db: Session, laboratorio_id: int):
    db_lab = get_laboratorio(db, laboratorio_id)
    if db_lab:
        from app.inventario.models import InventarioItem

        # 1. Eliminar solo la PC principal (maquina_numero=1) del inventario
        db.query(InventarioItem).filter(
            InventarioItem.laboratorio_id == laboratorio_id,
            InventarioItem.maquina_numero == 1
        ).delete()

        # 2. Las demás computadoras del lab quedan con laboratorio_id = NULL
        db.query(InventarioItem).filter(
            InventarioItem.laboratorio_id == laboratorio_id
        ).update({InventarioItem.laboratorio_id: None})

        # 3. Eliminar el id del laboratorio de todos los usuarios
        from app.models import User
        usuarios = db.query(User).all()
        for usuario in usuarios:
            if usuario.laboratorio_ids:
                ids = [int(x) for x in usuario.laboratorio_ids.split(",") if x]
                if laboratorio_id in ids:
                    ids = [i for i in ids if i != laboratorio_id]
                    usuario.laboratorio_ids = ",".join(str(i) for i in ids) if ids else None
        
        db.delete(db_lab)
        db.commit()
    return db_lab