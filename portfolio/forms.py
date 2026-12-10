from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator

from .models import (
    MAX_IMAGE_BYTES,
    ContactMessage,
    NewsletterSubscriber,
    PortfolioProfile,
    Post,
    Project,
    ProjectImage,
    SiteSettings,
    validate_portfolio_image,
)


class _StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            current = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = (current + " input").strip()


class PortfolioProfileForm(_StyledFormMixin, forms.ModelForm):
    class Meta:
        model = PortfolioProfile
        fields = [
            "name", "role", "tagline", "hero_headline", "availability",
            "experience_years", "email", "phone", "github_url", "linkedin_url",
            "website_url", "location", "languages", "signature_phrase",
            "about_markdown", "skills", "contact_note", "portrait", "resume",
        ]
        widgets = {
            "about_markdown": forms.Textarea(attrs={"data-markdown-editor": "true", "rows": 12}),
            "skills": forms.Textarea(attrs={"rows": 3}),
            "tagline": forms.Textarea(attrs={"rows": 2}),
        }

    def clean_portrait(self):
        image = self.cleaned_data.get("portrait")
        if image and image.size:
            validate_portfolio_image(image)
        return image

    def clean_resume(self):
        from .models import validate_resume
        resume = self.cleaned_data.get("resume")
        if resume and resume.size:
            validate_resume(resume)
        return resume


class ProjectForm(_StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Project
        fields = [
            "title", "category", "tags", "status", "description_markdown",
            "cover_image", "client", "role", "year", "duration",
            "challenge_markdown", "approach_markdown", "outcome_markdown",
            "external_url", "repo_url", "sort_order", "is_published", "is_featured",
        ]
        widgets = {
            "description_markdown": forms.Textarea(attrs={"data-markdown-editor": "true", "rows": 10}),
            "challenge_markdown": forms.Textarea(attrs={"data-markdown-editor": "true", "rows": 6}),
            "approach_markdown": forms.Textarea(attrs={"data-markdown-editor": "true", "rows": 6}),
            "outcome_markdown": forms.Textarea(attrs={"data-markdown-editor": "true", "rows": 6}),
            "tags": forms.TextInput(attrs={"placeholder": "Python, Django, SQLite"}),
            "sort_order": forms.NumberInput(attrs={"min": 0, "max": 32767}),
        }

    def clean_cover_image(self):
        image = self.cleaned_data.get("cover_image")
        if image and image.size:
            validate_portfolio_image(image)
        return image


class ProjectImageForm(_StyledFormMixin, forms.ModelForm):
    class Meta:
        model = ProjectImage
        fields = ["image", "caption", "alt_text", "sort_order"]

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and image.size:
            validate_portfolio_image(image)
        return image


class PostForm(_StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Post
        fields = [
            "title", "excerpt", "content_markdown", "cover_image", "category",
            "tags", "published_at", "is_published", "is_featured",
        ]
        widgets = {
            "content_markdown": forms.Textarea(attrs={"data-markdown-editor": "true", "rows": 18}),
            "published_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def clean_cover_image(self):
        image = self.cleaned_data.get("cover_image")
        if image and image.size:
            validate_portfolio_image(image)
        return image


class SiteSettingsForm(_StyledFormMixin, forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = [
            "site_title", "meta_description", "hero_kicker", "services_intro",
            "theme", "contact_email", "email_notifications", "enable_newsletter",
            "maintenance_mode", "analytics_id", "og_image",
        ]

    def clean_og_image(self):
        image = self.cleaned_data.get("og_image")
        if image and image.size:
            validate_portfolio_image(image)
        return image


class ContactForm(_StyledFormMixin, forms.Form):
    name = forms.CharField(max_length=120)
    email = forms.EmailField(max_length=200)
    subject = forms.CharField(max_length=180, required=False)
    message = forms.CharField(max_length=6000, widget=forms.Textarea(attrs={"rows": 6}))
    website = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={
        "class": "honeypot", "tabindex": "-1", "autocomplete": "off", "aria-hidden": "true"
    }))

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise ValidationError("Message rejected as spam.")
        return ""

    def clean_message(self):
        message = self.cleaned_data.get("message", "")
        MaxLengthValidator(6000)(message)
        if len(message.strip()) < 10:
            raise ValidationError("Please write a little more detail.")
        return message


class NewsletterForm(_StyledFormMixin, forms.Form):
    email = forms.EmailField(max_length=200)
    website = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={
        "class": "honeypot", "tabindex": "-1", "autocomplete": "off", "aria-hidden": "true"
    }))

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise ValidationError("Subscription rejected as spam.")
        return ""


class MarkdownImageUploadForm(forms.Form):
    image = forms.ImageField()

    def clean_image(self):
        image = self.cleaned_data["image"]
        if image.size > MAX_IMAGE_BYTES:
            raise ValidationError("Image must be 5 MB or smaller.")
        validate_portfolio_image(image)
        return image


class TwoFactorVerifyForm(forms.Form):
    code = forms.CharField(
        max_length=6, min_length=6,
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "one-time-code", "maxlength": "6"}),
    )

    def clean_code(self):
        code = self.cleaned_data["code"].strip()
        if not code.isdigit():
            raise ValidationError("Enter the six-digit code from your authenticator app.")
        return code
