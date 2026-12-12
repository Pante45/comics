
from django.urls import path
from django.contrib.auth import views as auth_views

from . import views

urlpatterns = [
    path('', views.catalogo, name='catalogo'),
    path('registro/', views.registro, name='registro'),
    path(
        'entrar/',
        auth_views.LoginView.as_view(template_name='comics/login.html'),
        name='login',
    ),
    path('salir/', auth_views.LogoutView.as_view(), name='logout'),
    path('mis-reservas/', views.mis_reservas, name='mis_reservas'),

    path(
        'comic/<int:comic_id>/',
        views.detalle_comic,
        name='detalle_comic'
    ),

    path(
        'comic/<int:comic_id>/reservar/',
        views.reservar_comic,
        name='reservar_comic'
    ),

    path(
        'reserva/<uuid:codigo>/',
        views.comprobante_reserva,
        name='comprobante_reserva'
    ),
]
