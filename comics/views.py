from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from .forms import RegistroUsuarioForm, ReservaForm
from .models import Comic, Editorial, Reserva
from .services import crear_reserva


def catalogo(request):
    comics = Comic.objects.filter(disponible=True)

    busqueda = request.GET.get('buscar', '').strip()
    editorial_id = request.GET.get('editorial', '')

    if busqueda:
        comics = comics.filter(titulo__icontains=busqueda)

    if editorial_id:
        comics = comics.filter(editorial_id=editorial_id)

    editoriales = Editorial.objects.all()

    return render(request, 'comics/catalogo.html', {
        'comics': comics,
        'editoriales': editoriales,
        'busqueda': busqueda,
        'editorial_seleccionada': editorial_id,
    })


def detalle_comic(request, comic_id):
    comic = get_object_or_404(
        Comic,
        id=comic_id,
        disponible=True,
    )

    return render(request, 'comics/detalle.html', {
        'comic': comic,
    })


def registro(request):
    if request.method == 'POST':
        formulario = RegistroUsuarioForm(request.POST)
        if formulario.is_valid():
            formulario.save()
            messages.success(request, 'La cuenta se creó correctamente.')
            return redirect('login')
    else:
        formulario = RegistroUsuarioForm()

    return render(request, 'comics/registro.html', {
        'formulario': formulario,
    })


@require_http_methods(['GET', 'POST'])
def reservar_comic(request, comic_id):
    comic = get_object_or_404(
        Comic,
        id=comic_id,
        disponible=True,
    )

    if comic.stock == 0:
        raise Http404('Este cómic está agotado.')

    if not request.user.is_authenticated:
        next_url = reverse('detalle_comic', args=[comic.pk])
        query = urlencode({'next': next_url})
        return redirect(f'{reverse("login")}?{query}')

    formulario = ReservaForm(
        request.POST if request.method == 'POST' else None,
    )
    if request.method == 'POST' and formulario.is_valid():
        try:
            reserva = crear_reserva(
                comic_id=comic.pk,
                usuario=request.user,
                rut=formulario.cleaned_data['rut'],
                cantidad=formulario.cleaned_data['cantidad'],
            )
        except ValidationError as error:
            comic.refresh_from_db()
            formulario.add_error('cantidad', error)
        else:
            return redirect(
                'comprobante_reserva',
                codigo=reserva.codigo,
            )

    return render(request, 'comics/reservar.html', {
        'comic': comic,
        'formulario': formulario,
    })


@login_required
def mis_reservas(request):
    reservas = Reserva.objects.filter(
        usuario=request.user,
    ).select_related('comic').order_by('-fecha_reserva', '-pk')

    return render(request, 'comics/mis_reservas.html', {
        'reservas': reservas,
    })


@login_required
def comprobante_reserva(request, codigo):
    reserva = get_object_or_404(
        Reserva.objects.select_related('comic', 'usuario'),
        codigo=codigo,
        usuario=request.user,
    )

    return render(request, 'comics/reserva_exitosa.html', {
        'reserva': reserva,
        'comic': reserva.comic,
        'total': reserva.total,
    })
