from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import F

from comics.models import Comic, Reserva
from comics.services import crear_reserva


DEMO_PASSWORD = "Inacap.2026"
RESERVAS_MINIMAS_POR_CLIENTE = 2
RUT_DEMO = "11111111-1"
CUENTAS_DEMO = (
    {
        "username": "admin",
        "email": "admin@example.com",
        "first_name": "Administrador",
        "is_staff": True,
        "is_superuser": True,
        "group": None,
    },
    {
        "username": "tienda",
        "email": "tienda@example.com",
        "first_name": "Tienda",
        "is_staff": True,
        "is_superuser": False,
        "group": "Tienda",
    },
    {
        "username": "cliente1",
        "email": "prueba@gmail.com",
        "first_name": "Prueba",
        "is_staff": False,
        "is_superuser": False,
        "group": None,
    },
    {
        "username": "cliente2",
        "email": "cliente2@example.com",
        "first_name": "Cliente Dos",
        "is_staff": False,
        "is_superuser": False,
        "group": None,
    },
)


class Command(BaseCommand):
    help = "Crea las cuentas y reservas de demostración de desarrollo."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "Este comando solo se permite con DJANGO_DEBUG=True; "
                "crea cuentas con contraseñas de demostración."
            )

        User = get_user_model()
        tienda_group, _ = Group.objects.get_or_create(name="Tienda")
        users = {}
        created_users = 0

        for account in CUENTAS_DEMO:
            user, created = User.objects.get_or_create(
                username=account["username"],
                defaults={
                    "email": account["email"],
                    "first_name": account["first_name"],
                },
            )
            created_users += int(created)
            user.email = account["email"]
            user.first_name = account["first_name"]
            user.is_active = True
            user.is_staff = account["is_staff"]
            user.is_superuser = account["is_superuser"]
            if not user.check_password(DEMO_PASSWORD):
                user.set_password(DEMO_PASSWORD)
            user.save()
            user.groups.set([tienda_group] if account["group"] else [])
            users[user.username] = user

        adopted, cleaned = self._resolve_orphan_reservations(users)
        created_reservations = 0
        for username in ("cliente1", "cliente2"):
            created_reservations += self._complete_customer_reservations(
                users[username],
            )

        if Reserva.objects.filter(usuario__isnull=True).exists():
            raise CommandError("Quedaron reservas sin una cuenta asociada.")

        self.stdout.write(self.style.SUCCESS(
            "Datos demo listos: "
            f"{created_users} cuentas nuevas, "
            f"{adopted} reservas asociadas y "
            f"{cleaned} reservas huérfanas limpiadas, "
            f"{created_reservations} reservas nuevas."
        ))

    def _resolve_orphan_reservations(self, demo_users):
        User = get_user_model()
        adopted = 0
        cleaned = 0

        for reserva in Reserva.objects.select_related("comic").filter(
            usuario__isnull=True,
        ):
            email = reserva.correo.strip()
            owner = next(
                (
                    user for user in demo_users.values()
                    if user.email.casefold() == email.casefold()
                ),
                None,
            )
            if owner is None:
                matches = User.objects.filter(email__iexact=email)
                if matches.count() == 1:
                    owner = matches.first()

            if owner is not None:
                reserva.usuario = owner
                reserva.save(update_fields=["usuario"])
                adopted += 1
            else:
                Comic.objects.filter(pk=reserva.comic_id).update(
                    stock=F("stock") + reserva.cantidad,
                )
                reserva.delete()
                cleaned += 1

        return adopted, cleaned

    def _complete_customer_reservations(self, user):
        missing = max(
            RESERVAS_MINIMAS_POR_CLIENTE
            - Reserva.objects.filter(usuario=user).count(),
            0,
        )
        created = 0

        while created < missing:
            for comic in Comic.objects.filter(
                disponible=True,
                stock__gt=0,
            ).order_by("pk"):
                try:
                    crear_reserva(
                        comic_id=comic.pk,
                        usuario=user,
                        rut=RUT_DEMO,
                        cantidad=1,
                    )
                except ValidationError:
                    continue
                created += 1
                break
            else:
                raise CommandError(
                    "No hay cómics disponibles con stock para completar "
                    f"las reservas de {user.username}."
                )

        return created
