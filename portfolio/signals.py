from django.db import transaction
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

from .models import (
    PortfolioProfile,
    Post,
    Project,
    ProjectImage,
    SiteSettings,
    Testimonial,
)


FILE_FIELDS = {
    PortfolioProfile: ("portrait", "resume"),
    Project: ("cover_image",),
    ProjectImage: ("image",),
    Post: ("cover_image",),
    Testimonial: ("avatar",),
    SiteSettings: ("og_image",),
}


def delete_after_commit(file_field):
    if file_field and file_field.name:
        storage = file_field.storage
        name = file_field.name
        transaction.on_commit(lambda: storage.delete(name))


for model, fields in FILE_FIELDS.items():

    def _make_pre_save(fields):
        def handler(sender, instance, **kwargs):
            if not instance.pk:
                return
            previous = sender.objects.filter(pk=instance.pk).first()
            if not previous:
                return
            for field in fields:
                old_file = getattr(previous, field)
                new_file = getattr(instance, field)
                if old_file and old_file.name and old_file.name != new_file.name:
                    delete_after_commit(old_file)
        return handler

    def _make_post_delete(fields):
        def handler(sender, instance, **kwargs):
            for field in fields:
                delete_after_commit(getattr(instance, field))
        return handler

    pre_save.connect(_make_pre_save(fields), sender=model, weak=False, dispatch_uid=f"portfolio-cleanup-pre-{model.__name__}")
    post_delete.connect(_make_post_delete(fields), sender=model, weak=False, dispatch_uid=f"portfolio-cleanup-post-{model.__name__}")
