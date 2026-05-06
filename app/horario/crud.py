from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.horario.models import Horario, RegistroHorario
from app.models import User

DIAS_VALIDOS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
MAX_HORAS_DIA = 4
HORA_MINIMA = datetime.strptime("07:00", "%H:%M")
HORA_MAXIMA = datetime.strptime("19:00", "%H:%M")


def _parse_hora(hora: str):
    try:
        return datetime.strptime(hora, "%H:%M")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Formato de hora inválido '{hora}', use HH:MM (ej: 08:00)")


def _horas_entre(hora_inicio: str, hora_fin: str) -> float:
    inicio = _parse_hora(hora_inicio)
    fin = _parse_hora(hora_fin)
    return (fin - inicio).seconds / 3600


def crear_horario(db: Session, usuario_id: int, laboratorio_id: int, dia: str, hora_inicio: str, hora_fin: str, current_user: User):
    # 1. Solo admin y colaboradores pueden asignar horarios
    if current_user.rol not in ["admin", "colaborador"]:
        raise HTTPException(status_code=403, detail="No tienes permisos para asignar horarios")

    # 2. Obtener al usuario objetivo
    usuario = db.query(User).filter(User.id == usuario_id).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # 3. No se asignan horarios a admins
    if usuario.rol == "admin":
        raise HTTPException(status_code=400, detail="No se puede asignar horario a un administrador")

    # 4. El usuario objetivo debe tener laboratorio asignado
    if not usuario.laboratorio_ids or not usuario.laboratorio_ids.strip():
        raise HTTPException(
            status_code=400,
            detail="El usuario no tiene laboratorio asignado. Asigna un laboratorio antes de crear un horario"
        )

    # 5. El laboratorio_id debe ser uno de los que ya tiene el usuario (no se cambia)
    labs_del_usuario = [int(lab.strip()) for lab in usuario.laboratorio_ids.split(",") if lab.strip()]
    if laboratorio_id not in labs_del_usuario:
        raise HTTPException(
            status_code=400,
            detail=f"El laboratorio con id '{laboratorio_id}' no está asignado al usuario. "
                   f"Laboratorios disponibles (ids): {labs_del_usuario}"
        )

    # 6. Si es colaborador, solo puede asignar horarios dentro de sus propios laboratorios
    if current_user.rol == "colaborador":
        if not current_user.laboratorio_ids:
            raise HTTPException(status_code=403, detail="No tienes laboratorio asignado")
        labs_del_colaborador = [int(lab.strip()) for lab in current_user.laboratorio_ids.split(",") if lab.strip()]
        if laboratorio_id not in labs_del_colaborador:
            raise HTTPException(
                status_code=403,
                detail="Como colaborador solo puedes asignar horarios en tu propio laboratorio"
            )

    # 7. Validar día (solo lunes a viernes)
    if dia not in DIAS_VALIDOS:
        raise HTTPException(
            status_code=400,
            detail=f"Día inválido '{dia}'. Solo se permiten: {', '.join(DIAS_VALIDOS)}"
        )

    # 8. Validar horas y que la duración no sea mayor a 4 horas
    inicio = _parse_hora(hora_inicio)
    fin = _parse_hora(hora_fin)
    if fin <= inicio:
        raise HTTPException(status_code=400, detail="La hora de fin debe ser mayor que la hora de inicio")

    # 8b. Validar rango permitido: 07:00 - 19:00
    if inicio < HORA_MINIMA or fin > HORA_MAXIMA:
        raise HTTPException(
            status_code=400,
            detail="Los horarios solo pueden asignarse entre 07:00 y 19:00"
        )

    horas_nuevo_bloque = _horas_entre(hora_inicio, hora_fin)
    if horas_nuevo_bloque > MAX_HORAS_DIA:
        raise HTTPException(
            status_code=400,
            detail=f"Un horario no puede tener más de {MAX_HORAS_DIA} horas al día"
        )

    # 9. Verificar que el total de horas del usuario ese día no supere 4
    horarios_del_dia = db.query(Horario).filter(
        Horario.usuario_id == usuario_id,
        Horario.dia == dia
    ).all()

    horas_ya_asignadas = sum(_horas_entre(h.hora_inicio, h.hora_fin) for h in horarios_del_dia)
    if horas_ya_asignadas + horas_nuevo_bloque > MAX_HORAS_DIA:
        raise HTTPException(
            status_code=400,
            detail=f"El usuario ya tiene {horas_ya_asignadas:.1f}h asignadas el {dia}. "
                   f"No puede superar {MAX_HORAS_DIA}h en total ese día"
        )

    # 10. Verificar que no haya solapamiento con otros horarios del mismo usuario ese día
    nuevo_inicio = _parse_hora(hora_inicio)
    nuevo_fin = _parse_hora(hora_fin)
    for h in horarios_del_dia:
        h_inicio = _parse_hora(h.hora_inicio)
        h_fin = _parse_hora(h.hora_fin)
        if nuevo_inicio < h_fin and nuevo_fin > h_inicio:
            raise HTTPException(
                status_code=400,
                detail=f"El horario interfiere con uno ya existente: "
                       f"{h.hora_inicio} - {h.hora_fin} en laboratorio '{h.laboratorio_id}' el {h.dia}"
            )

    # Todo válido, crear el horario
    nuevo_horario = Horario(
        usuario_id=usuario_id,
        laboratorio_id=laboratorio_id,
        dia=dia,
        hora_inicio=hora_inicio,
        hora_fin=hora_fin
    )
    db.add(nuevo_horario)
    db.commit()
    db.refresh(nuevo_horario)
    return nuevo_horario


def modificar_horario(db: Session, horario_id: int, laboratorio_id: int, dia: str, hora_inicio: str, hora_fin: str, current_user: User):
    # 1. Solo admin y colaboradores pueden modificar horarios
    if current_user.rol not in ["admin", "colaborador"]:
        raise HTTPException(status_code=403, detail="No tienes permisos para modificar horarios")

    # 2. Obtener el horario a modificar
    horario = db.query(Horario).filter(Horario.id == horario_id).first()
    if not horario:
        raise HTTPException(status_code=404, detail="Horario no encontrado")

    # 3. Obtener al usuario del horario
    usuario = db.query(User).filter(User.id == horario.usuario_id).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario del horario no encontrado")

    # 4. El laboratorio_id nuevo debe ser uno de los ya asignados al usuario
    labs_del_usuario = [int(lab.strip()) for lab in usuario.laboratorio_ids.split(",") if lab.strip()]
    if laboratorio_id not in labs_del_usuario:
        raise HTTPException(
            status_code=400,
            detail=f"El laboratorio con id '{laboratorio_id}' no está asignado al usuario. "
                   f"Laboratorios disponibles (ids): {labs_del_usuario}"
        )

    # 5. Si es colaborador, solo puede modificar horarios dentro de sus propios laboratorios
    if current_user.rol == "colaborador":
        if not current_user.laboratorio_ids:
            raise HTTPException(status_code=403, detail="No tienes laboratorio asignado")
        labs_del_colaborador = [int(lab.strip()) for lab in current_user.laboratorio_ids.split(",") if lab.strip()]
        if laboratorio_id not in labs_del_colaborador:
            raise HTTPException(
                status_code=403,
                detail="Como colaborador solo puedes modificar horarios en tu propio laboratorio"
            )

    # 6. Validar día (solo lunes a viernes)
    if dia not in DIAS_VALIDOS:
        raise HTTPException(
            status_code=400,
            detail=f"Día inválido '{dia}'. Solo se permiten: {', '.join(DIAS_VALIDOS)}"
        )

    # 7. Validar horas
    inicio = _parse_hora(hora_inicio)
    fin = _parse_hora(hora_fin)
    if fin <= inicio:
        raise HTTPException(status_code=400, detail="La hora de fin debe ser mayor que la hora de inicio")

    # 7b. Validar rango permitido: 07:00 - 19:00
    if inicio < HORA_MINIMA or fin > HORA_MAXIMA:
        raise HTTPException(
            status_code=400,
            detail="Los horarios solo pueden asignarse entre 07:00 y 19:00"
        )

    horas_nuevo_bloque = _horas_entre(hora_inicio, hora_fin)
    if horas_nuevo_bloque > MAX_HORAS_DIA:
        raise HTTPException(
            status_code=400,
            detail=f"Un horario no puede tener más de {MAX_HORAS_DIA} horas al día"
        )

    # 8. Verificar total de horas ese día (excluyendo el horario actual que se va a modificar)
    horarios_del_dia = db.query(Horario).filter(
        Horario.usuario_id == horario.usuario_id,
        Horario.dia == dia,
        Horario.id != horario_id
    ).all()

    horas_ya_asignadas = sum(_horas_entre(h.hora_inicio, h.hora_fin) for h in horarios_del_dia)
    if horas_ya_asignadas + horas_nuevo_bloque > MAX_HORAS_DIA:
        raise HTTPException(
            status_code=400,
            detail=f"El usuario ya tiene {horas_ya_asignadas:.1f}h asignadas el {dia}. "
                   f"No puede superar {MAX_HORAS_DIA}h en total ese día"
        )

    # 9. Verificar que no haya solapamiento (excluyendo el horario actual)
    nuevo_inicio = _parse_hora(hora_inicio)
    nuevo_fin = _parse_hora(hora_fin)
    for h in horarios_del_dia:
        h_inicio = _parse_hora(h.hora_inicio)
        h_fin = _parse_hora(h.hora_fin)
        if nuevo_inicio < h_fin and nuevo_fin > h_inicio:
            raise HTTPException(
                status_code=400,
                detail=f"El horario interfiere con uno ya existente: "
                       f"{h.hora_inicio} - {h.hora_fin} en laboratorio '{h.laboratorio_id}' el {h.dia}"
            )

    # Todo válido, aplicar cambios
    horario.laboratorio_id = laboratorio_id
    horario.dia = dia
    horario.hora_inicio = hora_inicio
    horario.hora_fin = hora_fin
    db.commit()
    db.refresh(horario)
    return horario


def eliminar_horario(db: Session, horario_id: int, current_user: User):
    # Solo admin y colaboradores pueden eliminar
    if current_user.rol not in ["admin", "colaborador"]:
        raise HTTPException(status_code=403, detail="No tienes permisos para eliminar horarios")
    horario = db.query(Horario).filter(Horario.id == horario_id).first()
    if not horario:
        raise HTTPException(status_code=404, detail=f"Horario con id {horario_id} no encontrado")
    # Colaborador solo puede eliminar horarios de sus laboratorios
    if current_user.rol == "colaborador":
        if not current_user.laboratorio_ids:
            raise HTTPException(status_code=403, detail="No tienes laboratorio asignado")
        labs = [int(l.strip()) for l in current_user.laboratorio_ids.split(",") if l.strip()]
        if horario.laboratorio_id not in labs:
            raise HTTPException(status_code=403, detail=f"No tienes acceso para eliminar el horario {horario_id} (laboratorio {horario.laboratorio_id})")
    db.delete(horario)
    db.commit()
    return {
        "message": f"Horario eliminado correctamente",
        "horario_id": horario_id,
        "usuario_id": horario.usuario_id,
        "laboratorio_id": horario.laboratorio_id,
        "dia": horario.dia,
        "hora_inicio": horario.hora_inicio,
        "hora_fin": horario.hora_fin
    }


def obtener_horarios(db: Session, usuario_id: int = None, laboratorio_id: int = None, dia: str = None):
    """Retorna horarios filtrando opcionalmente por usuario, laboratorio y/o día."""
    query = db.query(Horario)
    if usuario_id is not None:
        query = query.filter(Horario.usuario_id == usuario_id)
    if laboratorio_id is not None:
        query = query.filter(Horario.laboratorio_id == laboratorio_id)
    if dia is not None:
        query = query.filter(Horario.dia == dia)
    return query.order_by(Horario.usuario_id, Horario.dia, Horario.hora_inicio).all()


def obtener_horario_por_id(db: Session, horario_id: int):
    horario = db.query(Horario).filter(Horario.id == horario_id).first()
    if not horario:
        raise HTTPException(status_code=404, detail="Horario no encontrado")
    return horario


# ──────────────────────────────────────────────────────────────────────────────
# ENTRADA / SALIDA
# ──────────────────────────────────────────────────────────────────────────────

DIAS_SEMANA = {0: "Lunes", 1: "Martes", 2: "Miércoles", 3: "Jueves", 4: "Viernes", 5: "Sábado", 6: "Domingo"}
MINUTOS_TOLERANCIA = 10


def _get_dia_actual() -> str:
    return DIAS_SEMANA[datetime.now().weekday()]


def _hora_str_a_dt_hoy(hora_str: str) -> datetime:
    """Convierte 'HH:MM' a datetime de hoy con esa hora. Maneja 24h y 12h (AM/PM)."""
    hora_str = hora_str.strip()
    for fmt in ["%H:%M", "%I:%M %p", "%I:%M%p", "%I:%M:%S %p"]:
        try:
            t = datetime.strptime(hora_str.upper(), fmt)
            now = datetime.now()
            return now.replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)
        except ValueError:
            continue
    raise HTTPException(status_code=400, detail=f"Formato de hora no reconocido: '{hora_str}'")


def _auto_completar_registros(db: Session, laboratorio_id: int):
    """
    Revisa todos los horarios del día en este laboratorio:
    - Si hora_inicio ya pasó y no hay ningún registro → crea entrada + salida automáticas con 'Nunca se registró entrada'.
    - Si hay entrada pero no salida y hora_fin ya pasó → crea salida automática con 'El usuario no registró salida'.
    """
    ahora = datetime.now()
    dia_hoy = _get_dia_actual()
    fecha_hoy = ahora.strftime("%Y-%m-%d")

    if dia_hoy not in DIAS_VALIDOS:
        return

    horarios_hoy = db.query(Horario).filter(
        Horario.dia == dia_hoy,
        Horario.laboratorio_id == laboratorio_id
    ).all()

    for h in horarios_hoy:
        hora_inicio_dt = _hora_str_a_dt_hoy(h.hora_inicio)
        hora_fin_dt = _hora_str_a_dt_hoy(h.hora_fin)

        entrada = db.query(RegistroHorario).filter(
            RegistroHorario.horario_id == h.id,
            RegistroHorario.fecha == fecha_hoy,
            RegistroHorario.tipo == "entrada"
        ).first()

        usuario = db.query(User).filter(User.id == h.usuario_id).first()
        matricula = usuario.matricula if usuario and usuario.matricula else "N/A"

        # Sin ningún registro y la hora de inicio ya pasó
        if not entrada and ahora > hora_inicio_dt:
            entrada = RegistroHorario(
                horario_id=h.id,
                usuario_id=h.usuario_id,
                matricula=matricula,
                tipo="entrada",
                descripcion="Nunca se registró entrada (generado automáticamente)",
                status="disable",
                fecha=fecha_hoy
            )
            db.add(entrada)
            db.commit()
            db.refresh(entrada)

        # Hay entrada pero no salida y hora_fin ya pasó
        if entrada and ahora > hora_fin_dt:
            salida_existente = db.query(RegistroHorario).filter(
                RegistroHorario.horario_id == h.id,
                RegistroHorario.fecha == fecha_hoy,
                RegistroHorario.tipo == "salida"
            ).first()
            if not salida_existente:
                db.add(RegistroHorario(
                    horario_id=h.id,
                    usuario_id=h.usuario_id,
                    matricula=matricula,
                    tipo="salida",
                    descripcion="El usuario no registró salida (generado automáticamente)",
                    status="disable",
                    fecha=fecha_hoy
                ))
                db.commit()


def registrar_entrada(db: Session, matricula: str, laboratorio_id: int):
    # Primero auto-completar pendientes del día
    _auto_completar_registros(db, laboratorio_id)

    ahora = datetime.now()
    dia_hoy = _get_dia_actual()
    fecha_hoy = ahora.strftime("%Y-%m-%d")

    if dia_hoy not in DIAS_VALIDOS:
        raise HTTPException(status_code=400, detail="No hay horarios activos hoy (fin de semana)")

    # Buscar usuario por matrícula
    usuario = db.query(User).filter(User.matricula == matricula).first()
    if not usuario:
        raise HTTPException(status_code=404, detail=f"No se encontró usuario con matrícula '{matricula}'")

    if usuario.rol == "admin":
        raise HTTPException(status_code=400, detail="Los administradores no tienen horarios asignados")

    # Buscar su horario de hoy en este laboratorio
    horario = db.query(Horario).filter(
        Horario.usuario_id == usuario.id,
        Horario.dia == dia_hoy,
        Horario.laboratorio_id == laboratorio_id
    ).first()

    if not horario:
        raise HTTPException(
            status_code=404,
            detail=f"El usuario con matrícula '{matricula}' no tiene horario asignado para hoy ({dia_hoy}) en este laboratorio"
        )

    hora_inicio_dt = _hora_str_a_dt_hoy(horario.hora_inicio)
    ventana_apertura = hora_inicio_dt - timedelta(minutes=MINUTOS_TOLERANCIA)

    # No puede registrar más de 10 min antes
    if ahora < ventana_apertura:
        minutos_faltantes = int((ventana_apertura - ahora).seconds / 60)
        raise HTTPException(
            status_code=400,
            detail=f"Aún es muy temprano para registrar entrada. "
                   f"Tu horario inicia a las {horario.hora_inicio}. "
                   f"Puedes registrarte a partir de las {ventana_apertura.strftime('%H:%M')} "
                   f"(faltan {minutos_faltantes} minuto(s))"
        )

    # Verificar que no haya entrada ya registrada hoy
    entrada_existente = db.query(RegistroHorario).filter(
        RegistroHorario.horario_id == horario.id,
        RegistroHorario.fecha == fecha_hoy,
        RegistroHorario.tipo == "entrada"
    ).first()

    if entrada_existente:
        hora_reg = entrada_existente.hora_registro.strftime("%H:%M") if entrada_existente.hora_registro else "hora desconocida"
        raise HTTPException(
            status_code=400,
            detail=f"Ya existe una entrada registrada hoy para este horario (registrada a las {hora_reg})"
        )

    # Determinar descripción
    if ahora <= hora_inicio_dt:
        descripcion = f"Entrada registrada a tiempo ({ahora.strftime('%H:%M')})"
    else:
        minutos_tarde = int((ahora - hora_inicio_dt).seconds / 60)
        descripcion = f"Entró tarde — {minutos_tarde} minuto(s) después de su hora de entrada ({horario.hora_inicio})"

    nuevo = RegistroHorario(
        horario_id=horario.id,
        usuario_id=usuario.id,
        matricula=matricula,
        tipo="entrada",
        descripcion=descripcion,
        status="enable",
        fecha=fecha_hoy
    )
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


def registrar_salida(db: Session, matricula: str, laboratorio_id: int):
    ahora = datetime.now()
    dia_hoy = _get_dia_actual()
    fecha_hoy = ahora.strftime("%Y-%m-%d")

    if dia_hoy not in DIAS_VALIDOS:
        raise HTTPException(status_code=400, detail="No hay horarios activos hoy (fin de semana)")

    # Buscar usuario por matrícula
    usuario = db.query(User).filter(User.matricula == matricula).first()
    if not usuario:
        raise HTTPException(status_code=404, detail=f"No se encontró usuario con matrícula '{matricula}'")

    # Buscar su horario de hoy en este laboratorio
    horario = db.query(Horario).filter(
        Horario.usuario_id == usuario.id,
        Horario.dia == dia_hoy,
        Horario.laboratorio_id == laboratorio_id
    ).first()

    if not horario:
        raise HTTPException(
            status_code=404,
            detail=f"El usuario con matrícula '{matricula}' no tiene horario asignado para hoy ({dia_hoy}) en este laboratorio"
        )

    hora_fin_dt = _hora_str_a_dt_hoy(horario.hora_fin)
    ventana_salida = hora_fin_dt - timedelta(minutes=MINUTOS_TOLERANCIA)

    # No puede salir con más de 10 min de anticipación
    if ahora < ventana_salida:
        minutos_faltantes = int((ventana_salida - ahora).seconds / 60)
        raise HTTPException(
            status_code=400,
            detail=f"Aún no puedes registrar tu salida. "
                   f"Tu horario termina a las {horario.hora_fin}. "
                   f"Puedes registrar salida a partir de las {ventana_salida.strftime('%H:%M')} "
                   f"(faltan {minutos_faltantes} minuto(s))"
        )

    # Debe existir una entrada previa
    entrada = db.query(RegistroHorario).filter(
        RegistroHorario.horario_id == horario.id,
        RegistroHorario.fecha == fecha_hoy,
        RegistroHorario.tipo == "entrada"
    ).first()

    if not entrada:
        raise HTTPException(
            status_code=400,
            detail="No se encontró registro de entrada para hoy. Debes registrar entrada antes de salida."
        )

    # Verificar que no haya salida ya registrada
    salida_existente = db.query(RegistroHorario).filter(
        RegistroHorario.horario_id == horario.id,
        RegistroHorario.fecha == fecha_hoy,
        RegistroHorario.tipo == "salida"
    ).first()

    if salida_existente:
        raise HTTPException(status_code=400, detail="Ya existe una salida registrada hoy para este horario")

    # Determinar descripción
    if ahora <= hora_fin_dt:
        descripcion = f"Salida registrada a tiempo ({ahora.strftime('%H:%M')})"
    else:
        minutos_tarde = int((ahora - hora_fin_dt).seconds / 60)
        descripcion = f"Registró salida tarde — {minutos_tarde} minuto(s) después de su hora de salida ({horario.hora_fin})"

    nuevo = RegistroHorario(
        horario_id=horario.id,
        usuario_id=usuario.id,
        matricula=matricula,
        tipo="salida",
        descripcion=descripcion,
        status="disable",
        fecha=fecha_hoy
    )
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)

    # Auto-completar otros pendientes
    _auto_completar_registros(db, laboratorio_id)

    return nuevo


def obtener_registros(db: Session, laboratorio_id: int = None, usuario_id: int = None, fecha: str = None):
    """Lista registros de entrada/salida con filtros opcionales."""
    query = db.query(RegistroHorario)
    if usuario_id:
        query = query.filter(RegistroHorario.usuario_id == usuario_id)
    if fecha:
        query = query.filter(RegistroHorario.fecha == fecha)
    if laboratorio_id:
        # Filtrar a través del horario
        ids_horario = [h.id for h in db.query(Horario).filter(Horario.laboratorio_id == laboratorio_id).all()]
        query = query.filter(RegistroHorario.horario_id.in_(ids_horario))
    return query.order_by(RegistroHorario.fecha.desc(), RegistroHorario.hora_registro.desc()).all()