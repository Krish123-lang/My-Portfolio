import base64
import csv
import io
import time
import uuid
from datetime import timedelta, timezone as dt_timezone
from pathlib import Path

import pyotp
import qrcode
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import logout
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.core.files.storage import default_storage
from django.core.mail import send_mail
from django.db.models import Count, F, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape, strip_tags
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .forms import (
    ContactForm,
    MarkdownImageUploadForm,
    NewsletterForm,
    PortfolioProfileForm,
    PostForm,
    ProjectForm,
    ProjectImageForm,
    SiteSettingsForm,
    TwoFactorVerifyForm,
)
from .models import (
    AuditLog,
    Certification,
    ContactMessage,
    Education,
    Experience,
    FAQ,
    NewsletterSubscriber,
    PageView,
    PortfolioProfile,
    Post,
    PostCategory,
    Project,
    ProjectImage,
    Service,
    SiteSettings,
    Skill,
    StaffProfile,
    Testimonial,
    hash_ip,
    render_markdown,
    render_markdown_with_toc,
)


def get_profile():
    profile, _ = PortfolioProfile.objects.get_or_create(pk=1)
    return profile


def get_site():
    site, _ = SiteSettings.objects.get_or_create(pk=1)
    return site


def client_ip(request):
    return request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")


def rate_limited(request, key, limit, window_seconds):
    identifier = hash_ip(client_ip(request))[:24]
    cache_key = f"portfolio:rate:{key}:{identifier}"
    if cache.get(cache_key, 0) >= limit:
        return True
    cache.set(cache_key, cache.get(cache_key, 0) + 1, window_seconds)
    return False


def bump_views(request, instance):
    key = f"portfolio:view:{instance._meta.model_name}:{instance.pk}"
    if not request.session.get(key):
        request.session[key] = time.time()
        type(instance).objects.filter(pk=instance.pk).update(views=F("views") + 1)
        instance.views += 1


def log_action(request, action, detail=""):
    AuditLog.objects.create(
        user=request.user if getattr(request.user, "is_authenticated", False) else None,
        action=action,
        detail=detail[:300],
    )


def grouped_skills():
    grouped = {}
    for skill in Skill.objects.all():
        grouped.setdefault(skill.get_category_display(), []).append(skill)
    return grouped


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------

def home(request):
    projects = Project.objects.filter(is_published=True)
    return render(request, "portfolio/home.html", {
        "profile": get_profile(),
        "site": get_site(),
        "featured": projects.filter(is_featured=True)[:6],
        "recent_projects": projects[:6],
        "services": Service.objects.filter(is_visible=True)[:6],
        "skills": grouped_skills(),
        "experiences": Experience.objects.all()[:4],
        "testimonials": list(Testimonial.objects.filter(is_published=True)[:6]),
        "faqs": FAQ.objects.filter(is_visible=True)[:6],
        "posts": Post.objects.filter(is_published=True)[:3],
        "project_count": projects.count(),
    })


def work_index(request):
    projects = Project.objects.filter(is_published=True)
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    sort = request.GET.get("sort", "featured")
    if query:
        projects = projects.filter(
            Q(title__icontains=query) | Q(category__icontains=query)
            | Q(tags__icontains=query) | Q(description_markdown__icontains=query)
        )
    if category:
        projects = projects.filter(category=category)
    if sort == "newest":
        projects = projects.order_by("-year", "-created_at")
    elif sort == "title":
        projects = projects.order_by("title")
    else:
        projects = projects.order_by("-is_featured", "sort_order", "-updated_at")
    categories = sorted({p.category.strip() for p in Project.objects.filter(is_published=True, category__gt="")})
    return render(request, "portfolio/work.html", {
        "profile": get_profile(),
        "projects": projects,
        "query": query,
        "category": category,
        "sort": sort,
        "categories": categories,
    })


def project_detail(request, slug):
    project = get_object_or_404(Project, slug=slug, is_published=True)
    bump_views(request, project)
    images = project.images.all()
    related = Project.objects.filter(is_published=True).exclude(pk=project.pk)
    if project.category:
        related = related.filter(category=project.category) | related.filter(tags__icontains=project.tags[:40])
    related = related.distinct().order_by("-is_featured", "sort_order")[:3]
    ordered = list(Project.objects.filter(is_published=True).order_by("sort_order", "-updated_at"))
    index = next((i for i, item in enumerate(ordered) if item.pk == project.pk), -1)
    previous = ordered[index - 1] if index > 0 else None
    next_project = ordered[index + 1] if 0 <= index < len(ordered) - 1 else None
    return render(request, "portfolio/project_detail.html", {
        "profile": get_profile(),
        "project": project,
        "images": images,
        "related": related,
        "previous": previous,
        "next_project": next_project,
    })


def about(request):
    return render(request, "portfolio/about.html", {
        "profile": get_profile(),
        "experiences": Experience.objects.all(),
        "education": Education.objects.all(),
        "certifications": Certification.objects.all(),
        "skills": grouped_skills(),
        "testimonials": Testimonial.objects.filter(is_published=True)[:3],
        "services": Service.objects.filter(is_visible=True),
    })


def writing_index(request):
    posts = Post.objects.filter(is_published=True)
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    tag = request.GET.get("tag", "").strip()
    if query:
        posts = posts.filter(Q(title__icontains=query) | Q(excerpt__icontains=query) | Q(content_markdown__icontains=query))
    if category:
        posts = posts.filter(category__slug=category)
    if tag:
        posts = posts.filter(tags__icontains=tag)
    posts = posts.order_by("-is_featured", "-published_at", "-created_at")
    categories = PostCategory.objects.annotate(total=Count("posts")).filter(total__gt=0)
    all_tags = sorted({t for post in Post.objects.filter(is_published=True) for t in post.tag_list})
    return render(request, "portfolio/writing.html", {
        "profile": get_profile(),
        "posts": posts,
        "featured": Post.objects.filter(is_published=True, is_featured=True).first(),
        "query": query,
        "category": category,
        "tag": tag,
        "categories": categories,
        "all_tags": all_tags,
    })


def post_detail(request, slug):
    post = get_object_or_404(Post, slug=slug, is_published=True)
    bump_views(request, post)
    html, toc, headings = render_markdown_with_toc(post.content_markdown)
    related = Post.objects.filter(is_published=True).exclude(pk=post.pk)
    if post.category_id:
        related = related.filter(category_id=post.category_id)
    related = related.order_by("-published_at")[:3]
    return render(request, "portfolio/post_detail.html", {
        "profile": get_profile(),
        "post": post,
        "content_html": html,
        "toc": toc,
        "headings": headings,
        "related": related,
    })


def contact(request):
    success = False
    if request.method == "POST":
        if rate_limited(request, "contact", 5, 3600):
            messages.error(request, "Too many messages sent recently. Please try again later.")
        else:
            form = ContactForm(request.POST)
            if form.is_valid():
                message = ContactMessage.objects.create(
                    name=form.cleaned_data["name"],
                    email=form.cleaned_data["email"],
                    subject=form.cleaned_data["subject"],
                    message=form.cleaned_data["message"],
                    ip_hash=hash_ip(client_ip(request)),
                )
                site = get_site()
                if site.email_notifications and site.contact_email:
                    try:
                        send_mail(
                            f"New portfolio message: {message.subject or message.name}",
                            f"{message.name} <{message.email}>\n\n{message.message}",
                            settings.DEFAULT_FROM_EMAIL,
                            [site.contact_email],
                            fail_silently=True,
                        )
                    except Exception:
                        pass
                log_action(request, "contact_message", f"from {message.name}")
                if request.headers.get("x-requested-with") == "XMLHttpRequest":
                    return JsonResponse({"ok": True, "message": "Thanks — your message is on its way."})
                messages.success(request, "Thanks — your message is on its way.")
                return redirect("portfolio:contact")
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({"ok": False, "errors": form.errors}, status=400)
    else:
        form = ContactForm()
    return render(request, "portfolio/contact.html", {
        "profile": get_profile(),
        "form": form,
        "faqs": FAQ.objects.filter(is_visible=True),
    })


@require_POST
def subscribe(request):
    if rate_limited(request, "subscribe", 8, 3600):
        return JsonResponse({"ok": False, "error": "Too many attempts. Try again later."}, status=429)
    form = NewsletterForm(request.POST)
    if not form.is_valid():
        error = next(iter(form.errors.values()))[0] if form.errors else "Invalid email."
        return JsonResponse({"ok": False, "error": str(error)}, status=400)
    subscriber, created = NewsletterSubscriber.objects.get_or_create(
        email=form.cleaned_data["email"].lower()
    )
    if not created and not subscriber.is_active:
        subscriber.is_active = True
        subscriber.save(update_fields=["is_active"])
    return JsonResponse({"ok": True, "message": "You're on the list." if created else "You're already subscribed."})


def unsubscribe(request, token):
    subscriber = get_object_or_404(NewsletterSubscriber, unsubscribe_token=token)
    subscriber.is_active = False
    subscriber.save(update_fields=["is_active"])
    return render(request, "portfolio/simple_message.html", {
        "profile": get_profile(),
        "title": "Unsubscribed",
        "message": f"{subscriber.email} will no longer receive updates.",
    })


def search(request):
    query = request.GET.get("q", "").strip()
    results = []
    if query:
        for project in Project.objects.filter(is_published=True).filter(
            Q(title__icontains=query) | Q(tags__icontains=query) | Q(description_markdown__icontains=query)
        )[:20]:
            results.append({
                "type": "Project", "title": project.title, "url": project.get_absolute_url(),
                "description": strip_tags(project.description_html)[:140],
            })
        for post in Post.objects.filter(is_published=True).filter(
            Q(title__icontains=query) | Q(excerpt__icontains=query) | Q(content_markdown__icontains=query)
        )[:20]:
            results.append({
                "type": "Writing", "title": post.title, "url": post.get_absolute_url(),
                "description": post.excerpt,
            })
    return render(request, "portfolio/search.html", {
        "profile": get_profile(), "query": query, "results": results,
    })


@require_GET
def search_api(request):
    query = request.GET.get("q", "").strip()[:80]
    items = []
    if len(query) >= 2:
        for project in Project.objects.filter(is_published=True, title__icontains=query)[:5]:
            items.append({"type": "Work", "title": project.title, "url": project.get_absolute_url()})
        for post in Post.objects.filter(is_published=True, title__icontains=query)[:5]:
            items.append({"type": "Writing", "title": post.title, "url": post.get_absolute_url()})
        for label, url in (
            ("Selected work", reverse("portfolio:work")),
            ("About", reverse("portfolio:about")),
            ("Writing", reverse("portfolio:writing")),
            ("Contact", reverse("portfolio:contact")),
        ):
            if label.lower().startswith(query.lower()):
                items.append({"type": "Page", "title": label, "url": url})
    return JsonResponse({"items": items[:10]})


@require_GET
def sitemap(request):
    base = request.build_absolute_uri("/").rstrip("/")
    urls = [reverse(name) for name in ("portfolio:home", "portfolio:work", "portfolio:about", "portfolio:writing", "portfolio:contact")]
    urls += [p.get_absolute_url() for p in Project.objects.filter(is_published=True)]
    urls += [p.get_absolute_url() for p in Post.objects.filter(is_published=True)]
    last = timezone.now().strftime("%Y-%m-%d")
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    xml += [f"<url><loc>{base}{path}</loc><lastmod>{last}</lastmod></url>" for path in urls]
    xml.append("</urlset>")
    return HttpResponse("\n".join(xml), content_type="application/xml")


@require_GET
def robots(request):
    base = request.build_absolute_uri("/").rstrip("/")
    return HttpResponse(
        f"User-agent: *\nAllow: /\nDisallow: /studio/\nDisallow: /django-admin/\nSitemap: {base}/sitemap.xml\n",
        content_type="text/plain",
    )


@require_GET
def writing_feed(request):
    base = request.build_absolute_uri("/").rstrip("/")
    profile = PortfolioProfile.objects.filter(pk=1).first()
    feed_title = f"Writing — {profile.name}" if profile else "Writing"
    items = []
    for post in Post.objects.filter(is_published=True).order_by("-published_at")[:20]:
        url = base + post.get_absolute_url()
        items.append(
            "<item>"
            f"<title>{escape(post.title)}</title>"
            f"<link>{escape(url)}</link>"
            f"<guid isPermaLink='true'>{escape(url)}</guid>"
            f"<description>{escape(post.excerpt or post.title)}</description>"
            f"<pubDate>{post.published_at.strftime('%a, %d %b %Y %H:%M:%S +0000') if post.published_at else ''}</pubDate>"
            "</item>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0"><channel>'
        f"<title>{escape(feed_title)}</title>"
        f"<link>{escape(base + reverse('portfolio:writing'))}</link>"
        "<description>Notes on software, design, and craft.</description>"
        + "".join(items) + "</channel></rss>"
    )
    return HttpResponse(xml, content_type="application/rss+xml")


@require_GET
def health(request):
    return JsonResponse({"status": "ok"})


@require_GET
def favicon(request):
    initials = "YN"
    profile = PortfolioProfile.objects.filter(pk=1).only("name").first()
    if profile:
        initials = "".join(part[0] for part in profile.name.split()[:2]).upper() or "YN"
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        '<rect width="32" height="32" rx="7" fill="#080c16"/>'
        f'<text x="16" y="22" text-anchor="middle" font-family="monospace" font-size="14" fill="#22d3ee">{escape(initials)}</text>'
        "</svg>"
    )
    return HttpResponse(svg, content_type="image/svg+xml")


# ---------------------------------------------------------------------------
# Authentication and 2FA
# ---------------------------------------------------------------------------

class StaffLoginView(LoginView):
    template_name = "portfolio/login.html"
    redirect_authenticated_user = False

    def form_valid(self, form):
        user = form.get_user()
        if not user.is_staff or not user.is_active:
            form.add_error(None, "This account does not have portfolio access.")
            return self.form_invalid(form)
        self.request.session.pop("otp_verified", None)
        response = super().form_valid(form)
        security = StaffProfile.objects.filter(user=user).first()
        if security and security.two_factor_enabled:
            return redirect("portfolio:two_factor")
        return response


@require_POST
def logout_view(request):
    logout(request)
    return redirect("portfolio:home")


@staff_member_required(login_url="portfolio:login")
def two_factor_verify(request):
    security = getattr(request, "_portfolio_security", None) or StaffProfile.objects.filter(user=request.user).first()
    if not security or not security.two_factor_enabled:
        return redirect("portfolio:dashboard")
    if request.method == "POST":
        lock_key = f"portfolio:otp-lock:{request.user.pk}"
        if cache.get(lock_key):
            messages.error(request, "Too many failed codes. Try again in 15 minutes.")
            return redirect("portfolio:two_factor")
        form = TwoFactorVerifyForm(request.POST)
        if form.is_valid() and pyotp.TOTP(security.two_factor_secret).verify(form.cleaned_data["code"], valid_window=1):
            request.session["otp_verified"] = True
            cache.delete(f"portfolio:otp-fail:{request.user.pk}")
            log_action(request, "two_factor_verified")
            target = request.POST.get("next", "") or request.GET.get("next", "")
            if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
                return redirect(target)
            return redirect("portfolio:dashboard")
        fail_key = f"portfolio:otp-fail:{request.user.pk}"
        attempts = cache.get(fail_key, 0) + 1
        cache.set(fail_key, attempts, 900)
        if attempts >= 5:
            cache.set(lock_key, True, 900)
        form.add_error(None, "That code is not valid or has expired.")
    else:
        form = TwoFactorVerifyForm()
    return render(request, "portfolio/two_factor.html", {"form": form, "mode": "verify"})


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def two_factor_setup(request):
    security, _ = StaffProfile.objects.get_or_create(user=request.user)
    if security.two_factor_enabled:
        return redirect("portfolio:dashboard")
    secret = request.session.get("otp_setup_secret") or pyotp.random_base32()
    request.session["otp_setup_secret"] = secret
    uri = pyotp.TOTP(secret).provisioning_uri(name=request.user.email or request.user.username, issuer_name="Portfolio Studio")
    qr_image = qrcode.make(uri)
    buffer = io.BytesIO()
    qr_image.save(buffer, format="PNG")
    qr_data = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()

    if request.method == "POST" and "disable" not in request.POST:
        form = TwoFactorVerifyForm(request.POST)
        if form.is_valid() and pyotp.TOTP(secret).verify(form.cleaned_data["code"], valid_window=1):
            security.two_factor_secret = secret
            security.two_factor_enabled = True
            security.save()
            request.session.pop("otp_setup_secret", None)
            request.session["otp_verified"] = True
            log_action(request, "two_factor_enabled")
            messages.success(request, "Two-factor authentication is enabled.")
            return redirect("portfolio:dashboard")
        form.add_error(None, "That code did not match. Check the time on your device.")
    else:
        form = TwoFactorVerifyForm()
    return render(request, "portfolio/two_factor.html", {
        "form": form, "mode": "setup", "secret": secret, "qr_data": qr_data, "provisioning_uri": uri,
    })


@staff_member_required(login_url="portfolio:login")
@require_POST
def two_factor_disable(request):
    security = getattr(request, "_portfolio_security", None) or StaffProfile.objects.filter(user=request.user).first()
    if security:
        form = TwoFactorVerifyForm(request.POST)
        if form.is_valid() and security.two_factor_secret and pyotp.TOTP(security.two_factor_secret).verify(form.cleaned_data["code"], valid_window=1):
            security.two_factor_enabled = False
            security.two_factor_secret = ""
            security.save()
            log_action(request, "two_factor_disabled")
            messages.success(request, "Two-factor authentication is disabled.")
        else:
            messages.error(request, "Invalid code. Two-factor authentication remains enabled.")
    return redirect("portfolio:dashboard")


# ---------------------------------------------------------------------------
# Studio
# ---------------------------------------------------------------------------

@staff_member_required(login_url="portfolio:login")
def dashboard(request):
    profile = get_profile()
    today = timezone.now()
    view_days = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        view_days.append({
            "label": day.strftime("%a"),
            "count": PageView.objects.filter(created_at__date=day.date()).count(),
        })
    return render(request, "portfolio/dashboard.html", {
        "profile": profile,
        "site": get_site(),
        "projects": Project.objects.all(),
        "posts": Post.objects.all()[:6],
        "published_count": Project.objects.filter(is_published=True).count(),
        "draft_count": Project.objects.filter(is_published=False).count(),
        "post_count": Post.objects.filter(is_published=True).count(),
        "message_count": ContactMessage.objects.count(),
        "unread_messages": ContactMessage.objects.filter(is_read=False).count(),
        "subscriber_count": NewsletterSubscriber.objects.filter(is_active=True).count(),
        "total_views": PageView.objects.count(),
        "view_days": view_days,
        "max_views": max((d["count"] for d in view_days), default=1) or 1,
        "recent_messages": ContactMessage.objects.all()[:5],
        "recent_activity": AuditLog.objects.all()[:6],
    })


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def profile_edit(request):
    profile = get_profile()
    form = PortfolioProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_action(request, "profile_updated")
        messages.success(request, "Profile updated.")
        return redirect("portfolio:dashboard")
    return render(request, "portfolio/profile_form.html", {"form": form, "profile": profile})


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def settings_edit(request):
    site = get_site()
    form = SiteSettingsForm(request.POST or None, request.FILES or None, instance=site)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_action(request, "site_settings_updated")
        messages.success(request, "Site settings updated.")
        return redirect("portfolio:settings_edit")
    return render(request, "portfolio/studio/settings_form.html", {"form": form, "site": site})


@staff_member_required(login_url="portfolio:login")
def project_list(request):
    return render(request, "portfolio/studio/projects.html", {
        "projects": Project.objects.all(), "profile": get_profile(),
    })


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def project_create(request):
    form = ProjectForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        project = form.save()
        log_action(request, "project_created", project.title)
        messages.success(request, "Project created.")
        return redirect("portfolio:project_list")
    return render(request, "portfolio/project_form.html", {"form": form, "is_new": True})


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    form = ProjectForm(request.POST or None, request.FILES or None, instance=project)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_action(request, "project_updated", project.title)
        messages.success(request, "Project updated.")
        return redirect("portfolio:project_list")
    return render(request, "portfolio/project_form.html", {"form": form, "project": project, "images": project.images.all()})


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.method == "POST":
        title = project.title
        project.delete()
        log_action(request, "project_deleted", title)
        messages.success(request, "Project deleted.")
        return redirect("portfolio:project_list")
    return render(request, "portfolio/project_confirm_delete.html", {"project": project})


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def gallery(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.method == "POST":
        form = ProjectImageForm(request.POST, request.FILES)
        if form.is_valid():
            image = form.save(commit=False)
            image.project = project
            image.save()
            log_action(request, "gallery_image_added", project.title)
            messages.success(request, "Image added to gallery.")
            return redirect("portfolio:gallery", pk=pk)
    else:
        form = ProjectImageForm()
    return render(request, "portfolio/studio/gallery.html", {
        "project": project, "images": project.images.all(), "form": form,
    })


@staff_member_required(login_url="portfolio:login")
@require_POST
def gallery_image_delete(request, pk):
    image = get_object_or_404(ProjectImage, pk=pk)
    project_pk = image.project_id
    image.delete()
    log_action(request, "gallery_image_deleted")
    messages.success(request, "Image removed.")
    return redirect("portfolio:gallery", pk=project_pk)


@staff_member_required(login_url="portfolio:login")
def post_list(request):
    return render(request, "portfolio/studio/posts.html", {"posts": Post.objects.all()})


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def post_create(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        post = form.save()
        log_action(request, "post_created", post.title)
        messages.success(request, "Article created.")
        return redirect("portfolio:post_list")
    return render(request, "portfolio/studio/post_form.html", {"form": form, "is_new": True})


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_action(request, "post_updated", post.title)
        messages.success(request, "Article updated.")
        return redirect("portfolio:post_list")
    return render(request, "portfolio/studio/post_form.html", {"form": form, "post": post})


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.method == "POST":
        title = post.title
        post.delete()
        log_action(request, "post_deleted", title)
        messages.success(request, "Article deleted.")
        return redirect("portfolio:post_list")
    return render(request, "portfolio/studio/post_confirm_delete.html", {"post": post})


@staff_member_required(login_url="portfolio:login")
def messages_inbox(request):
    queryset = ContactMessage.objects.all()
    state = request.GET.get("state", "all")
    if state == "unread":
        queryset = queryset.filter(is_read=False)
    elif state == "read":
        queryset = queryset.filter(is_read=True)
    return render(request, "portfolio/studio/messages.html", {
        "messages": queryset, "state": state,
        "unread_count": ContactMessage.objects.filter(is_read=False).count(),
    })


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def message_detail(request, pk):
    message = get_object_or_404(ContactMessage, pk=pk)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "delete":
            message.delete()
            messages.success(request, "Message deleted.")
            return redirect("portfolio:messages")
        if action == "toggle":
            message.is_read = not message.is_read
            message.save(update_fields=["is_read"])
    elif not message.is_read:
        message.is_read = True
        message.save(update_fields=["is_read"])
    return render(request, "portfolio/studio/message_detail.html", {"message": message})


@staff_member_required(login_url="portfolio:login")
@require_POST
def message_delete(request, pk):
    get_object_or_404(ContactMessage, pk=pk).delete()
    messages.success(request, "Message deleted.")
    return redirect("portfolio:messages")


@staff_member_required(login_url="portfolio:login")
@require_GET
def messages_export(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="portfolio-messages.csv"'
    writer = csv.writer(response)
    writer.writerow(["Date", "Name", "Email", "Subject", "Message", "Read"])
    for item in ContactMessage.objects.all():
        writer.writerow([
            item.created_at.strftime("%Y-%m-%d %H:%M"), item.name, item.email,
            item.subject, item.message, "yes" if item.is_read else "no",
        ])
    log_action(request, "messages_exported")
    return response


@staff_member_required(login_url="portfolio:login")
def subscribers(request):
    return render(request, "portfolio/studio/subscribers.html", {
        "subscribers": NewsletterSubscriber.objects.all(),
    })


@staff_member_required(login_url="portfolio:login")
@require_POST
def subscriber_delete(request, pk):
    get_object_or_404(NewsletterSubscriber, pk=pk).delete()
    messages.success(request, "Subscriber removed.")
    return redirect("portfolio:subscribers")


@staff_member_required(login_url="portfolio:login")
@require_GET
def subscribers_export(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="portfolio-subscribers.csv"'
    writer = csv.writer(response)
    writer.writerow(["Email", "Subscribed", "Active"])
    for item in NewsletterSubscriber.objects.all():
        writer.writerow([item.email, item.created_at.strftime("%Y-%m-%d"), "yes" if item.is_active else "no"])
    return response


def _media_files():
    root = Path(settings.MEDIA_ROOT)
    files = []
    if not root.exists():
        return files
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".pdf", ".docx"}:
            relative = path.relative_to(root).as_posix()
            files.append({
                "name": path.name,
                "path": relative,
                "url": default_storage.url(relative),
                "size": path.stat().st_size,
                "modified": timezone.datetime.fromtimestamp(path.stat().st_mtime, tz=dt_timezone.utc),
            })
    return sorted(files, key=lambda item: item["modified"], reverse=True)[:300]


@staff_member_required(login_url="portfolio:login")
@require_http_methods(["GET", "POST"])
def media_library(request):
    if request.method == "POST":
        upload = request.FILES.get("file")
        if not upload:
            messages.error(request, "Choose a file to upload.")
        else:
            from .models import validate_portfolio_image, validate_resume
            try:
                extension = "." + upload.name.rsplit(".", 1)[-1].lower()
                if extension in {".jpg", ".jpeg", ".png", ".webp"}:
                    validate_portfolio_image(upload)
                elif extension in {".pdf", ".docx"}:
                    validate_resume(upload)
                else:
                    raise ValueError("Unsupported file type. Use an image, PDF, or DOCX.")
                upload.seek(0)
                name = default_storage.save(f"portfolio/library/{uuid.uuid4().hex}{extension}", upload)
                log_action(request, "media_uploaded", name)
                messages.success(request, "File uploaded.")
            except Exception as error:
                messages.error(request, str(error))
        return redirect("portfolio:media")
    return render(request, "portfolio/studio/media.html", {"files": _media_files()})


@staff_member_required(login_url="portfolio:login")
@require_POST
def media_delete(request):
    relative = request.POST.get("path", "")
    root = Path(settings.MEDIA_ROOT).resolve()
    target = (root / relative).resolve()
    if relative and target.is_relative_to(root) and target.is_file() and default_storage.exists(relative):
        default_storage.delete(relative)
        log_action(request, "media_deleted", relative)
        messages.success(request, "File deleted.")
    else:
        messages.error(request, "That file could not be deleted.")
    return redirect("portfolio:media")


@staff_member_required(login_url="portfolio:login")
def analytics(request):
    days = []
    today = timezone.now()
    for offset in range(29, -1, -1):
        day = today - timedelta(days=offset)
        days.append({"label": day.strftime("%b %d"), "count": PageView.objects.filter(created_at__date=day.date()).count()})
    return render(request, "portfolio/studio/analytics.html", {
        "days": days,
        "max_count": max((d["count"] for d in days), default=1) or 1,
        "total": sum(d["count"] for d in days),
        "top_paths": PageView.objects.values("path").annotate(total=Count("path")).order_by("-total")[:10],
    })


@staff_member_required(login_url="portfolio:login")
def audit_view(request):
    return render(request, "portfolio/studio/audit.html", {"entries": AuditLog.objects.all()[:100]})


@staff_member_required(login_url="portfolio:login")
def security_view(request):
    profile = getattr(request, "_portfolio_security", None) or StaffProfile.objects.filter(user=request.user).first()
    return render(request, "portfolio/studio/security.html", {"security": profile})


# ---------------------------------------------------------------------------
# Editor helpers
# ---------------------------------------------------------------------------

@staff_member_required(login_url="portfolio:login")
@require_POST
def markdown_preview(request):
    source = request.POST.get("markdown", "")
    if len(source) > 60_000:
        return JsonResponse({"error": "Markdown exceeds 60,000 characters."}, status=400)
    return JsonResponse({"html": render_markdown(source)})


@staff_member_required(login_url="portfolio:login")
@require_POST
def markdown_image_upload(request):
    form = MarkdownImageUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        error = next(iter(form.errors.values()))[0] if form.errors else "Invalid image."
        return JsonResponse({"error": str(error)}, status=400)
    image = form.cleaned_data["image"]
    suffix = "." + image.image.format.lower().replace("jpeg", "jpg")
    relative_name = default_storage.save(f"portfolio/inline/{uuid.uuid4().hex}{suffix}", image)
    return JsonResponse({"url": default_storage.url(relative_name)})
