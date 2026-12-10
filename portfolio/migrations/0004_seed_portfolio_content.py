from datetime import date, timedelta

from django.db import migrations
from django.utils import timezone
from django.utils.text import slugify


SOCIALS = [
    ("GitHub", "https://github.com", "github", 0),
    ("LinkedIn", "https://www.linkedin.com", "linkedin", 1),
    ("X / Twitter", "https://x.com", "twitter", 2),
    ("Website", "https://example.com", "globe", 3),
]

SKILLS = [
    ("Python", "language", 5, 0), ("TypeScript", "language", 4, 1),
    ("SQL", "language", 5, 2), ("Go", "language", 3, 3),
    ("Django", "framework", 5, 0), ("React", "framework", 4, 1),
    ("Next.js", "framework", 4, 2), ("FastAPI", "framework", 4, 3),
    ("PostgreSQL", "data", 5, 0), ("Redis", "data", 4, 1),
    ("ClickHouse", "data", 3, 2), ("AWS", "cloud", 4, 0),
    ("Docker", "cloud", 5, 1), ("Kubernetes", "cloud", 3, 2),
    ("CI/CD", "cloud", 5, 3), ("System design", "practice", 5, 0),
    ("Accessibility", "practice", 4, 1), ("Testing", "practice", 5, 2),
    ("Product thinking", "practice", 5, 3), ("Interface design", "design", 3, 0),
]

SERVICES = [
    ("Product engineering", "From first sketch to production: resilient web products built around real user needs.", "layers", 0),
    ("Platform & APIs", "Clean services, thoughtful data models, and interfaces that stay pleasant to work with.", "code", 1),
    ("Performance & reliability", "Profiling, caching, observability, and the unglamorous work that makes things feel instant.", "bolt", 2),
    ("Design systems", "Accessible, consistent component libraries that help teams move faster without losing character.", "spark", 3),
]

EXPERIENCE = [
    ("Northstar Labs", "Principal Software Engineer", "Full-time", "Remote", date(2022, 1, 1), None, True,
     "Lead the platform group responsible for real-time analytics and developer tooling.\n\n- Rebuilt the ingestion pipeline to handle **12x** more events at a fraction of the cost.\n- Introduced a design system now used across six product teams.\n- Mentor engineers and run architecture reviews.", 0),
    ("Relay Systems", "Senior Backend Engineer", "Full-time", "Berlin, DE", date(2018, 6, 1), date(2021, 12, 31), False,
     "Owned the deployment platform and internal developer experience.\n\n- Cut median deploy time from 11 to **3 minutes**.\n- Designed the event-driven workflow used by 40+ engineers.", 1),
    ("Common Ground", "Software Engineer", "Full-time", "London, UK", date(2015, 3, 1), date(2018, 5, 31), False,
     "Built community products with a strong focus on accessibility and performance.", 2),
]

EDUCATION = [
    ("University of Edinburgh", "MSc", "Software Engineering", 2013, 2015,
     "Dissertation on fault-tolerant distributed systems. Graduated with distinction.", 0),
    ("University of Manchester", "BSc", "Computer Science", 2010, 2013,
     "Focus on algorithms, human-computer interaction, and software design.", 1),
]

CERTIFICATIONS = [
    ("AWS Certified Solutions Architect – Professional", "Amazon Web Services", 2024, "https://aws.amazon.com/certification/", 0),
    ("Certified Kubernetes Application Developer", "Cloud Native Computing Foundation", 2023, "https://www.cncf.io/certification/ckad/", 1),
    ("Google Professional Cloud Architect", "Google Cloud", 2022, "https://cloud.google.com/certification", 2),
]

TESTIMONIALS = [
    ("Amara Okafor", "VP Engineering, Northstar Labs", "Northstar Labs",
     "Rare combination of deep technical judgement and genuine care for the people using the product. Our platform is faster, calmer, and far easier to build on.", 5, 0),
    ("Daniel Reyes", "Founder, Relay Systems", "Relay Systems",
     "Took a messy internal tool and turned it into something the whole company trusts. Thoughtful trade-offs, clear communication, excellent execution.", 5, 1),
    ("Priya Shah", "Head of Design, Common Ground", "Common Ground",
     "A engineer who actually cares about accessibility and the small details that make an interface feel human. A joy to collaborate with.", 5, 2),
]

FAQS = [
    ("What kind of work do you take on?",
     "I work best on product engineering, platform work, and performance projects where there is a real problem to solve. Small, focused teams and clear outcomes are ideal.", 0),
    ("How do you like to collaborate?",
     "Async-first with regular face-to-face time for the hard decisions. I write things down, share early, and prefer short feedback loops over big reveals.", 1),
    ("Do you work remotely?",
     "Yes. I am based remote-first and comfortable overlapping with European and North American time zones.", 2),
    ("What does a typical engagement look like?",
     "A two-to-four week discovery and delivery slice, with a clear definition of done and a handover that leaves your team confident.", 3),
]

POSTS = [
    {
        "title": "The quiet craft of boring software",
        "slug": "the-quiet-craft-of-boring-software",
        "excerpt": "Why the most impressive systems are often the ones nobody notices.",
        "tags": "Engineering, Craft",
        "category": "Engineering",
        "days": 6,
        "content": """We celebrate the dramatic rewrite, the midnight incident, the clever optimisation. But the software I admire most is the kind that simply works — quietly, predictably, for years.

## Boring is a feature

A boring system has no surprises. Its data model is obvious. Its failure modes are documented. A new engineer can reason about it on a Tuesday afternoon without a guided tour.

That is not an accident. It is the result of many small, unglamorous decisions:

- naming things plainly
- choosing the well-understood tool over the interesting one
- writing down *why*, not only *what*
- deleting code before adding it

> Simplicity is not the absence of complexity. It is complexity you have chosen to put somewhere else.

## Design for the person after you

The next person to touch your code is most likely you, six months from now, with less context and more urgency. Write for that person.

When a system is boring, teams can spend their energy on the product instead of the plumbing. That is the real payoff: not elegance for its own sake, but attention returned to the work that matters.""",
    },
    {
        "title": "A practical guide to fast-feeling interfaces",
        "slug": "a-practical-guide-to-fast-feeling-interfaces",
        "excerpt": "Perceived performance is a design problem as much as an engineering one.",
        "tags": "Performance, Frontend",
        "category": "Frontend",
        "days": 18,
        "content": """Speed is a feeling before it is a metric. Users rarely measure milliseconds, but they always notice hesitation.

## Respond immediately

Every interaction should acknowledge itself within 100ms. A pressed state, a spinner, a skeleton — anything that says *I heard you*.

## Move less, animate better

Animate `transform` and `opacity`. Avoid layout-triggering properties. Keep durations short: 150–250ms for state changes, 300–500ms for entrances.

```css
.card {
  transition: transform 220ms cubic-bezier(.2, .8, .2, 1), opacity 220ms ease;
}
.card:hover { transform: translateY(-4px); }
```

## Respect the device

A lower-powered phone should still feel fluid. `prefers-reduced-motion` is not an edge case; it is a baseline courtesy.

Fast interfaces are not built from one grand optimisation. They are built from a hundred small decisions to never make someone wait without knowing why.""",
    },
    {
        "title": "Writing documentation people actually read",
        "slug": "writing-documentation-people-actually-read",
        "excerpt": "Good docs answer the question the reader has right now, not the one you wish they had.",
        "tags": "Writing, Teams",
        "category": "Engineering",
        "days": 35,
        "content": """Documentation is a product. It has users, jobs to be done, and a surprisingly short attention span.

## Start with the task

Lead with the most common successful action. A five-minute quickstart beats a complete reference that nobody reaches.

## Explain the model

People can memorise commands. They cannot memorise a mental model they were never given. Spend your best words on *why the system is shaped this way*.

## Keep it close to the code

Documentation that lives far from the thing it describes goes stale. Prefer a short README in the repository to a long page in a wiki nobody visits.

The goal is not completeness. It is helping someone succeed in the next ten minutes.""",
    },
]

PROJECT_ENRICHMENT = {
    "northstar-analytics": dict(client="Northstar Labs", role="Technical lead", year=2025,
        duration="6 months", status="live", is_featured=True, repo_url="https://github.com",
        challenge_markdown="Operations teams were making critical decisions from spreadsheets that were hours out of date. The existing dashboard buckled under real traffic and nobody trusted the numbers.",
        approach_markdown="We rebuilt ingestion around an append-only event log, added a streaming aggregation layer, and designed an interface that shows confidence alongside every number. The migration ran in parallel with the old system so teams could compare results before switching.",
        outcome_markdown="A platform that processes 12x the previous event volume, with p95 query times under 400ms and — more importantly — a metric teams actually trust."),
    "relay-developer-platform": dict(client="Relay Systems", role="Backend lead", year=2024,
        duration="4 months", status="shipped", is_featured=True, repo_url="https://github.com",
        challenge_markdown="Deployments were slow, manual, and nerve-wracking. Engineers avoided shipping on Fridays and batched changes into large, risky releases.",
        approach_markdown="We introduced declarative pipelines, build caching, and progressive delivery with automatic rollback. Every step was instrumented so failures were obvious rather than mysterious.",
        outcome_markdown="Median deploy time fell from 11 minutes to 3, and the team moved from weekly releases to several per day."),
    "common-ground": dict(client="Common Ground", role="Product engineer", year=2023,
        duration="5 months", status="shipped", is_featured=True, repo_url="https://github.com",
        challenge_markdown="A growing community needed to help people find the right resources without overwhelming them with choice.",
        approach_markdown="We prototyped with real members, built an accessible component system, and kept the interface deliberately quiet. Search and curation did the heavy lifting instead of endless filters.",
        outcome_markdown="A calmer experience with a 34% increase in successful resource discovery and a 100% pass on automated accessibility checks."),
    "fieldwork-systems": dict(client="Fieldwork Co.", role="Architecture lead", year=2022,
        duration="8 months", status="archived", is_featured=False, repo_url="https://github.com",
        challenge_markdown="Field teams worked offline for long stretches, then lost data when connections dropped during sync.",
        approach_markdown="We designed an offline-first data layer with conflict resolution, explicit sync states, and a status model that made reconciliation visible to the people involved.",
        outcome_markdown="A resilient suite that kept teams working through connectivity gaps and eliminated silent data loss."),
}


def seed(apps, schema_editor):
    SiteSettings = apps.get_model("portfolio", "SiteSettings")
    SocialLink = apps.get_model("portfolio", "SocialLink")
    Skill = apps.get_model("portfolio", "Skill")
    Service = apps.get_model("portfolio", "Service")
    Experience = apps.get_model("portfolio", "Experience")
    Education = apps.get_model("portfolio", "Education")
    Certification = apps.get_model("portfolio", "Certification")
    Testimonial = apps.get_model("portfolio", "Testimonial")
    FAQ = apps.get_model("portfolio", "FAQ")
    Post = apps.get_model("portfolio", "Post")
    PostCategory = apps.get_model("portfolio", "PostCategory")
    Project = apps.get_model("portfolio", "Project")

    SiteSettings.objects.get_or_create(pk=1, defaults={
        "site_title": "Portfolio — Software Engineer",
        "meta_description": "Thoughtful software, built to last. Selected work, writing, and ways to collaborate.",
        "hero_kicker": "Software engineer & product builder",
        "services_intro": "I help teams turn ambitious ideas into software that feels simple to use and dependable to run.",
        "theme": "aurora",
        "contact_email": "hello@example.com",
    })

    for label, url, icon, order in SOCIALS:
        SocialLink.objects.get_or_create(label=label, defaults={"url": url, "icon": icon, "sort_order": order})

    for name, category, proficiency, order in SKILLS:
        Skill.objects.get_or_create(name=name, defaults={
            "category": category, "proficiency": proficiency, "sort_order": order
        })

    for title, description, icon, order in SERVICES:
        Service.objects.get_or_create(title=title, defaults={
            "description": description, "icon": icon, "sort_order": order
        })

    for company, role, kind, location, start, end, current, description, order in EXPERIENCE:
        Experience.objects.get_or_create(company=company, role=role, defaults={
            "employment_type": kind, "location": location, "start_date": start,
            "end_date": end, "is_current": current, "description_markdown": description,
            "sort_order": order,
        })

    for school, degree, field, start, end, description, order in EDUCATION:
        Education.objects.get_or_create(school=school, degree=degree, defaults={
            "field_of_study": field, "start_year": start, "end_year": end,
            "description": description, "sort_order": order,
        })

    for name, issuer, year, url, order in CERTIFICATIONS:
        Certification.objects.get_or_create(name=name, defaults={
            "issuer": issuer, "issue_year": year, "credential_url": url, "sort_order": order
        })

    for name, role, company, quote, rating, order in TESTIMONIALS:
        Testimonial.objects.get_or_create(client_name=name, defaults={
            "client_role": role, "company": company, "quote": quote,
            "rating": rating, "sort_order": order,
        })

    for question, answer, order in FAQS:
        FAQ.objects.get_or_create(question=question, defaults={"answer": answer, "sort_order": order})

    for item in POSTS:
        category, _ = PostCategory.objects.get_or_create(
            name=item["category"], defaults={"slug": slugify(item["category"])}
        )
        Post.objects.get_or_create(slug=item["slug"], defaults={
            "title": item["title"],
            "excerpt": item["excerpt"],
            "tags": item["tags"],
            "content_markdown": item["content"],
            "category": category,
            "is_published": True,
            "published_at": timezone.now() - timedelta(days=item["days"]),
        })

    for slug, values in PROJECT_ENRICHMENT.items():
        Project.objects.filter(slug=slug).update(**values)


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0003_certification_contactmessage_education_experience_and_more")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
