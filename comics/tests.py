from datetime import timedelta
from decimal import Decimal
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from comics.forms import RegistroUsuarioForm, ReservaForm
from comics.models import Comic, Editorial, Reserva


class RegistroUsuarioTests(TestCase):
    def test_registration_requires_unique_email(self):
        user_model = get_user_model()
        user_model.objects.create_user(
            username='existing',
            email='lector@example.com',
            password='Existing-strong-password-2026!',
        )
        formulario = RegistroUsuarioForm(data={
            'username': 'newreader',
            'first_name': 'Alex',
            'email': 'LECTOR@example.com',
            'password1': 'Strong-comic-password-2026!',
            'password2': 'Strong-comic-password-2026!',
        })

        self.assertFalse(formulario.is_valid())
        self.assertIn('email', formulario.errors)

    def test_registration_uses_django_password_validators(self):
        formulario = RegistroUsuarioForm(data={
            'username': 'newreader',
            'first_name': 'Alex',
            'email': 'alex@example.com',
            'password1': 'abc',
            'password2': 'abc',
        })

        self.assertFalse(formulario.is_valid())
        self.assertIn('password2', formulario.errors)

    def test_registration_creates_account(self):
        response = self.client.post(reverse('registro'), {
            'username': 'newreader',
            'first_name': 'Alex',
            'email': 'alex@example.com',
            'password1': 'Strong-comic-password-2026!',
            'password2': 'Strong-comic-password-2026!',
        })

        self.assertRedirects(response, reverse('login'))
        user = get_user_model().objects.get(username='newreader')
        self.assertEqual(user.first_name, 'Alex')
        self.assertEqual(user.email, 'alex@example.com')


class SesionYMenuTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='comicfan',
            first_name='Alex',
            email='alex@example.com',
            password='Strong-comic-password-2026!',
        )

    def test_anonymous_menu_has_login_and_registration(self):
        response = self.client.get(reverse('catalogo'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse('login'))
        self.assertContains(response, reverse('registro'))
        self.assertNotContains(response, 'Salir')

    def test_login_and_logout_manage_session(self):
        login_response = self.client.post(reverse('login'), {
            'username': self.user.username,
            'password': 'Strong-comic-password-2026!',
        })

        self.assertRedirects(login_response, '/')
        self.assertIn('_auth_user_id', self.client.session)

        logout_get = self.client.get(reverse('logout'))
        self.assertEqual(logout_get.status_code, 405)

        logout_post = self.client.post(reverse('logout'))
        self.assertRedirects(logout_post, '/')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_authenticated_menu_shows_name_and_my_reservations(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('catalogo'))

        self.assertContains(response, 'Hola, Alex')
        self.assertContains(response, reverse('mis_reservas'))
        self.assertNotContains(response, reverse('registro'))


class ReservaFormTests(TestCase):
    def test_form_only_contains_rut_and_quantity(self):
        formulario = ReservaForm()

        self.assertEqual(list(formulario.fields), ['rut', 'cantidad'])

    def test_form_normalizes_valid_rut_and_rejects_bad_rut_or_quantity(self):
        formulario = ReservaForm(data={
            'rut': '11.111.111-1',
            'cantidad': '2',
        })

        self.assertTrue(formulario.is_valid())
        self.assertEqual(formulario.cleaned_data['rut'], '11111111-1')

        invalid_formulario = ReservaForm(data={
            'rut': '11.111.111-2',
            'cantidad': '4',
        })
        self.assertFalse(invalid_formulario.is_valid())
        self.assertIn('rut', invalid_formulario.errors)
        self.assertIn('cantidad', invalid_formulario.errors)


class ReservaPorCuentaTests(TestCase):
    def setUp(self):
        editorial = Editorial.objects.create(nombre='Editorial de prueba')
        self.comic = Comic.objects.create(
            editorial=editorial,
            titulo='Cómic de prueba',
            imagen_portada='portadas/prueba.jpg',
            precio=Decimal('6500'),
            numero_tomo=1,
            tapa_dura=False,
            stock=2,
            disponible=True,
        )
        self.user = get_user_model().objects.create_user(
            username='comicfan',
            first_name='Alex',
            email='alex@example.com',
            password='Strong-comic-password-2026!',
        )

    def crear_reserva(self, usuario, *, cantidad=1):
        return Reserva.objects.create(
            comic=self.comic,
            usuario=usuario,
            nombre=usuario.get_full_name() or usuario.username,
            correo=usuario.email,
            rut='11111111-1',
            cantidad=cantidad,
            precio_unitario=self.comic.precio,
        )

    def test_reservation_uses_account_details_and_decrements_stock(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse('reservar_comic', args=[self.comic.pk]),
            {
                'rut': '11.111.111-1',
                'cantidad': '1',
                'nombre': 'Nombre falso',
                'correo': 'otro@example.com',
            },
        )

        reserva = Reserva.objects.get()
        self.assertRedirects(
            response,
            reverse('comprobante_reserva', args=[reserva.codigo]),
        )
        self.assertEqual(reserva.usuario, self.user)
        self.assertEqual(reserva.nombre, 'Alex')
        self.assertEqual(reserva.correo, 'alex@example.com')
        self.assertEqual(reserva.rut, '11111111-1')
        self.assertEqual(reserva.cantidad, 1)
        self.assertEqual(reserva.precio_unitario, Decimal('6500'))
        self.comic.refresh_from_db()
        self.assertEqual(self.comic.stock, 1)

    def test_insufficient_stock_does_not_create_reservation_or_decrement(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse('reservar_comic', args=[self.comic.pk]),
            {'rut': '11111111-1', 'cantidad': '3'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No hay stock suficiente')
        self.assertFalse(Reserva.objects.exists())
        self.comic.refresh_from_db()
        self.assertEqual(self.comic.stock, 2)

    def test_anonymous_reservation_redirects_to_login_then_back_to_comic(self):
        response = self.client.get(
            reverse('reservar_comic', args=[self.comic.pk])
        )
        destino = urlsplit(response['Location'])

        self.assertEqual(destino.path, reverse('login'))
        self.assertEqual(
            parse_qs(destino.query)['next'],
            [reverse('detalle_comic', args=[self.comic.pk])],
        )

        login_response = self.client.post(response['Location'], {
            'username': self.user.username,
            'password': 'Strong-comic-password-2026!',
        })
        self.assertRedirects(
            login_response,
            reverse('detalle_comic', args=[self.comic.pk]),
        )

    def test_my_reservations_shows_only_owned_reservations_newest_first(self):
        other_user = get_user_model().objects.create_user(
            username='other',
            password='Another-strong-password-2026!',
        )
        older = self.crear_reserva(self.user)
        newer = self.crear_reserva(self.user)
        self.crear_reserva(other_user)
        legacy = Reserva.objects.create(
            comic=self.comic,
            nombre='Reserva anterior',
            correo='legacy@example.com',
            rut='11111111-1',
            cantidad=1,
        )
        Reserva.objects.filter(pk=older.pk).update(
            fecha_reserva=timezone.now() - timedelta(days=1)
        )
        Reserva.objects.filter(pk=legacy.pk).update(
            fecha_reserva=timezone.now() - timedelta(days=2)
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse('mis_reservas'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context['reservas'].values_list('pk', flat=True)),
            [newer.pk, older.pk],
        )

    def test_owner_can_view_receipt_and_another_account_gets_404(self):
        reserva = self.crear_reserva(self.user)
        receipt_url = reverse('comprobante_reserva', args=[reserva.codigo])

        self.client.force_login(self.user)
        response = self.client.get(receipt_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Alex')
        self.assertContains(response, 'alex@example.com')

        other_user = get_user_model().objects.create_user(
            username='other',
            password='Another-strong-password-2026!',
        )
        self.client.force_login(other_user)
        forbidden_response = self.client.get(receipt_url)
        self.assertEqual(forbidden_response.status_code, 404)

    def test_anonymous_user_is_redirected_from_my_reservations(self):
        response = self.client.get(reverse('mis_reservas'))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('mis_reservas')}",
            fetch_redirect_response=False,
        )
