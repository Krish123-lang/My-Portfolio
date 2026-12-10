from django.db import migrations


SAMPLE_PROJECTS = [
    {
        "title": "Northstar Analytics",
        "slug": "northstar-analytics",
        "category": "Product engineering",
        "description_markdown": "A real-time decision platform that made complex operational data clear and useful for distributed teams.",
        "tags": "React, TypeScript, Data systems",
        "sort_order": 0,
    },
    {
        "title": "Relay Developer Platform",
        "slug": "relay-developer-platform",
        "category": "Platform",
        "description_markdown": "A reliable deployment workflow that helped product teams ship confidently and spend less time waiting.",
        "tags": "Python, Kubernetes, Platform",
        "sort_order": 1,
    },
    {
        "title": "Common Ground",
        "slug": "common-ground",
        "category": "Digital product",
        "description_markdown": "A welcoming community experience designed to help people find the right resources, without the noise.",
        "tags": "Next.js, Accessibility, UX",
        "sort_order": 2,
    },
    {
        "title": "Fieldwork Systems",
        "slug": "fieldwork-systems",
        "category": "Architecture",
        "description_markdown": "A resilient field operations suite that brought schedules, teams, and live status into one calm workspace.",
        "tags": "Architecture, APIs, Cloud",
        "sort_order": 3,
    },
]


def seed_projects(apps, schema_editor):
    Project = apps.get_model("portfolio", "Project")
    for project in SAMPLE_PROJECTS:
        Project.objects.get_or_create(slug=project["slug"], defaults=project)


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0001_initial")]

    operations = [migrations.RunPython(seed_projects, migrations.RunPython.noop)]