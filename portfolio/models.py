import hashlib
import uuid

import bleach
import markdown
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.db import models
from django.utils.text import slugify
from PIL import Image, UnidentifiedImageError


MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_RESUME_BYTES = 10 * 1024 * 1024
MAX_IMAGE_DIMENSION = 6000
MAX_IMAGE_PIXELS = 25_000_000
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx"}


def validate_portfolio_image(upload):
    if not upload or not getattr(upload, "size", None):
        return
    if upload.size > MAX_IMAGE_BYTES:
        raise ValidationError("Image must be 5 MB or smaller.")
    try:
        upload.seek(0)
        with Image.open(upload) as image:
            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError("Upload a JPEG, PNG, or WebP image.")
            if image.width > MAX_IMAGE_DIMENSION or image.height > MAX_IMAGE_DIMENSION:
                raise ValidationError("Image dimensions must not exceed 6000 by 6000 pixels.")
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValidationError("Image must contain 25 megapixels or fewer.")
            image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValidationError("Upload a valid image file.") from error
    finally:
        upload.seek(0)


def validate_resume(upload):
    if not upload or not getattr(upload, "size", None):
        return
    extension = "." + upload.name.rsplit(".", 1)[-1].lower() if "." in upload.name else ""
    if extension not in ALLOWED_RESUME_EXTENSIONS:
        raise ValidationError("Upload a PDF or DOCX résumé.")
    if upload.size > MAX_RESUME_BYTES:
        raise ValidationError("Résumé must be 10 MB or smaller.")


def portfolio_image_path(instance, filename):
    if isinstance(instance, PortfolioProfile):
        field, folder = "portrait", "profile"
    elif isinstance(instance, Project):
        field, folder = "cover_image", "projects"
    elif isinstance(instance, ProjectImage):
        field, folder = "image", "projects/gallery"
    elif isinstance(instance, Post):
        field, folder = "cover_image", "posts"
    elif isinstance(instance, Testimonial):
        field, folder = "avatar", "testimonials"
    elif isinstance(instance, SiteSettings):
        field, folder = "og_image", "site"
    else:
        field, folder = None, "misc"

    upload = getattr(instance, field, None) if field else None
    image_file = getattr(upload, "file", None)
    image_format = None
    if image_file:
        try:
            image_file.seek(0)
            with Image.open(image_file) as image:
                image_format = image.format
        except (UnidentifiedImageError, OSError):
            pass
        finally:
            image_file.seek(0)
    extension = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}.get(image_format, ".jpg")
    return f"portfolio/{folder}/{uuid.uuid4().hex}{extension}"


def resume_upload_path(instance, filename):
    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ".pdf"
    return f"portfolio/resume/{uuid.uuid4().hex}{extension}"


BLEACH_TAGS = {
    "a", "blockquote", "br", "code", "del", "div", "em", "h1", "h2",
    "h3", "h4", "h5", "h6", "hr", "img", "li", "ol", "p", "pre",
    "span", "strong", "table", "tbody", "td", "th", "thead", "tr", "ul",
}
BLEACH_ATTRIBUTES = {
    "a": ["href", "title", "id"],
    "img": ["src", "alt", "title"],
    "code": ["class"],
    "pre": ["class"],
    "div": ["class", "id"],
    "span": ["class"],
    "h1": ["id"], "h2": ["id"], "h3": ["id"], "h4": ["id"],
    "th": ["align"], "td": ["align"],
}


def _clean_html(html):
    return bleach.clean(
        html,
        tags=BLEACH_TAGS,
        attributes=BLEACH_ATTRIBUTES,
        protocols={"http", "https", "mailto"},
        strip=True,
        strip_comments=True,
    )


def render_markdown(source):
    rendered = markdown.markdown(
        source or "",
        extensions=["extra", "sane_lists", "codehilite"],
        output_format="html",
    )
    return _clean_html(rendered)


def render_markdown_with_toc(source):
    converter = markdown.Markdown(
        extensions=["extra", "sane_lists", "codehilite", "toc"],
        extension_configs={"toc": {"permalink": False}},
        output_format="html",
    )
    rendered = converter.convert(source or "")
    toc = getattr(converter, "toc", "")
    headings = []
    for line in toc.splitlines():
        if '<a href="#' in line:
            anchor = line.split('<a href="#', 1)[1].split('"', 1)[0]
            title = line.split(">", 1)[1].split("</a>", 1)[0]
            headings.append({"anchor": anchor, "title": bleach.clean(title, tags=[], strip=True)})
    return _clean_html(rendered), _clean_html(toc), headings


def unique_slug(model, title, excluding_pk=None):
    base = slugify(title or "")[:100] or "item"
    candidate = base
    suffix = 2
    queryset = model.objects.all()
    if excluding_pk:
        queryset = queryset.exclude(pk=excluding_pk)
    while queryset.filter(slug=candidate).exists():
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class PortfolioProfile(models.Model):
    name = models.CharField(max_length=100, default="Your Name")
    role = models.CharField(max_length=120, default="Senior Software Engineer")
    tagline = models.CharField(max_length=260, default="Thoughtful software, built to last.")
    availability = models.CharField(max_length=120, default="Available for select projects")
    experience_years = models.PositiveSmallIntegerField(default=20)
    email = models.EmailField(blank=True)
    github_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    about_markdown = models.TextField(
        blank=True,
        validators=[MaxLengthValidator(30_000)],
        default="I build useful, dependable software with thoughtful teams.\n\nI care about clear systems, polished details, and products that hold up.",
    )
    skills = models.TextField(blank=True, default="Systems design, Python, Django, Cloud architecture")
    contact_note = models.CharField(
        max_length=180,
        blank=True,
        default="Open to thoughtful collaborations and select opportunities.",
    )
    portrait = models.ImageField(
        upload_to=portfolio_image_path,
        blank=True,
        validators=[validate_portfolio_image],
    )
    updated_at = models.DateTimeField(auto_now=True)

    # Extended identity and presentation fields.
    hero_headline = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=120, blank=True, default="Remote / worldwide")
    website_url = models.URLField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    resume = models.FileField(upload_to=resume_upload_path, blank=True, validators=[validate_resume])
    languages = models.CharField(max_length=200, blank=True, default="English, Spanish")
    signature_phrase = models.CharField(max_length=160, blank=True, default="Built with intention.")

    class Meta:
        verbose_name = "portfolio profile"
        verbose_name_plural = "portfolio profile"

    def __str__(self):
        return self.name

    @property
    def initials(self):
        return "".join(part[0] for part in self.name.split()[:2]).upper() or "YN"

    @property
    def skill_list(self):
        return [item.strip() for item in self.skills.replace("\n", ",").split(",") if item.strip()]

    @property
    def language_list(self):
        return [item.strip() for item in self.languages.replace("\n", ",").split(",") if item.strip()]

    @property
    def about_html(self):
        return render_markdown(self.about_markdown)

    @property
    def display_headline(self):
        return self.hero_headline or "I build digital products with clarity and care."


class SocialLink(TimeStampedModel):
    ICON_CHOICES = [
        ("github", "GitHub"),
        ("linkedin", "LinkedIn"),
        ("twitter", "X / Twitter"),
        ("instagram", "Instagram"),
        ("youtube", "YouTube"),
        ("dribbble", "Dribbble"),
        ("behance", "Behance"),
        ("globe", "Website"),
        ("mail", "Email"),
        ("code", "Code"),
    ]

    label = models.CharField(max_length=60)
    url = models.CharField(max_length=300, help_text="Full URL or mailto:address")
    icon = models.CharField(max_length=20, choices=ICON_CHOICES, default="globe")
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "label"]

    def __str__(self):
        return self.label


class Project(TimeStampedModel):
    STATUS_CHOICES = [
        ("shipped", "Shipped"),
        ("live", "Live"),
        ("prototype", "Prototype"),
        ("archived", "Archived"),
    ]

    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    category = models.CharField(max_length=120, blank=True)
    description_markdown = models.TextField(
        blank=True,
        validators=[MaxLengthValidator(20_000)],
    )
    tags = models.CharField(max_length=240, blank=True, help_text="Separate skills with commas.")
    cover_image = models.ImageField(
        upload_to=portfolio_image_path,
        blank=True,
        validators=[validate_portfolio_image],
    )
    external_url = models.URLField(blank=True, verbose_name="live URL")
    repo_url = models.URLField(blank=True, verbose_name="source URL")
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    client = models.CharField(max_length=120, blank=True)
    role = models.CharField(max_length=120, blank=True)
    year = models.PositiveSmallIntegerField(blank=True, null=True)
    duration = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="shipped")
    challenge_markdown = models.TextField(blank=True, validators=[MaxLengthValidator(12_000)])
    approach_markdown = models.TextField(blank=True, validators=[MaxLengthValidator(12_000)])
    outcome_markdown = models.TextField(blank=True, validators=[MaxLengthValidator(12_000)])
    views = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["sort_order", "-updated_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse("portfolio:project_detail", args=[self.slug])

    @property
    def tag_list(self):
        return [item.strip() for item in self.tags.split(",") if item.strip()]

    @property
    def description_html(self):
        return render_markdown(self.description_markdown)

    @property
    def description_plain(self):
        from django.utils.html import strip_tags
        return strip_tags(self.description_html)

    @property
    def challenge_html(self):
        return render_markdown(self.challenge_markdown)

    @property
    def approach_html(self):
        return render_markdown(self.approach_markdown)

    @property
    def outcome_html(self):
        return render_markdown(self.outcome_markdown)

    @property
    def has_case_study(self):
        return any([self.challenge_markdown, self.approach_markdown, self.outcome_markdown])

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Project, self.title)
        super().save(*args, **kwargs)


class ProjectImage(TimeStampedModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to=portfolio_image_path, validators=[validate_portfolio_image])
    caption = models.CharField(max_length=200, blank=True)
    alt_text = models.CharField(max_length=200, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "pk"]

    def __str__(self):
        return f"{self.project.title} / image {self.pk or 'new'}"


class Service(TimeStampedModel):
    ICON_CHOICES = [
        ("layers", "Layers"), ("bolt", "Bolt"), ("shield", "Shield"),
        ("spark", "Spark"), ("chart", "Chart"), ("code", "Code"),
        ("compass", "Compass"), ("cloud", "Cloud"),
    ]

    title = models.CharField(max_length=120)
    description = models.TextField(max_length=600, blank=True)
    icon = models.CharField(max_length=20, choices=ICON_CHOICES, default="layers")
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "title"]

    def __str__(self):
        return self.title


class Experience(TimeStampedModel):
    company = models.CharField(max_length=140)
    role = models.CharField(max_length=140)
    employment_type = models.CharField(max_length=60, blank=True, default="Full-time")
    location = models.CharField(max_length=120, blank=True)
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    is_current = models.BooleanField(default=False)
    description_markdown = models.TextField(blank=True, validators=[MaxLengthValidator(8_000)])
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-is_current", "-start_date", "sort_order"]

    def __str__(self):
        return f"{self.role} at {self.company}"

    @property
    def description_html(self):
        return render_markdown(self.description_markdown)


class Education(TimeStampedModel):
    school = models.CharField(max_length=160)
    degree = models.CharField(max_length=160, blank=True)
    field_of_study = models.CharField(max_length=160, blank=True)
    start_year = models.PositiveSmallIntegerField(blank=True, null=True)
    end_year = models.PositiveSmallIntegerField(blank=True, null=True)
    description = models.TextField(max_length=800, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-end_year", "sort_order"]

    def __str__(self):
        return f"{self.degree or 'Study'} — {self.school}"

    @property
    def year_range(self):
        if self.start_year and self.end_year:
            return f"{self.start_year} — {self.end_year}"
        return str(self.end_year or self.start_year or "")


class Certification(TimeStampedModel):
    name = models.CharField(max_length=160)
    issuer = models.CharField(max_length=140, blank=True)
    issue_year = models.PositiveSmallIntegerField(blank=True, null=True)
    credential_url = models.URLField(blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-issue_year", "sort_order"]

    def __str__(self):
        return self.name


class Skill(TimeStampedModel):
    CATEGORY_CHOICES = [
        ("language", "Languages"),
        ("framework", "Frameworks"),
        ("data", "Data"),
        ("cloud", "Cloud & DevOps"),
        ("practice", "Practices"),
        ("design", "Design"),
    ]

    name = models.CharField(max_length=80)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="practice")
    proficiency = models.PositiveSmallIntegerField(default=4)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["category", "sort_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.proficiency = max(1, min(5, self.proficiency))
        super().save(*args, **kwargs)


class Testimonial(TimeStampedModel):
    client_name = models.CharField(max_length=120)
    client_role = models.CharField(max_length=140, blank=True)
    company = models.CharField(max_length=140, blank=True)
    quote = models.TextField(max_length=1200)
    avatar = models.ImageField(
        upload_to=portfolio_image_path, blank=True, validators=[validate_portfolio_image]
    )
    rating = models.PositiveSmallIntegerField(default=5)
    is_published = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "-created_at"]

    def __str__(self):
        return self.client_name

    @property
    def initials(self):
        return "".join(part[0] for part in self.client_name.split()[:2]).upper()

    def save(self, *args, **kwargs):
        self.rating = max(1, min(5, self.rating))
        super().save(*args, **kwargs)


class PostCategory(TimeStampedModel):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        verbose_name = "writing category"
        verbose_name_plural = "writing categories"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(PostCategory, self.name)
        super().save(*args, **kwargs)


class Post(TimeStampedModel):
    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    excerpt = models.CharField(max_length=320, blank=True)
    content_markdown = models.TextField(blank=True, validators=[MaxLengthValidator(60_000)])
    cover_image = models.ImageField(
        upload_to=portfolio_image_path, blank=True, validators=[validate_portfolio_image]
    )
    category = models.ForeignKey(
        PostCategory, on_delete=models.SET_NULL, blank=True, null=True, related_name="posts"
    )
    tags = models.CharField(max_length=240, blank=True)
    published_at = models.DateTimeField(blank=True, null=True)
    is_published = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    views = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse("portfolio:post_detail", args=[self.slug])

    @property
    def tag_list(self):
        return [item.strip() for item in self.tags.split(",") if item.strip()]

    @property
    def reading_minutes(self):
        words = len((self.content_markdown or "").split())
        return max(1, round(words / 220))

    @property
    def content_html(self):
        return render_markdown(self.content_markdown)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Post, self.title)
        super().save(*args, **kwargs)


class FAQ(TimeStampedModel):
    question = models.CharField(max_length=240)
    answer = models.TextField(max_length=2000)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "pk"]

    def __str__(self):
        return self.question


class ContactMessage(TimeStampedModel):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=180, blank=True)
    message = models.TextField(max_length=6000)
    is_read = models.BooleanField(default=False)
    ip_hash = models.CharField(max_length=64, blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} — {self.subject or 'Message'}"

    @property
    def excerpt(self):
        return self.message[:120] + ("…" if len(self.message) > 120 else "")


class NewsletterSubscriber(TimeStampedModel):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    unsubscribe_token = models.CharField(max_length=64, blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        if not self.unsubscribe_token:
            self.unsubscribe_token = uuid.uuid4().hex
        super().save(*args, **kwargs)


class SiteSettings(models.Model):
    THEME_CHOICES = [
        ("aurora", "Aurora (cyan)"),
        ("ember", "Ember (orange)"),
        ("violet", "Violet (purple)"),
        ("forest", "Forest (green)"),
    ]

    site_title = models.CharField(max_length=120, default="Developer Portfolio")
    meta_description = models.CharField(max_length=300, default="Thoughtful software, built to last.")
    hero_kicker = models.CharField(max_length=120, default="Software engineer & product builder")
    services_intro = models.CharField(max_length=300, blank=True)
    theme = models.CharField(max_length=20, choices=THEME_CHOICES, default="aurora")
    analytics_id = models.CharField(max_length=40, blank=True, help_text="Optional measurement ID")
    contact_email = models.EmailField(blank=True)
    email_notifications = models.BooleanField(default=False)
    enable_newsletter = models.BooleanField(default=True)
    maintenance_mode = models.BooleanField(default=False)
    og_image = models.ImageField(
        upload_to=portfolio_image_path, blank=True, validators=[validate_portfolio_image]
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "site settings"
        verbose_name_plural = "site settings"

    def __str__(self):
        return "Site settings"

    @property
    def accent_vars(self):
        return {
            "aurora": ("#22d3ee", "#a5f3fc", "#c7f36b"),
            "ember": ("#fb923c", "#fed7aa", "#fcd34d"),
            "violet": ("#a78bfa", "#ddd6fe", "#f0abfc"),
            "forest": ("#34d399", "#a7f3d0", "#fcd34d"),
        }.get(self.theme, ("#22d3ee", "#a5f3fc", "#c7f36b"))


class StaffProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="portfolio_security"
    )
    two_factor_secret = models.CharField(max_length=64, blank=True)
    two_factor_enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Security settings for {self.user.username}"

    @property
    def provisioning_uri(self):
        if not self.two_factor_secret:
            return ""
        import pyotp
        return pyotp.TOTP(self.two_factor_secret).provisioning_uri(
            name=self.user.email or self.user.username, issuer_name="Portfolio Studio"
        )


class PageView(models.Model):
    path = models.CharField(max_length=200, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.path


class AuditLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    action = models.CharField(max_length=120)
    detail = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} — {self.created_at:%Y-%m-%d %H:%M}"


def hash_ip(value):
    if not value:
        return ""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
