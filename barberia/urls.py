
from django.urls import path
from . import views

urlpatterns = [
    # Páginas principales
    path('', views.inicio, name='inicio'),
    path('servicios/', views.servicios, name='servicios'),
    path('base/', views.base, name='base'),
    path('contactos/', views.contactos, name='contactos'),

    # Clientes
    path('clientes/', views.clientes, name='clientes'),
    path('clientes/registro/', views.clientes, name='registro_cliente'),
    path('clientes/editar/<str:id>/', views.editar_cliente, name='editar_cliente'),
    path('clientes/eliminar/<str:id>/', views.eliminar_cliente, name='eliminar_cliente'),

    # Administración de clientes
    path('administrar/clientes/', views.clientes, name='administrar_clientes'),

    # Autenticación (la adaptaremos posteriormente)
    path('login/', views.iniciar_sesion, name='login'),

    # Servicios
    path('administrar/servicios/', views.administrar_servicios, name='administrar_servicios'),
    path('administrar/servicios/<int:id>/editar/', views.editar_servicio, name='editar_servicio'),
    path('administrar/servicios/<int:id>/eliminar/', views.eliminar_servicio, name='eliminar_servicio'),

    # Barberos
    path('barberos/', views.barberos, name='barberos'),

    # Reservas
    path('reservas/', views.reservas, name='reservas'),
]
