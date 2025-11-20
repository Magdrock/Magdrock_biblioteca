from django.contrib import admin
from .models import Sala, Reserva

@admin.register(Sala)
class SalaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'capacidad_maxima', 'estado', 'habilitada']
    list_editable = ['habilitada']
    list_filter = ['estado', 'habilitada']
    search_fields = ['nombre']

@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ['sala', 'rut_reservante', 'fecha_hora_inicio', 'fecha_hora_termino', 'estado']
    list_filter = ['sala', 'estado', 'fecha_hora_inicio']
    search_fields = ['rut_reservante', 'sala__nombre']