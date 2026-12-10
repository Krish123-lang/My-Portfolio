from django.contrib import admin
from django.utils.html import format_html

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
    SocialLink,
    StaffProfile,
    Testimonial,
)


admin.site.site_header = "Portfolio Studio"
admin.site.site_title = "Portfolio Studio"
admin.site.index_title = "Content control room"


class ThumbnailMixin:
    def thumbnail(self, obj):
        image = getattr(obj, "cover_image", None) or getattr(obj, "portrait", None) or getattr(obj, "image", None)
        if image and hasattr(image, "url"):
            return format_html('<img src="{}" width="46" height="34" style="object-fit:cover;border-radius:3px">', image.url)
        return format_html('<span style="color:#94a3b8;font-size:10px">—</span>')
    thumbnail.short_description = "Image"


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 1
    fields = ("image", "caption", "alt_text", "sort_order")
    verbose_name = "gallery image"


@admin.register(Project)
class ProjectAdmin(ThumbnailMixin, admin.ModelAdmin):
    list_display = ("thumbnail", "title", "category", "status", "is_published", "is_featured", "views", "sort_order")
    list_editable = ("is_published", "is_featured", "sort_order", "status")
    list_filter = ("is_published", "is_featured", "status", "category")
    search_fields = ("title", "description_markdown", "tags", "client")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [ProjectImageInline]
    readonly_fields = ("views", "created_at", "updated_at")
    fieldsets = (
        ("Basics", {"fields": ("title", "slug", "category", "tags", "status")}),
        ("Summary", {"fields": ("description_markdown", "cover_image")}),
        ("Case study", {"fields": ("client", "role", "year", "duration", "challenge_markdown", "approach_markdown", "outcome_markdown")}),
        ("Links", {"fields": ("external_url", "repo_url")}),
        ("Publishing", {"fields": ("is_published", "is_featured", "sort_order", "views", "created_at", "updated_at")}),
    )


@admin.register(ProjectImage)
class ProjectImageAdmin(ThumbnailMixin, admin.ModelAdmin):
    list_display = ("thumbnail", "project", "caption", "sort_order")
    search_fields = ("caption", "project__title")
    autocomplete_fields = ("project",)


@admin.register(Post)
class PostAdmin(ThumbnailMixin, admin.ModelAdmin):
    list_display = ("thumbnail", "title", "category", "is_published", "is_featured", "views", "published_at")
    list_editable = ("is_published", "is_featured")
    list_filter = ("is_published", "is_featured", "category")
    search_fields = ("title", "excerpt", "content_markdown", "tags")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("category",)
    readonly_fields = ("views", "created_at", "updated_at")
    fieldsets = (
        ("Article", {"fields": ("title", "slug", "excerpt", "content_markdown", "cover_image")}),
        ("Organise", {"fields": ("category", "tags", "published_at")}),
        ("Publishing", {"fields": ("is_published", "is_featured", "views", "created_at", "updated_at")}),
    )


@admin.register(PostCategory)
class PostCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(PortfolioProfile)
class PortfolioProfileAdmin(ThumbnailMixin, admin.ModelAdmin):
    list_display = ("thumbnail", "name", "role", "email", "updated_at")
    readonly_fields = ("updated_at",)
    fieldsets = (
        ("Identity", {"fields": ("name", "role", "tagline", "hero_headline", "availability", "experience_years", "location", "portrait")}),
        ("Contact", {"fields": ("email", "phone", "github_url", "linkedin_url", "website_url", "contact_note")}),
        ("Content", {"fields": ("about_markdown", "skills", "languages", "signature_phrase", "resume")}),
        ("Meta", {"fields": ("updated_at",)}),
    )


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ("site_title", "theme", "maintenance_mode", "email_notifications", "updated_at")
    readonly_fields = ("updated_at",)
    fieldsets = (
        ("Identity & SEO", {"fields": ("site_title", "meta_description", "hero_kicker", "og_image")}),
        ("Appearance", {"fields": ("theme", "services_intro")}),
        ("Contact & deliverability", {"fields": ("contact_email", "email_notifications", "enable_newsletter")}),
        ("Integrations", {"fields": ("analytics_id", "maintenance_mode", "updated_at")}),
    )


@admin.register(SocialLink)
class SocialLinkAdmin(admin.ModelAdmin):
    list_display = ("label", "icon", "url", "sort_order", "is_visible")
    list_editable = ("sort_order", "is_visible")
    list_filter = ("is_visible", "icon")
    search_fields = ("label", "url")


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "icon", "sort_order", "is_visible")
    list_editable = ("sort_order", "is_visible")
    search_fields = ("title", "description")


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ("role", "company", "start_date", "end_date", "is_current", "sort_order")
    list_editable = ("is_current", "sort_order")
    search_fields = ("role", "company", "description_markdown")


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("school", "degree", "year_range", "sort_order")
    search_fields = ("school", "degree", "field_of_study")


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ("name", "issuer", "issue_year", "sort_order")
    search_fields = ("name", "issuer")


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "proficiency", "sort_order")
    list_editable = ("proficiency", "sort_order")
    list_filter = ("category",)
    search_fields = ("name",)


@admin.register(Testimonial)
class TestimonialAdmin(ThumbnailMixin, admin.ModelAdmin):
    list_display = ("thumbnail", "client_name", "company", "rating", "is_published", "sort_order")
    list_editable = ("is_published", "sort_order", "rating")
    list_filter = ("is_published", "rating")
    search_fields = ("client_name", "company", "quote")


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "sort_order", "is_visible")
    list_editable = ("sort_order", "is_visible")
    search_fields = ("question", "answer")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "is_read", "created_at")
    list_editable = ("is_read",)
    list_filter = ("is_read", "created_at")
    search_fields = ("name", "email", "subject", "message")
    readonly_fields = ("name", "email", "subject", "message", "ip_hash", "created_at")


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "is_active", "created_at")
    list_editable = ("is_active",)
    list_filter = ("is_active",)
    search_fields = ("email",)
    readonly_fields = ("unsubscribe_token",)


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "two_factor_enabled", "created_at")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("two_factor_secret", "created_at")


@admin.register(PageView)
class PageViewAdmin(admin.ModelAdmin):
    list_display = ("path", "created_at")
    date_hierarchy = "created_at"
    search_fields = ("path",)
    readonly_fields = ("path", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("user", "action", "detail", "created_at")
    search_fields = ("action", "detail", "user__username")
    date_hierarchy = "created_at"
    readonly_fields = ("user", "action", "detail", "created_at")

    def has_add_permission(self, request):
        return False
