from sqlalchemy.orm import Session
from app.inventario.models import InventarioItem
from app.inventario.schemas import InventarioItemCreate, InventarioItemUpdate


def create_item(db: Session, item: InventarioItemCreate) -> InventarioItem:
    data = item.dict()
    data.pop("uuid_sistema", None) # Extraemos el UUID para que SQLAlchemy no colapse
    
    db_item = InventarioItem(**data)
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item


def get_items(db: Session) -> list[InventarioItem]:
    return db.query(InventarioItem).all()


def get_items_by_lab(db: Session, laboratorio_id: int) -> list[InventarioItem]:
    return db.query(InventarioItem).filter(InventarioItem.laboratorio_id == laboratorio_id).all()


def get_item(db: Session, item_id: int) -> InventarioItem | None:
    return db.query(InventarioItem).filter(InventarioItem.id == item_id).first()


def update_item(db: Session, item_id: int, item: InventarioItemUpdate) -> InventarioItem | None:
    db_item = get_item(db, item_id)
    if not db_item:
        return None
        
    data = item.dict(exclude_unset=True)
    data.pop("uuid_sistema", None) # Extraemos el UUID
    
    for key, value in data.items():
        setattr(db_item, key, value)
    db.commit()
    db.refresh(db_item)
    return db_item


def delete_item(db: Session, item_id: int) -> bool:
    db_item = get_item(db, item_id)
    if not db_item:
        return False
    db.delete(db_item)
    db.commit()
    return True