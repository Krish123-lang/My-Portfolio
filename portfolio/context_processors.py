from django.db.utils import OperationalError, ProgrammingError

from .models import (
    ContactMessage,
    PortfolioProfile,
    Project,
    SiteSettings,
    SocialLink,
    StaffProfile,
)


def _safe(func, default=None):
    try:
        return func()
    except (OperationalError, ProgrammingError):
        return default


def portfolio_context(request):
    profile = _safe(lambda: PortfolioProfile.objects.filter(pk=1).first())
    site = _safe(lambda: SiteSettings.objects.filter(pk=1).first())
    social_links = _safe(lambda: list(SocialLink.objects.filter(is_visible=True)[:12]), [])
    categories = _safe(
        lambda: sorted(
            {p.category.strip() for p in Project.objects.filter(is_published=True, category__gt="")}
        ),
        [],
    )
    unread_count = 0
    security_profile = None
    user = getattr(request, "user", None)
    if user and getattr(user, "is_authenticated", False) and user.is_staff:
        unread_count = _safe(lambda: ContactMessage.objects.filter(is_read=False).count(), 0) or 0
        security_profile = _safe(lambda: StaffProfile.objects.filter(user=user).first())

    primary, soft, lime = (
        site.accent_vars if site else ("#22d3ee", "#a5f3fc", "#c7f36b")
    )
    return {
        "profile": profile,
        "site": site,
        "social_links": social_links,
        "work_categories": categories,
        "unread_count": unread_count,
        "security_profile": security_profile,
        "accent_css": (
            f"--accent:{primary};--accent-soft:{soft};--highlight:{lime};"
            f"--accent-rgb:{_hex_to_rgb(primary)}"
        ),
    }


def _hex_to_rgb(value):
    value = (value or "#22d3ee").lstrip("#")
    if len(value) != 6:
        return "34, 211, 238"
    try:
        return ", ".join(str(int(value[i : i + 2], 16)) for i in (0, 2, 4))
    except ValueError:
        return "34, 211, 238"
