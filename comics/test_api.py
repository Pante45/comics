from decimal import Decimal
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken

from comics.models import Comic, Editorial, Reserva


class APIPublicaLecturaTests(APITestCase):
    def setUp(self):
        self.editorial = Editorial.objects.create(nombre='Editorial de prueba')
        self.otra_editorial = Editorial.objects.create(nombre='Otra editorial')

        self.batman = Comic.objects.create(
            editorial=self.editorial,
            titulo='Batman: Año Uno',
            imagen_portada='portadas/batman-api.jpg',
            precio=Decimal('6500'),
            numero_tomo=1,
            tapa_dura=False,
            stock=3,
            disponible=True,
        )
        self.otro_comic = Comic.objects.create(
            editorial=self.editorial,
            titulo='Flash: Renacimiento',
            imagen_portada='portadas/flash-api.jpg',
            precio=Decimal('7000'),
            numero_tomo=1,
            tapa_dura=True,
            stock=0,
            disponible=True,
        )
        self.comic_no_disponible = Comic.objects.create(
            editorial=self.otra_editorial,
            titulo='Cómic oculto',
            imagen_portada='portadas/oculto-api.jpg',
            precio=Decimal('5000'),
            numero_tomo=1,
            tapa_dura=False,
            stock=5,
            disponible=False,
        )

    def test_editorials_are_public_and_read_only(self):
        response = self.client.get('/api/editoriales/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(response.data[0]['nombre'], 'Editorial de prueba')

        write_response = self.client.post(
            '/api/editoriales/',
            {'nombre': 'No crear'},
            format='json',
        )
        self.assertEqual(write_response.status_code, 405)
        self.assertFalse(Editorial.objects.filter(nombre='No crear').exists())

    def test_comics_list_contains_available_state_and_absolute_cover_url(self):
        response = self.client.get('/api/comics/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        comic = next(item for item in response.data if item['id'] == self.batman.pk)
        agotado = next(item for item in response.data if item['id'] == self.otro_comic.pk)

        self.assertEqual(comic['editorial']['nombre'], 'Editorial de prueba')
        self.assertEqual(comic['precio'], '6500')
        self.assertEqual(comic['stock'], 3)
        self.assertEqual(comic['estado'], 'Disponible')
        self.assertEqual(
            comic['imagen_portada'],
            'http://testserver/media/portadas/batman-api.jpg',
        )
        self.assertEqual(agotado['stock'], 0)
        self.assertEqual(agotado['estado'], 'Agotado')
        self.assertNotIn(
            self.comic_no_disponible.pk,
            [item['id'] for item in response.data],
        )

    def test_comic_filters_can_be_combined(self):
        response = self.client.get(
            '/api/comics/',
            {
                'editorial': self.editorial.pk,
                'buscar': 'batman',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['id'] for item in response.data], [self.batman.pk])

    def test_comic_detail_is_public_and_unavailable_or_missing_is_404(self):
        available_response = self.client.get(
            reverse('api-comics-detail', args=[self.batman.pk])
        )
        unavailable_response = self.client.get(
            reverse('api-comics-detail', args=[self.comic_no_disponible.pk])
        )
        missing_response = self.client.get('/api/comics/999999/')

        self.assertEqual(available_response.status_code, 200)
        self.assertEqual(unavailable_response.status_code, 404)
        self.assertEqual(missing_response.status_code, 404)

    def test_comic_api_does_not_allow_unauthenticated_writes(self):
        response = self.client.post('/api/comics/', {}, format='json')

        self.assertEqual(response.status_code, 405)
        self.assertEqual(Comic.objects.count(), 3)


class APIPrivadaJWTTests(APITestCase):
    def setUp(self):
        self.editorial = Editorial.objects.create(nombre='Editorial privada')
        self.comic = Comic.objects.create(
            editorial=self.editorial,
            titulo='Cómic reservado',
            imagen_portada='portadas/reserva-api.jpg',
            precio=Decimal('6500'),
            numero_tomo=1,
            tapa_dura=False,
            stock=3,
            disponible=True,
        )
        user_model = get_user_model()
        self.usuario = user_model.objects.create_user(
            username='cliente-api',
            first_name='Cliente API',
            email='cliente@example.com',
            password='Strong-api-password-2026!',
        )
        self.otra_cuenta = user_model.objects.create_user(
            username='otra-cuenta',
            password='Another-api-password-2026!',
        )
        self.staff = user_model.objects.create_user(
            username='staff-api',
            password='Strong-staff-password-2026!',
            is_staff=True,
        )

    def autenticar(self, usuario):
        access = AccessToken.for_user(usuario)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

    def test_jwt_token_issuance_refresh_and_access_duration(self):
        response = self.client.post(
            reverse('token_obtain_pair'),
            {
                'username': self.usuario.username,
                'password': 'Strong-api-password-2026!',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertLessEqual(
            api_settings.ACCESS_TOKEN_LIFETIME,
            timedelta(minutes=30),
        )

        refresh_response = self.client.post(
            reverse('token_refresh'),
            {'refresh': response.data['refresh']},
            format='json',
        )
        self.assertEqual(refresh_response.status_code, 200)
        self.assertIn('access', refresh_response.data)

    def test_reservations_require_a_valid_access_token(self):
        list_response = self.client.get(reverse('api-reservas-list'))
        create_response = self.client.post(
            reverse('api-reservas-list'),
            {
                'comic': self.comic.pk,
                'rut': '11111111-1',
                'cantidad': 1,
            },
            format='json',
        )
        expired = AccessToken.for_user(self.usuario)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {expired}')
        expired_response = self.client.get(reverse('api-reservas-list'))

        self.assertEqual(list_response.status_code, 401)
        self.assertEqual(create_response.status_code, 401)
        self.assertEqual(expired_response.status_code, 401)
        self.assertFalse(Reserva.objects.exists())

    def test_reservation_list_and_detail_are_scoped_to_authenticated_user(self):
        own_reservation = Reserva.objects.create(
            comic=self.comic,
            usuario=self.usuario,
            nombre='Cliente API',
            correo='cliente@example.com',
            rut='11111111-1',
            cantidad=1,
            precio_unitario=self.comic.precio,
        )
        other_reservation = Reserva.objects.create(
            comic=self.comic,
            usuario=self.otra_cuenta,
            nombre='Otra cuenta',
            correo='otra@example.com',
            rut='11111111-1',
            cantidad=1,
            precio_unitario=self.comic.precio,
        )
        self.autenticar(self.usuario)

        list_response = self.client.get(reverse('api-reservas-list'))
        own_detail = self.client.get(
            reverse('api-reservas-detail', args=[own_reservation.pk])
        )
        other_detail = self.client.get(
            reverse('api-reservas-detail', args=[other_reservation.pk])
        )

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(
            [reservation['id'] for reservation in list_response.data],
            [own_reservation.pk],
        )
        self.assertEqual(own_detail.status_code, 200)
        self.assertEqual(other_detail.status_code, 404)

    def test_reservation_creation_uses_token_user_validates_and_decrements_stock(self):
        self.autenticar(self.usuario)
        response = self.client.post(
            reverse('api-reservas-list'),
            {
                'comic': self.comic.pk,
                'rut': '11.111.111-1',
                'cantidad': 2,
            },
            format='json',
        )

        reserva = Reserva.objects.get()
        self.comic.refresh_from_db()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(reserva.usuario, self.usuario)
        self.assertEqual(reserva.nombre, 'Cliente API')
        self.assertEqual(reserva.correo, 'cliente@example.com')
        self.assertEqual(reserva.rut, '11111111-1')
        self.assertEqual(reserva.cantidad, 2)
        self.assertEqual(self.comic.stock, 1)
        self.assertEqual(response.data['id'], reserva.pk)
        self.assertEqual(response.data['total'], '13000')

    def test_reservation_validation_returns_400_without_changing_stock(self):
        self.autenticar(self.usuario)
        invalid_requests = (
            {'rut': '11111111-2', 'cantidad': 1},
            {'rut': '11111111-1', 'cantidad': 4},
        )
        for data in invalid_requests:
            response = self.client.post(
                reverse('api-reservas-list'),
                {'comic': self.comic.pk, **data},
                format='json',
            )
            self.assertEqual(response.status_code, 400)

        self.comic.stock = 1
        self.comic.save(update_fields=['stock'])
        insufficient_stock_response = self.client.post(
            reverse('api-reservas-list'),
            {
                'comic': self.comic.pk,
                'rut': '11111111-1',
                'cantidad': 2,
            },
            format='json',
        )
        self.assertEqual(insufficient_stock_response.status_code, 400)
        self.assertIn('detail', insufficient_stock_response.data)

        self.comic.stock = 0
        self.comic.save(update_fields=['stock'])
        sold_out_response = self.client.post(
            reverse('api-reservas-list'),
            {
                'comic': self.comic.pk,
                'rut': '11111111-1',
                'cantidad': 1,
            },
            format='json',
        )
        self.assertEqual(sold_out_response.status_code, 400)
        self.assertIn('detail', sold_out_response.data)

        self.comic.stock = 2
        self.comic.disponible = False
        self.comic.save(update_fields=['stock', 'disponible'])
        unavailable_response = self.client.post(
            reverse('api-reservas-list'),
            {
                'comic': self.comic.pk,
                'rut': '11111111-1',
                'cantidad': 1,
            },
            format='json',
        )
        self.assertEqual(unavailable_response.status_code, 400)
        self.assertIn('detail', unavailable_response.data)
        self.assertFalse(Reserva.objects.exists())

    def test_comic_patch_is_staff_only_and_staff_can_edit_unavailable_comics(self):
        self.autenticar(self.otra_cuenta)
        denied_response = self.client.patch(
            reverse('api-comics-detail', args=[self.comic.pk]),
            {'precio': '7000'},
            format='json',
        )
        self.assertEqual(denied_response.status_code, 403)

        self.comic.disponible = False
        self.comic.save(update_fields=['disponible'])
        self.client.credentials()
        anonymous_patch = self.client.patch(
            reverse('api-comics-detail', args=[self.comic.pk]),
            {'precio': '7000'},
            format='json',
        )
        self.assertEqual(anonymous_patch.status_code, 401)

        self.autenticar(self.staff)
        staff_list = self.client.get(reverse('api-comics-list'))
        unavailable_detail = self.client.get(
            reverse('api-comics-detail', args=[self.comic.pk])
        )
        update_response = self.client.patch(
            reverse('api-comics-detail', args=[self.comic.pk]),
            {
                'precio': '7000',
                'stock': 5,
                'disponible': True,
            },
            format='json',
        )

        self.assertIn(self.comic.pk, [comic['id'] for comic in staff_list.data])
        self.assertEqual(unavailable_detail.status_code, 200)
        self.assertEqual(update_response.status_code, 200)
        self.comic.refresh_from_db()
        self.assertEqual(self.comic.precio, Decimal('7000'))
        self.assertEqual(self.comic.stock, 5)
        self.assertTrue(self.comic.disponible)

    def test_delete_is_not_supported_for_reservations_or_comics(self):
        reserva = Reserva.objects.create(
            comic=self.comic,
            usuario=self.usuario,
            nombre='Cliente API',
            correo='cliente@example.com',
            rut='11111111-1',
            cantidad=1,
            precio_unitario=self.comic.precio,
        )
        self.autenticar(self.staff)

        reservation_delete = self.client.delete(
            reverse('api-reservas-detail', args=[reserva.pk])
        )
        comic_delete = self.client.delete(
            reverse('api-comics-detail', args=[self.comic.pk])
        )
        editorial_delete = self.client.delete('/api/editoriales/')
        comic_put = self.client.put(
            reverse('api-comics-detail', args=[self.comic.pk]),
            {'precio': '7000'},
            format='json',
        )

        self.assertEqual(reservation_delete.status_code, 405)
        self.assertEqual(comic_delete.status_code, 405)
        self.assertEqual(editorial_delete.status_code, 405)
        self.assertEqual(comic_put.status_code, 405)
        self.assertTrue(Reserva.objects.filter(pk=reserva.pk).exists())
        self.assertTrue(Comic.objects.filter(pk=self.comic.pk).exists())
