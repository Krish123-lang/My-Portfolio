import time

from django.shortcuts import redirect
from django.urls import reverse

from .models import PageView, SiteSettings, StaffProfile


class SecurityHeadersMiddleware:
    """Add a conservative set of security headers to every response."""

    CSP = (
        "default-src 'self'; "
        "base-uri 'self'; "
        "object-src 'none'; "
        "frame-ancestors 'none'; "
        "form-action 'self'; "
        "script-src 'self' 'unsafe-inline' https://www.googletagmanager.com https://www.google-analytics.com; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com data:; "
        "img-src 'self' data: blob: https:; "
        "connect-src 'self' https://www.google-analytics.com; "
        "frame-src https://www.googletagmanager.com;"
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", self.CSP)
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        response.setdefault("Cross-Origin-Opener-Policy", "same-origin-allow-popups")
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("X-Frame-Options", "DENY")
        return response


class MaintenanceModeMiddleware:
    """Show a calm 503 to visitors while the owner is making changes."""

    EXCLUDED_PREFIXES = ("/studio/", "/django-admin/", "/static/", "/media/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user and getattr(user, "is_staff", False):
            return self.get_response(request)
        if request.path.startswith(self.EXCLUDED_PREFIXES):
            return self.get_response(request)
        try:
            site = SiteSettings.objects.filter(pk=1).only("maintenance_mode").first()
            if site and site.maintenance_mode:
                from django.shortcuts import render
                return render(request, "503.html", status=503)
        except Exception:
            pass
        return self.get_response(request)


class PageViewMiddleware:
    """Count one anonymous view per path per session per hour."""

    EXCLUDED_PREFIXES = ("/studio/", "/django-admin/", "/media/", "/static/", "/health/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        user = getattr(request, "user", None)
        if (
            request.method == "GET"
            and response.status_code == 200
            and not getattr(user, "is_staff", False)
            and not request.path.startswith(self.EXCLUDED_PREFIXES)
            and request.headers.get("x-requested-with") != "XMLHttpRequest"
        ):
            key = f"pv:{request.path}"
            seen = request.session.get(key, 0)
            now = time.time()
            if now - seen > 3600:
                request.session[key] = now
                try:
                    PageView.objects.create(path=request.path[:200])
                except Exception:
                    pass
        return response


class StaffTwoFactorMiddleware:
    """Require a verified one-time code for staff areas when 2FA is enabled."""

    PROTECTED_PREFIXES = ("/studio/", "/django-admin/")
    EXEMPT_PREFIXES = ("/studio/logout/", "/studio/2fa/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if (
            user
            and getattr(user, "is_authenticated", False)
            and user.is_staff
            and request.path.startswith(self.PROTECTED_PREFIXES)
            and not request.path.startswith(self.EXEMPT_PREFIXES)
        ):
            profile = getattr(request, "_portfolio_security", None)
            if profile is None:
                profile = StaffProfile.objects.filter(user=user).first()
                request._portfolio_security = profile
            if profile and profile.two_factor_enabled and not request.session.get("otp_verified"):
                return redirect(f"{reverse('portfolio:two_factor')}?next={request.path}")
        return self.get_response(request)
