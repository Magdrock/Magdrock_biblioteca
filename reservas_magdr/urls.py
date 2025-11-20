from django.urls import path
from . import views

urlpatterns = [
    path('', views.pagina_principal, name='pagina_principal'),
    path('sala/<int:sala_id>/', views.detalle_sala, name='detalle_sala'),
    path('reservar/<int:sala_id>/', views.crear_reserva, name='crear_reserva'),
    path('mis-reservas/', views.mis_reservas, name='mis_reservas'),
    path('cancelar/<int:reserva_id>/', views.cancelar_reserva, name='cancelar_reserva'),
    path('gestion-salas/', views.gestion_salas, name='gestion_salas'),
    path('crear-sala/', views.crear_sala, name='crear_sala'),
    path('editar-sala/<int:sala_id>/', views.editar_sala, name='editar_sala'),
    path('eliminar-sala/<int:sala_id>/', views.eliminar_sala, name='eliminar_sala'),
    
    # DEBUG
    path('debug-reservas/', views.debug_reservas, name='debug_reservas'),
    path('crear-reserva-prueba/', views.crear_reserva_prueba, name='crear_reserva_prueba'),
]