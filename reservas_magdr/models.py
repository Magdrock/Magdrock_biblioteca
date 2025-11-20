from django.db import models
from django.utils import timezone
from datetime import timedelta, datetime, time

class Sala(models.Model):
    ESTADOS = [
        ('disponible', 'Disponible'),
        ('reservada', 'Reservada'),
        ('mantenimiento', 'En Mantenimiento'),
    ]
    
    nombre = models.CharField(max_length=100, unique=True)
    capacidad_maxima = models.IntegerField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='disponible')
    habilitada = models.BooleanField(default=True)
    descripcion = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.nombre} - Capacidad: {self.capacidad_maxima}"
    
    def esta_disponible_para_reserva(self, fecha_hora_inicio, fecha_hora_termino, reserva_excluida=None):
        """Verifica si la sala está disponible en un horario específico"""
        reservas_conflicto = Reserva.objects.filter(
            sala=self,
            estado='activa',
            fecha_hora_inicio__lt=fecha_hora_termino,
            fecha_hora_termino__gt=fecha_hora_inicio
        )
        
        if reserva_excluida:
            reservas_conflicto = reservas_conflicto.exclude(id=reserva_excluida.id)
            
        return not reservas_conflicto.exists()  # 👈 COMPLETADO
    
    def obtener_horarios_disponibles(self, fecha):
        """Retorna horarios disponibles para una fecha específica"""
        # Definir horarios base (8:00 a 20:00 en intervalos de 1 hora)
        horarios_base = []
        for hora in range(8, 20):
            horarios_base.append(timezone.make_aware(
                datetime.combine(fecha, time(hora, 0))
            ))
        
        # Filtrar horarios ocupados
        horarios_disponibles = []
        for hora_inicio in horarios_base:
            hora_termino = hora_inicio + timedelta(hours=1)
            if self.esta_disponible_para_reserva(hora_inicio, hora_termino):
                horarios_disponibles.append(hora_inicio)
        
        return horarios_disponibles

class Reserva(models.Model):
    ESTADOS_RESERVA = [
        ('activa', 'Activa'),
        ('cancelada', 'Cancelada'),
        ('completada', 'Completada'),
    ]
    
    rut_reservante = models.CharField(max_length=12)
    sala = models.ForeignKey(Sala, on_delete=models.CASCADE)
    fecha_hora_inicio = models.DateTimeField(default=timezone.now)
    fecha_hora_termino = models.DateTimeField()
    estado = models.CharField(max_length=20, choices=ESTADOS_RESERVA, default='activa')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    def save(self, *args, **kwargs):
        # Si no se especifica término, calcular 2 horas después del inicio
        if not self.fecha_hora_termino:
            self.fecha_hora_termino = self.fecha_hora_inicio + timedelta(hours=2)
        
        # Validar que no haya conflictos de horario (solo para reservas activas)
        if self.estado == 'activa':
            if not self.sala.esta_disponible_para_reserva(
                self.fecha_hora_inicio, 
                self.fecha_hora_termino, 
                self if self.pk else None
            ):
                raise ValueError("La sala no está disponible en el horario seleccionado")
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Reserva {self.sala.nombre} - {self.rut_reservante}"
    
    def esta_activa(self):
        ahora = timezone.now()
        return (self.estado == 'activa' and 
                self.fecha_hora_inicio <= ahora <= self.fecha_hora_termino)
    
    def tiempo_restante(self):
        if self.esta_activa():
            resto = self.fecha_hora_termino - timezone.now()
            horas = resto.seconds // 3600
            minutos = (resto.seconds % 3600) // 60
            return f"{horas}h {minutos}m"
        return "Finalizada"
    
    def es_reserva_futura(self):
        """Verifica si es una reserva para el futuro (no inmediata)"""
        return self.fecha_hora_inicio > timezone.now() + timedelta(minutes=30)
    
    def duracion_horas(self):
        """Retorna la duración en horas"""
        diferencia = self.fecha_hora_termino - self.fecha_hora_inicio
        return round(diferencia.total_seconds() / 3600, 1)

# 👇 NUEVO: Función para liberación automática
def liberar_reservas_vencidas():
    """Libera automáticamente las salas cuando termina la reserva"""
    ahora = timezone.now()
    
    reservas_vencidas = Reserva.objects.filter(
        estado='activa',
        fecha_hora_termino__lt=ahora
    )
    
    for reserva in reservas_vencidas:
        reserva.estado = 'completada'
        reserva.save()
        # Liberar la sala
        sala = reserva.sala
        sala.estado = 'disponible'
        sala.save()
    
    return f"Reservas liberadas: {reservas_vencidas.count()}"