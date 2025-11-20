from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.http import JsonResponse
from django.db.models import Q
from datetime import datetime, timedelta
from .models import Sala, Reserva

def actualizar_estado_salas():
    """Función para actualizar el estado de todas las salas automáticamente"""
    print("=== 🔄 ACTUALIZANDO ESTADO DE SALAS ===")
    
    try:
        salas = Sala.objects.filter(habilitada=True)
        ahora = timezone.now()
        
        print(f"🕐 Hora actual del sistema: {ahora}")
        
        for sala in salas:
            # Verificar si hay reservas activas EN ESTE MOMENTO o en el futuro cercano
            reservas_activas = Reserva.objects.filter(
                sala=sala,
                estado='activa',
                fecha_hora_inicio__lte=ahora + timedelta(hours=1),  # Incluir próximas 1 hora
                fecha_hora_termino__gte=ahora
            )
            
            print(f"🔍 Sala {sala.nombre}: {reservas_activas.count()} reservas activas/próximas")
            
            for r in reservas_activas:
                print(f"   - Reserva {r.id}: {r.fecha_hora_inicio} a {r.fecha_hora_termino}")
            
            if reservas_activas.exists():
                # HAY reservas activas o próximas - la sala debe estar RESERVADA
                if sala.estado != 'reservada':
                    print(f"🟡 Cambiando {sala.nombre} a RESERVADA")
                    sala.estado = 'reservada'
                    sala.save()
            else:
                # NO hay reservas activas - la sala debe estar DISPONIBLE
                if sala.estado != 'disponible':
                    print(f"🟡 Cambiando {sala.nombre} a DISPONIBLE")
                    sala.estado = 'disponible'
                    sala.save()
                    
    except Exception as e:
        print(f"🔴 ERROR al actualizar salas: {e}")
        import traceback
        traceback.print_exc()

def pagina_principal(request):
    print("=== 🟡 CARGANDO PÁGINA PRINCIPAL ===")
    
    # ACTUALIZAR ESTADO DE SALAS ANTES DE MOSTRAR
    actualizar_estado_salas()
    
    try:
        salas = Sala.objects.filter(habilitada=True)
        print(f"🟡 Mostrando {salas.count()} salas:")
        
        for sala in salas:
            # Mostrar también las reservas activas para debug
            reservas = Reserva.objects.filter(
                sala=sala, 
                estado='activa'
            )
            print(f"🟡 - {sala.nombre}: {sala.estado} | Reservas activas: {reservas.count()}")
            
    except Exception as e:
        print(f"🔴 ERROR en página principal: {e}")
        salas = []
    
    return render(request, 'principal.html', {'salas': salas})

def crear_reserva(request, sala_id):
    print(f"=== 🟡 CARGANDO FORMULARIO DE RESERVA PARA SALA {sala_id} ===")
    
    try:
        sala = Sala.objects.get(id=sala_id, habilitada=True)
        print(f"🟡 Sala encontrada: {sala.nombre} - Estado actual: {sala.estado}")
    except Sala.DoesNotExist:
        print(f"🔴 Sala {sala_id} no encontrada")
        return render(request, 'error.html', {'mensaje': 'Sala no encontrada'})
    
    if request.method == 'POST':
        print("=== 🔴 FORMULARIO ENVIADO ===")
        print(f"🔴 Datos POST: {dict(request.POST)}")
        
        rut = request.POST.get('rut')
        tipo_reserva = request.POST.get('tipo_reserva', 'inmediata')
        
        if not rut:
            print("🔴 Error: RUT vacío")
            return render(request, 'crear_reserva.html', {
                'sala': sala,
                'error': 'Debe ingresar un RUT válido.'
            })
        
        # LIMPIAR EL RUT
        rut_limpio = rut.replace('.', '').replace('-', '').replace(' ', '').strip()
        print(f"🔴 RUT original: {rut} -> RUT limpio: {rut_limpio}")
        
        try:
            if tipo_reserva == 'inmediata':
                print("🔴 Creando RESERVA INMEDIATA")
                fecha_hora_inicio = timezone.now()
                fecha_hora_termino = fecha_hora_inicio + timedelta(hours=2)
                
                # Para reserva inmediata, MARCAR SALA COMO RESERVADA INMEDIATAMENTE
                sala.estado = 'reservada'
                sala.save()
                print(f"🟡 Sala {sala.nombre} marcada como RESERVADA (inmediata)")
                
            else:
                # RESERVA PROGRAMADA
                fecha_str = request.POST.get('fecha_reserva')
                hora_str = request.POST.get('hora_inicio')
                
                print(f"🔴 Fecha: {fecha_str}, Hora: {hora_str}")
                
                if not fecha_str or not hora_str:
                    print("🔴 Error: Faltan fecha u hora")
                    return render(request, 'crear_reserva.html', {
                        'sala': sala,
                        'error': 'Para reserva programada debe seleccionar fecha y hora.'
                    })
                
                # Combinar fecha y hora
                try:
                    fecha_hora_inicio = datetime.strptime(f"{fecha_str} {hora_str}", "%Y-%m-%d %H:%M")
                    fecha_hora_inicio = timezone.make_aware(fecha_hora_inicio)
                    fecha_hora_termino = fecha_hora_inicio + timedelta(hours=2)
                except ValueError as e:
                    print(f"🔴 Error en formato fecha/hora: {e}")
                    return render(request, 'crear_reserva.html', {
                        'sala': sala,
                        'error': 'Formato de fecha/hora inválido.'
                    })
                
                # Para reserva programada, marcar como reservada si es dentro de las próximas 2 horas
                ahora = timezone.now()
                if fecha_hora_inicio <= ahora + timedelta(hours=2):
                    sala.estado = 'reservada'
                    sala.save()
                    print(f"🟡 Sala {sala.nombre} marcada como RESERVADA (programada próxima)")
            
            print(f"🔴 Datos de la reserva:")
            print(f"🔴 - RUT: {rut_limpio}")
            print(f"🔴 - Sala: {sala.nombre} (ID: {sala.id})")
            print(f"🔴 - Inicio: {fecha_hora_inicio}")
            print(f"🔴 - Término: {fecha_hora_termino}")
            print(f"🔴 - Tipo: {tipo_reserva}")
            
            # CREAR LA RESERVA
            print("🔴 Intentando guardar reserva en BD...")
            reserva = Reserva(
                rut_reservante=rut_limpio,
                sala=sala,
                fecha_hora_inicio=fecha_hora_inicio,
                fecha_hora_termino=fecha_hora_termino,
                estado='activa'
            )
            reserva.save()
            
            print("🟢 ¡RESERVA GUARDADA EN BD EXITOSAMENTE!")
            print(f"🟢 ID de reserva: {reserva.id}")
            print(f"🟢 RUT guardado: {reserva.rut_reservante}")
            print(f"🟢 Sala: {reserva.sala.nombre}")
            print(f"🟢 Estado: {reserva.estado}")
            print(f"🟢 Inicio: {reserva.fecha_hora_inicio}")
            print(f"🟢 Término: {reserva.fecha_hora_termino}")
            
            # ACTUALIZAR ESTADO DE SALAS DESPUÉS DE CREAR RESERVA
            actualizar_estado_salas()
            
            # REDIRIGIR
            print("🟢 Redirigiendo a página principal...")
            return redirect('pagina_principal')
            
        except Exception as e:
            print(f"🔴 ERROR GRAVE al crear reserva: {str(e)}")
            import traceback
            traceback.print_exc()
            return render(request, 'crear_reserva.html', {
                'sala': sala,
                'error': f'Error interno del sistema.'
            })
    
    return render(request, 'crear_reserva.html', {'sala': sala})

def mis_reservas(request):
    if request.method == 'POST':
        rut = request.POST.get('rut')
        if rut:
            # LIMPIAR EL RUT
            rut_limpio = rut.replace('.', '').replace('-', '').replace(' ', '').strip()
            
            print(f"=== 🔴 BUSCANDO RESERVAS PARA RUT: {rut_limpio} ===")
            
            # Buscar TODAS las reservas activas (no importa la fecha)
            reservas = Reserva.objects.filter(
                rut_reservante=rut_limpio,
                estado='activa'
            ).order_by('-fecha_hora_inicio')
            
            print(f"🔴 Reservas encontradas para {rut_limpio}: {reservas.count()}")
            
            for r in reservas:
                # Verificar si está activa ahora mismo
                ahora = timezone.now()
                esta_activa_ahora = (r.fecha_hora_inicio <= ahora <= r.fecha_hora_termino)
                estado_tiempo = "🟢 ACTIVA AHORA" if esta_activa_ahora else "🟡 PROGRAMADA"
                
                print(f"🔴 - {r.id}: {r.sala.nombre} | {r.fecha_hora_inicio} | {estado_tiempo}")
            
            return render(request, 'mis_reservas.html', {
                'reservas': reservas, 
                'rut_buscado': rut,
                'fecha_consulta': timezone.now()
            })
    
    return render(request, 'mis_reservas.html')

def debug_reservas(request):
    print("=== 🟡 DEBUG: CONSULTANDO BASE DE DATOS ===")
    
    # ACTUALIZAR ESTADO DE SALAS PRIMERO
    actualizar_estado_salas()
    
    try:
        # Contar reservas
        total = Reserva.objects.count()
        activas = Reserva.objects.filter(estado='activa').count()
        
        print(f"🟡 Total de reservas en BD: {total}")
        print(f"🟡 Reservas activas: {activas}")
        
        # Mostrar todas las reservas
        todas_reservas = Reserva.objects.all().order_by('-id')
        
        print("🟡 LISTA DE RESERVAS:")
        for r in todas_reservas:
            # Verificar si la reserva está activa AHORA MISMO
            ahora = timezone.now()
            esta_activa_ahora = (r.fecha_hora_inicio <= ahora <= r.fecha_hora_termino)
            estado_tiempo = "ACTIVA AHORA" if esta_activa_ahora else "PROGRAMADA/FINALIZADA"
            
            print(f"🟡 ID:{r.id} | RUT:'{r.rut_reservante}' | Sala:'{r.sala.nombre}' | Estado:'{r.estado}' | {estado_tiempo} | Inicio:'{r.fecha_hora_inicio}'")
        
        # Mostrar salas
        salas = Sala.objects.all()
        print(f"🟡 Total de salas: {salas.count()}")
        for s in salas:
            # Verificar reservas activas para esta sala
            reservas_sala = Reserva.objects.filter(
                sala=s,
                estado='activa',
                fecha_hora_inicio__lte=timezone.now() + timedelta(hours=1),
                fecha_hora_termino__gte=timezone.now()
            )
            print(f"🟡 Sala {s.id}: {s.nombre} - Estado BD: {s.estado} - Reservas activas/próximas: {reservas_sala.count()}")
            
    except Exception as e:
        print(f"🔴 ERROR en debug: {e}")
        todas_reservas = []
        total = 0
        activas = 0
    
    print("=== 🟢 DEBUG: FIN CONSULTA ===")
    
    return render(request, 'debug_reservas.html', {
        'todas_reservas': todas_reservas,
        'total_reservas': total,
        'reservas_activas': activas,
    })

# ... (las otras vistas se mantienen igual)
def detalle_sala(request, sala_id):
    sala = get_object_or_404(Sala, id=sala_id, habilitada=True)
    return render(request, 'detalle_sala.html', {'sala': sala})

def cancelar_reserva(request, reserva_id):
    reserva = get_object_or_404(Reserva, id=reserva_id)
    
    if request.method == 'POST':
        reserva.estado = 'cancelada'
        reserva.save()
        
        # ACTUALIZAR ESTADO DE SALAS DESPUÉS DE CANCELAR
        actualizar_estado_salas()
        
        return redirect('mis_reservas')
    
    return render(request, 'cancelar_reserva.html', {'reserva': reserva})

def gestion_salas(request):
    salas = Sala.objects.all()
    return render(request, 'gestion_salas.html', {'salas': salas})

def crear_sala(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        capacidad = request.POST.get('capacidad')
        descripcion = request.POST.get('descripcion')
        
        if nombre and capacidad:
            Sala.objects.create(
                nombre=nombre,
                capacidad_maxima=int(capacidad),
                descripcion=descripcion,
                estado='disponible',
                habilitada=True
            )
            return redirect('gestion_salas')
    
    return render(request, 'crear_sala.html')

def editar_sala(request, sala_id):
    sala = get_object_or_404(Sala, id=sala_id)
    
    if request.method == 'POST':
        sala.nombre = request.POST.get('nombre')
        sala.capacidad_maxima = request.POST.get('capacidad')
        sala.estado = request.POST.get('estado')
        sala.habilitada = request.POST.get('habilitada') == 'on'
        sala.descripcion = request.POST.get('descripcion')
        sala.save()
        return redirect('gestion_salas')
    
    return render(request, 'editar_sala.html', {'sala': sala})

def eliminar_sala(request, sala_id):
    sala = get_object_or_404(Sala, id=sala_id)
    
    if request.method == 'POST':
        sala.delete()
        return redirect('gestion_salas')
    
    return render(request, 'eliminar_sala.html', {'sala': sala})

def crear_reserva_prueba(request):
    """Crear una reserva de prueba que actualice el estado automáticamente"""
    print("=== 🟡 CREANDO RESERVA DE PRUEBA ===")
    
    try:
        sala = Sala.objects.filter(habilitada=True, estado='disponible').first()
        if not sala:
            return JsonResponse({'success': False, 'error': 'No hay salas disponibles'})
        
        rut_prueba = "999999999"
        
        print(f"🟡 Creando reserva para sala: {sala.nombre} (ID: {sala.id})")
        print(f"🟡 RUT: {rut_prueba}")
        
        # Crear reserva directamente
        reserva = Reserva.objects.create(
            rut_reservante=rut_prueba,
            sala=sala,
            fecha_hora_inicio=timezone.now(),
            fecha_hora_termino=timezone.now() + timedelta(hours=2),
            estado='activa'
        )
        
        # ACTUALIZAR ESTADO DE SALAS
        actualizar_estado_salas()
        
        print(f"🟢 ¡RESERVA DE PRUEBA CREADA EXITOSAMENTE!")
        print(f"🟢 ID: {reserva.id}")
        print(f"🟢 RUT: {reserva.rut_reservante}")
        print(f"🟢 Sala: {reserva.sala.nombre}")
        
        return JsonResponse({
            'success': True,
            'mensaje': f'Reserva de prueba creada - ID: {reserva.id}'
        })
        
    except Exception as e:
        print(f"🔴 ERROR en reserva prueba: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': str(e)})