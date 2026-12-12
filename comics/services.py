from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F

from .models import Comic, Reserva
from .validators import normalizar_rut, validar_rut


@transaction.atomic
def crear_reserva(*, comic_id, usuario, rut, cantidad):
    if not 1 <= cantidad <= 3:
        raise ValidationError('Solo puedes reservar entre 1 y 3 ejemplares.')

    rut = normalizar_rut(rut)
    validar_rut(rut)

    try:
        comic = Comic.objects.get(pk=comic_id, disponible=True)
    except Comic.DoesNotExist as error:
        raise ValidationError('El cómic solicitado no está disponible.') from error

    actualizados = Comic.objects.filter(
        pk=comic.pk,
        disponible=True,
        stock__gte=cantidad,
    ).update(stock=F('stock') - cantidad)
    if actualizados != 1:
        raise ValidationError('No hay stock suficiente para esa cantidad.')

    nombre = usuario.get_full_name().strip() or usuario.username
    return Reserva.objects.create(
        comic=comic,
        usuario=usuario,
        nombre=nombre,
        correo=usuario.email,
        rut=rut,
        cantidad=cantidad,
        precio_unitario=comic.precio,
    )
