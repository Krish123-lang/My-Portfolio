from django.urls import path

from . import views


app_name = "portfolio"

urlpatterns = [
    # Public
    path("", views.home, name="home"),
    path("work/", views.work_index, name="work"),
    path("work/<slug:slug>/", views.project_detail, name="project_detail"),
    path("about/", views.about, name="about"),
    path("writing/", views.writing_index, name="writing"),
    path("writing/feed/", views.writing_feed, name="writing_feed"),
    path("writing/<slug:slug>/", views.post_detail, name="post_detail"),
    path("contact/", views.contact, name="contact"),
    path("subscribe/", views.subscribe, name="subscribe"),
    path("unsubscribe/<str:token>/", views.unsubscribe, name="unsubscribe"),
    path("search/", views.search, name="search"),
    path("search/api/", views.search_api, name="search_api"),
    path("sitemap.xml", views.sitemap, name="sitemap"),
    path("robots.txt", views.robots, name="robots"),
    path("health/", views.health, name="health"),
    path("favicon.ico", views.favicon, name="favicon"),

    # Authentication
    path("studio/login/", views.StaffLoginView.as_view(), name="login"),
    path("studio/logout/", views.logout_view, name="logout"),
    path("studio/2fa/", views.two_factor_verify, name="two_factor"),
    path("studio/2fa/setup/", views.two_factor_setup, name="two_factor_setup"),
    path("studio/2fa/disable/", views.two_factor_disable, name="two_factor_disable"),

    # Studio
    path("studio/", views.dashboard, name="dashboard"),
    path("studio/profile/", views.profile_edit, name="profile_edit"),
    path("studio/settings/", views.settings_edit, name="settings_edit"),
    path("studio/projects/", views.project_list, name="project_list"),
    path("studio/projects/add/", views.project_create, name="project_create"),
    path("studio/projects/<int:pk>/edit/", views.project_edit, name="project_edit"),
    path("studio/projects/<int:pk>/delete/", views.project_delete, name="project_delete"),
    path("studio/projects/<int:pk>/gallery/", views.gallery, name="gallery"),
    path("studio/gallery/<int:pk>/delete/", views.gallery_image_delete, name="gallery_image_delete"),
    path("studio/writing/", views.post_list, name="post_list"),
    path("studio/writing/add/", views.post_create, name="post_create"),
    path("studio/writing/<int:pk>/edit/", views.post_edit, name="post_edit"),
    path("studio/writing/<int:pk>/delete/", views.post_delete, name="post_delete"),
    path("studio/messages/", views.messages_inbox, name="messages"),
    path("studio/messages/<int:pk>/", views.message_detail, name="message_detail"),
    path("studio/messages/<int:pk>/delete/", views.message_delete, name="message_delete"),
    path("studio/messages/export/", views.messages_export, name="messages_export"),
    path("studio/subscribers/", views.subscribers, name="subscribers"),
    path("studio/subscribers/<int:pk>/delete/", views.subscriber_delete, name="subscriber_delete"),
    path("studio/subscribers/export/", views.subscribers_export, name="subscribers_export"),
    path("studio/media/", views.media_library, name="media"),
    path("studio/media/delete/", views.media_delete, name="media_delete"),
    path("studio/analytics/", views.analytics, name="analytics"),
    path("studio/audit/", views.audit_view, name="audit"),
    path("studio/security/", views.security_view, name="security"),
    path("studio/markdown/preview/", views.markdown_preview, name="markdown_preview"),
    path("studio/markdown/upload-image/", views.markdown_image_upload, name="markdown_image_upload"),
]
