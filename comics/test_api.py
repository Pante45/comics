from decimal import Decimal

from django.urls import reverse
from rest_framework.test import APITestCase

from comics.models import Comic, Editorial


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
