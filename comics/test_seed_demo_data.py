from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from comics.models import Comic, Editorial, Reserva


class SeedDemoDataTests(TestCase):
    def setUp(self):
        editorial = Editorial.objects.create(nombre="Editorial de seed")
        self.comic = Comic.objects.create(
            editorial=editorial,
            titulo="Cómic con stock",
            imagen_portada="portadas/seed.jpg",
            precio=Decimal("6500"),
            numero_tomo=1,
            tapa_dura=False,
            stock=20,
            disponible=True,
        )

    def crear_reserva_huerfana(self, *, correo, cantidad):
        return Reserva.objects.create(
            comic=self.comic,
            nombre="Cliente anterior",
            correo=correo,
            rut="11111111-1",
            cantidad=cantidad,
        )

    @override_settings(DEBUG=True)
    def test_seed_is_idempotent_and_resolves_or_cleans_orphans(self):
        matching = self.crear_reserva_huerfana(
            correo="PRUEBA@gmail.com",
            cantidad=1,
        )
        unmatched = self.crear_reserva_huerfana(
            correo="sin-cuenta@example.com",
            cantidad=2,
        )
        Comic.objects.filter(pk=self.comic.pk).update(stock=17)

        call_command("seed_demo_data", stdout=StringIO())
        stock_after_first_run = Comic.objects.get(pk=self.comic.pk).stock
        reservation_count_after_first_run = Reserva.objects.count()
        call_command("seed_demo_data", stdout=StringIO())

        self.assertEqual(stock_after_first_run, 16)
        User = get_user_model()
        users = {user.username: user for user in User.objects.all()}
        tienda_group = Group.objects.get(name="Tienda")
        self.assertEqual(set(users), {"admin", "tienda", "clientel", "cliente2"})
        self.assertTrue(users["admin"].is_staff)
        self.assertTrue(users["admin"].is_superuser)
        self.assertEqual(list(users["admin"].groups.all()), [])
        self.assertTrue(users["tienda"].is_staff)
        self.assertFalse(users["tienda"].is_superuser)
        self.assertEqual(list(users["tienda"].groups.all()), [tienda_group])
        for username in ("admin", "tienda", "clientel", "cliente2"):
            self.assertTrue(users[username].check_password("Inacap.2026"))
        for username in ("clientel", "cliente2"):
            self.assertFalse(users[username].is_staff)
            self.assertFalse(users[username].is_superuser)
            self.assertGreaterEqual(
                Reserva.objects.filter(usuario=users[username]).count(),
                2,
            )

        self.assertEqual(Reserva.objects.get(pk=matching.pk).usuario, users["clientel"])
        self.assertFalse(Reserva.objects.filter(pk=unmatched.pk).exists())
        self.assertFalse(Reserva.objects.filter(usuario__isnull=True).exists())
        self.assertEqual(
            Reserva.objects.count(),
            reservation_count_after_first_run,
        )
        self.assertEqual(
            Comic.objects.get(pk=self.comic.pk).stock,
            stock_after_first_run,
        )

    @override_settings(DEBUG=False)
    def test_seed_refuses_to_create_demo_credentials_when_debug_is_off(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo_data", stdout=StringIO(), stderr=StringIO())

        self.assertFalse(
            get_user_model().objects.filter(username="clientel").exists()
        )
