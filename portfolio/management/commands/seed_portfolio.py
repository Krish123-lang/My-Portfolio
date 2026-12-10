from importlib import import_module

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Insert or refresh the default portfolio content (idempotent)."

    def handle(self, *args, **options):
        try:
            module = import_module("portfolio.migrations.0004_seed_portfolio_content")
        except ImportError as error:
            raise CommandError("Could not load the seed definition.") from error
        module.seed(apps, None)
        self.stdout.write(self.style.SUCCESS("Portfolio demo content is ready."))
