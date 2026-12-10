import re

from django.db import migrations


def tidy_categories(apps, schema_editor):
    Project = apps.get_model("portfolio", "Project")
    for project in Project.objects.exclude(category=""):
        cleaned = re.sub(r"\s*/\s*(19|20)\d{2}\s*$", "", project.category).strip()
        if cleaned != project.category:
            project.category = cleaned
            project.save(update_fields=["category"])


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0004_seed_portfolio_content")]

    operations = [migrations.RunPython(tidy_categories, migrations.RunPython.noop)]
