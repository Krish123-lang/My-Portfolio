import io
from io import BytesIO
from tempfile import TemporaryDirectory

import pyotp
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import (
    ContactMessage,
    NewsletterSubscriber,
    PageView,
    PortfolioProfile,
    Post,
    PostCategory,
    Project,
    ProjectImage,
    SiteSettings,
    StaffProfile,
    render_markdown,
    render_markdown_with_toc,
)


def png_file(name="image.png", size=(3, 3), color="cyan"):
    output = BytesIO()
    Image.new("RGB", size, color=color).save(output, format="PNG")
    return SimpleUploadedFile(name, output.getvalue(), content_type="image/png")


class PublicSiteTests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = get_user_model().objects.create_user(
            username="owner", password="a-long-test-password-482!", is_staff=True
        )
        self.member = get_user_model().objects.create_user(
            username="member", password="a-long-test-password-482!"
        )

    def test_home_renders_with_seeded_sections(self):
        response = self.client.get(reverse("portfolio:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "SELECTED WORK")
        self.assertContains(response, "WHAT I DO")
        self.assertContains(response, "THE TOOLKIT")
        self.assertContains(response, "GOOD QUESTIONS")
        self.assertContains(response, "data-command-palette")

    def test_home_hides_draft_projects(self):
        Project.objects.all().delete()
        Project.objects.create(title="Published system", description_markdown="A **clear** system.", is_published=True)
        Project.objects.create(title="Private draft", is_published=False)
        response = self.client.get(reverse("portfolio:home"))
        self.assertContains(response, "Published system")
        self.assertContains(response, "A clear system.")
        self.assertNotContains(response, "Private draft")

    def test_work_filters_by_query_and_category(self):
        Project.objects.all().delete()
        Project.objects.create(title="Alpha", category="Platform", is_published=True, tags="Python")
        Project.objects.create(title="Beta", category="Design", is_published=True, tags="React")
        response = self.client.get(reverse("portfolio:work"), {"q": "Python"})
        self.assertContains(response, "Alpha")
        self.assertNotContains(response, ">Beta<")
        response = self.client.get(reverse("portfolio:work"), {"category": "Design"})
        self.assertContains(response, "Beta")
        self.assertNotContains(response, ">Alpha<")

    def test_project_detail_hides_drafts_and_counts_views(self):
        project = Project.objects.create(title="Visible project", is_published=True)
        draft = Project.objects.create(title="Hidden project", is_published=False)
        response = self.client.get(project.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Visible project")
        project.refresh_from_db()
        self.assertEqual(project.views, 1)
        self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)

    def test_writing_and_post_detail(self):
        Post.objects.all().delete()
        category = PostCategory.objects.create(name="Notes", slug="notes")
        post = Post.objects.create(
            title="A public essay", excerpt="Short version", content_markdown="## Heading\n\nSome **content**.",
            is_published=True, category=category,
        )
        hidden = Post.objects.create(title="A private essay", is_published=False)
        self.assertContains(self.client.get(reverse("portfolio:writing")), "A public essay")
        self.assertNotContains(self.client.get(reverse("portfolio:writing")), "A private essay")
        response = self.client.get(post.get_absolute_url())
        self.assertContains(response, "<h2", html=False)
        self.assertContains(response, "Some <strong>content</strong>", html=False)
        self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 404)

    def test_health_and_favicon(self):
        self.assertEqual(self.client.get(reverse("portfolio:health")).json()["status"], "ok")
        response = self.client.get(reverse("portfolio:favicon"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("svg", response["Content-Type"])

    def test_sitemap_and_robots(self):
        self.assertEqual(self.client.get(reverse("portfolio:sitemap")).status_code, 200)
        self.assertIn("Sitemap:", self.client.get(reverse("portfolio:robots")).content.decode())
        self.assertIn("Disallow: /studio/", self.client.get(reverse("portfolio:robots")).content.decode())

    def test_writing_feed(self):
        response = self.client.get(reverse("portfolio:writing_feed"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("<rss", response.content.decode())
        self.assertIn("<item>", response.content.decode())

    def test_search_api_returns_matches(self):
        Project.objects.create(title="Unique searchable project", is_published=True)
        response = self.client.get(reverse("portfolio:search_api"), {"q": "searchable"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any("Unique searchable project" in item["title"] for item in response.json()["items"]))

    def test_security_headers_and_csrf_cookie(self):
        response = self.client.get(reverse("portfolio:home"))
        self.assertIn("Content-Security-Policy", response)
        self.assertIn("Permissions-Policy", response)
        self.assertIn("X-Frame-Options", response)
        self.assertIn("csrftoken", response.cookies)

    def test_maintenance_mode_hides_site_from_visitors(self):
        site = SiteSettings.objects.get(pk=1)
        site.maintenance_mode = True
        site.save(update_fields=["maintenance_mode"])
        self.assertEqual(self.client.get(reverse("portfolio:home")).status_code, 503)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("portfolio:home")).status_code, 200)
        site.maintenance_mode = False
        site.save(update_fields=["maintenance_mode"])

    def test_page_views_are_recorded_once_per_session(self):
        PageView.objects.all().delete()
        self.client.get(reverse("portfolio:about"))
        self.client.get(reverse("portfolio:about"))
        self.assertEqual(PageView.objects.filter(path="/about/").count(), 1)


class ContentSecurityTests(TestCase):
    def test_markdown_is_sanitized(self):
        rendered = render_markdown('<script>alert("x")</script>\n\n[bad](javascript:alert(1))\n\n**safe**')
        self.assertNotIn("<script", rendered)
        self.assertNotIn("javascript:", rendered)
        self.assertIn("<strong>safe</strong>", rendered)

    def test_markdown_toc_generates_headings(self):
        html, toc, headings = render_markdown_with_toc("## First\n\nText\n\n## Second\n\nMore")
        self.assertEqual(len(headings), 2)
        self.assertEqual(headings[0]["title"], "First")
        self.assertNotIn("<script", toc)

    def test_bad_image_upload_rejected(self):
        staff = get_user_model().objects.create_user(username="owner2", password="a-long-password-482!", is_staff=True)
        self.client.force_login(staff)
        response = self.client.post(
            reverse("portfolio:markdown_image_upload"),
            {"image": SimpleUploadedFile("payload.txt", b"not an image", content_type="text/plain")},
        )
        self.assertEqual(response.status_code, 400)

    def test_valid_inline_image_upload(self):
        staff = get_user_model().objects.create_user(username="owner3", password="a-long-password-482!", is_staff=True)
        self.client.force_login(staff)
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                reverse("portfolio:markdown_image_upload"), {"image": png_file()}
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn("/media/portfolio/inline/", response.json()["url"])

    def test_image_extension_matches_content(self):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            project = Project.objects.create(title="Image test", cover_image=png_file("untrusted.jpg"))
            self.assertTrue(project.cover_image.name.endswith(".png"))

    def test_markdown_preview_requires_staff(self):
        url = reverse("portfolio:markdown_preview")
        self.assertEqual(self.client.post(url, {"markdown": "**safe**"}).status_code, 302)
        staff = get_user_model().objects.create_user(username="owner4", password="a-long-password-482!", is_staff=True)
        self.client.force_login(staff)
        response = self.client.post(url, {"markdown": '<script>alert(1)</script>\n\n**safe**'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("<script", response.json()["html"])

    def test_repeated_bad_passwords_trigger_lockout(self):
        url = reverse("portfolio:login")
        get_user_model().objects.create_user(username="locked", password="a-long-password-482!", is_staff=True)
        for _ in range(5):
            self.client.post(url, {"username": "locked", "password": "wrong"})
        self.assertEqual(self.client.post(url, {"username": "locked", "password": "wrong"}).status_code, 429)


class ContactTests(TestCase):
    def setUp(self):
        cache.clear()
        ContactMessage.objects.all().delete()
        NewsletterSubscriber.objects.all().delete()

    def test_contact_form_creates_message(self):
        response = self.client.post(reverse("portfolio:contact"), {
            "name": "Ada", "email": "ada@example.com", "subject": "Hello",
            "message": "I have a project I would like to discuss in detail.",
            "website": "",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(ContactMessage.objects.filter(email="ada@example.com").exists())

    def test_contact_honeypot_and_min_length(self):
        self.client.post(reverse("portfolio:contact"), {
            "name": "Bot", "email": "bot@example.com", "message": "spam", "website": "filled"
        })
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.client.post(reverse("portfolio:contact"), {
            "name": "Short", "email": "short@example.com", "message": "hi", "website": ""
        })
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_contact_ajax_response(self):
        response = self.client.post(
            reverse("portfolio:contact"),
            {"name": "Ada", "email": "ada@example.com", "message": "A sufficiently long message.", "website": ""},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])

    def test_newsletter_subscribe_and_honeypot(self):
        response = self.client.post(reverse("portfolio:subscribe"), {"email": "reader@example.com", "website": ""})
        self.assertTrue(response.json()["ok"])
        self.assertTrue(NewsletterSubscriber.objects.filter(email="reader@example.com").exists())
        response = self.client.post(reverse("portfolio:subscribe"), {"email": "bot@example.com", "website": "spam"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(NewsletterSubscriber.objects.filter(email="bot@example.com").exists())


class StudioTests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = get_user_model().objects.create_user(
            username="studio-owner", password="a-long-password-482!", is_staff=True
        )
        self.member = get_user_model().objects.create_user(
            username="studio-member", password="a-long-password-482!"
        )

    def test_studio_requires_staff(self):
        response = self.client.get(reverse("portfolio:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.member)
        response = self.client.get(reverse("portfolio:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(reverse("portfolio:login")))

    def test_staff_can_edit_profile_and_settings(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("portfolio:profile_edit"), {
            "name": "Morgan Example", "role": "Principal Engineer", "tagline": "Systems with care.",
            "hero_headline": "I build dependable systems", "availability": "Open to projects",
            "experience_years": "20", "email": "morgan@example.com", "github_url": "",
            "linkedin_url": "", "website_url": "", "phone": "", "location": "Remote",
            "languages": "English", "signature_phrase": "With intention.",
            "about_markdown": "A **careful** builder.", "skills": "Django, SQLite",
            "contact_note": "Send a note.",
        })
        self.assertRedirects(response, reverse("portfolio:dashboard"))
        self.assertEqual(PortfolioProfile.objects.get(pk=1).name, "Morgan Example")
        response = self.client.post(reverse("portfolio:settings_edit"), {
            "site_title": "New title", "meta_description": "New description", "hero_kicker": "Builder",
            "services_intro": "", "theme": "violet", "contact_email": "hello@example.com",
            "analytics_id": "", "og_image": "",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(SiteSettings.objects.get(pk=1).theme, "violet")

    def test_project_create_edit_delete_and_gallery(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("portfolio:project_create"), {
            "title": "SQLite Portfolio", "category": "Product engineering",
            "description_markdown": "Fast, **clear**, dependable.", "tags": "Django, SQLite",
            "status": "shipped", "sort_order": "0", "is_published": "on",
        })
        project = Project.objects.get(title="SQLite Portfolio")
        self.assertRedirects(response, reverse("portfolio:project_list"))
        self.assertEqual(project.slug, "sqlite-portfolio")

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                reverse("portfolio:gallery", args=[project.pk]),
                {"image": png_file(), "caption": "Detail", "alt_text": "Detail", "sort_order": "0"},
            )
            self.assertEqual(response.status_code, 302)
            image = ProjectImage.objects.get(project=project)
            self.assertEqual(image.caption, "Detail")
            self.assertRedirects(
                self.client.post(reverse("portfolio:gallery_image_delete", args=[image.pk])),
                reverse("portfolio:gallery", args=[project.pk]),
            )

        self.assertRedirects(
            self.client.post(reverse("portfolio:project_delete", args=[project.pk])),
            reverse("portfolio:project_list"),
        )
        self.assertFalse(Project.objects.filter(pk=project.pk).exists())

    def test_post_crud(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("portfolio:post_create"), {
            "title": "A new article", "excerpt": "Summary", "content_markdown": "## Intro\n\nBody text.",
            "tags": "Python", "published_at": "2026-01-01T12:00", "is_published": "on",
        })
        post = Post.objects.get(title="A new article")
        self.assertRedirects(response, reverse("portfolio:post_list"))
        self.assertEqual(post.slug, "a-new-article")
        self.assertRedirects(
            self.client.post(reverse("portfolio:post_delete", args=[post.pk])),
            reverse("portfolio:post_list"),
        )

    def test_message_inbox_and_export(self):
        self.client.force_login(self.staff)
        message = ContactMessage.objects.create(
            name="Ada", email="ada@example.com", subject="Question", message="A long enough message here."
        )
        self.assertContains(self.client.get(reverse("portfolio:messages")), "Ada")
        response = self.client.get(reverse("portfolio:message_detail", args=[message.pk]))
        self.assertEqual(response.status_code, 200)
        message.refresh_from_db()
        self.assertTrue(message.is_read)
        csv_response = self.client.get(reverse("portfolio:messages_export"))
        self.assertEqual(csv_response.status_code, 200)
        self.assertIn("Ada", csv_response.content.decode())

    def test_media_upload_and_path_traversal_blocked(self):
        self.client.force_login(self.staff)
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(reverse("portfolio:media"), {"file": png_file("library.png")})
            self.assertEqual(response.status_code, 302)
            uploaded = default_storage.listdir("portfolio/library")[1][0]
            response = self.client.post(reverse("portfolio:media_delete"), {"path": "../secrets.txt"})
            self.assertEqual(response.status_code, 302)
            self.assertTrue(default_storage.exists(f"portfolio/library/{uploaded}"))

    def test_studio_support_pages(self):
        self.client.force_login(self.staff)
        for name in ("analytics", "audit", "subscribers", "security", "media", "post_list", "project_list"):
            self.assertEqual(self.client.get(reverse(f"portfolio:{name}")).status_code, 200)


class TwoFactorTests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = get_user_model().objects.create_user(
            username="secure-owner", password="a-long-password-482!", is_staff=True
        )

    def test_enabled_two_factor_blocks_studio_until_verified(self):
        security = StaffProfile.objects.create(user=self.staff, two_factor_enabled=True, two_factor_secret=pyotp.random_base32())
        self.client.force_login(self.staff)
        response = self.client.get(reverse("portfolio:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("portfolio:two_factor"), response["Location"])

        response = self.client.post(
            reverse("portfolio:two_factor"), {"code": pyotp.TOTP(security.two_factor_secret).now()}
        )
        self.assertRedirects(response, reverse("portfolio:dashboard"))
        self.assertEqual(self.client.get(reverse("portfolio:dashboard")).status_code, 200)

    def test_setup_page_renders_qr_and_enables(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("portfolio:two_factor_setup"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data:image/png;base64,")
        secret = self.client.session["otp_setup_secret"]
        response = self.client.post(reverse("portfolio:two_factor_setup"), {"code": pyotp.TOTP(secret).now()})
        self.assertRedirects(response, reverse("portfolio:dashboard"))
        self.assertTrue(StaffProfile.objects.get(user=self.staff).two_factor_enabled)
