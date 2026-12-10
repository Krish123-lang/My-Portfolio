# Developer Portfolio

A feature-rich, server-rendered portfolio built with Django 6. It includes a polished public site, a private Studio control room, the full Django admin, Markdown editing with safe rendering, a media library, a contact inbox, lightweight analytics, and optional TOTP two-factor authentication.

## Quick start

From this directory:

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Sign in at `/studio/login/` with the superuser account and choose **Studio**.

The migrations install a complete sample portfolio: profile, four projects with case studies and filters, skills, services, experience, education, certifications, testimonials, FAQs, and three articles. Replace or delete anything through the Studio or Django admin. Run `python manage.py seed_portfolio` at any time to restore the default content (the command is idempotent).

## Public site

- **Home** — animated hero with typewriter role, floating code card, count-up statistics, featured work, services, a skill marquee, experience timeline, testimonial carousel, writing preview, FAQ accordion, and a contact CTA.
- **Work** — searchable and filterable project archive with grid/list views. Each project has a detail page with a case study (challenge / approach / outcome), metadata, tech tags, an image gallery with lightbox, live and source links, related projects, and previous/next navigation.
- **About** — full biography, detailed experience timeline, grouped skills with proficiency bars, education, certifications, services, collaborators, and résumé download.
- **Writing** — article archive with featured post, topic and tag filters, search, reading-time estimates, and detail pages with an automatic table of contents, reading progress bar, share/copy-link control, and related articles.
- **Contact** — validated AJAX form with honeypot and rate limiting, direct email copy, location/availability details, social links, and FAQs. Messages are stored privately in the Studio inbox.
- **Search** — full search page plus a `Ctrl/Cmd + K` command palette with live results across work, writing, and pages.
- **Newsletter** — footer signup with honeypot, duplicate handling, and one-click unsubscribe; managed from the Studio.
- **SEO** — per-page titles and descriptions, Open Graph / Twitter metadata, JSON-LD `Person` schema, canonical URLs, `sitemap.xml`, `robots.txt`, an RSS writing feed, a health endpoint, and a generated favicon.
- **Polish** — dark and light themes (persisted), smooth scroll, scroll progress, active navigation, hover tilt, count-up stats, reduced-motion support, custom cursor on fine pointers, and custom 404/403/500/503 pages.

## Studio (`/studio/`)

The Studio is a staff-only control room with:

- Dashboard with six key metrics, a seven-day traffic chart, recent messages, recent activity, and quick actions.
- Profile editing (identity, hero copy, bio, skills, languages, portrait, résumé).
- Site settings (title, SEO description, accent theme, contact routing, newsletter toggle, maintenance mode, analytics ID, social image).
- Project CRUD with drafts, featured flags, case-study copy, and a per-project image gallery manager.
- Article CRUD with the Markdown editor and publish scheduling.
- Media library with validated image/document uploads, previews, and safe deletion.
- Message inbox with unread filters, detail view, read state, deletion, and CSV export.
- Newsletter subscriber list, removal, and CSV export.
- Privacy-friendly analytics (one count per session per page per hour), popular pages, and an audit log of staff changes.
- Security page for optional TOTP two-factor setup and disable.

Everything is also editable in the styled Django admin at `/django-admin/`, which adds list filters, search, autocomplete, and inline gallery editing.

## Markdown editor

Write in Markdown with live server-side preview. The toolbar supports headings, bold, italic, strikethrough, quotes, lists, code blocks, links, rules, and inline image upload. `Ctrl+B`, `Ctrl+I`, and `Ctrl+K` apply common formatting. On small screens, Write/Preview tabs switch panels.

All Markdown is rendered on the server and sanitized with Bleach before it reaches visitors. Only an allow-list of tags, attributes, and URL protocols is kept.

## Security

- Django password validators, login throttling with django-axes (five attempts from the same username/IP triggers a 30-minute lockout), and HTTP-only / SameSite session and CSRF cookies.
- Optional TOTP two-factor authentication for staff, enforced by middleware across the Studio and Django admin, with a QR setup flow, time-window tolerance, and failed-code lockout.
- CSRF tokens on every form and on AJAX requests, honeypot fields, and rate limits on contact, newsletter, and one-time-code endpoints.
- Strict file upload validation: JPEG/PNG/WebP only, 5 MB and 25-megapixel limits, plus real image decoding/verification. Résumés are limited to PDF/DOCX and 10 MB. Stored extensions follow the actual image format, not the upload filename.
- Uploaded files are deleted after replacement or object deletion, and media deletion is constrained to paths inside `MEDIA_ROOT`.
- Security headers on every response: CSP, Referrer-Policy, Permissions-Policy, X-Content-Type-Options, X-Frame-Options, and Cross-Origin-Opener-Policy. Production adds HTTPS redirect, secure cookies, and HSTS.
- IP addresses in the contact log are stored as SHA-256 hashes rather than raw values.
- Every meaningful studio action is written to the audit log.

## Commands

```powershell
python manage.py seed_portfolio     # (re)apply default demo content
python manage.py check --deploy     # deployment sanity check (with production env set)
python manage.py test portfolio     # full test suite (32 tests)
```

## Deploy to PythonAnywhere

1. Push this repository to GitHub, then clone it in a PythonAnywhere Bash console:

   ```bash
   git clone https://github.com/Krish123-lang/My-Portfolio.git developer-portfolio
   cd ~/developer-portfolio
   mkvirtualenv portfolio-venv --python=python3.13
   pip install -r requirements.txt
   ```

2. In **Web**, create a **Manual Configuration** app using Python 3.13. Select `portfolio-venv` as its virtualenv and set the source code and working directory to `/home/<username>/developer-portfolio`.
3. Edit the WSGI file linked from the Web tab. Replace its contents with the following, filling in your username and generating a unique secret with `python -c "import secrets; print(secrets.token_urlsafe(64))"`:

   ```python
   import os
   import sys

   path = "/home/<username>/developer-portfolio"
   if path not in sys.path:
       sys.path.insert(0, path)

   os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
   os.environ["DJANGO_DEBUG"] = "0"
   os.environ["DJANGO_SECRET_KEY"] = "<generated-secret>"
   os.environ["DJANGO_ALLOWED_HOSTS"] = "<username>.pythonanywhere.com"
   os.environ["DJANGO_CSRF_ORIGINS"] = "https://<username>.pythonanywhere.com"

   from django.core.wsgi import get_wsgi_application

   application = get_wsgi_application()
   ```

4. In the Bash console, run `python manage.py migrate`, `python manage.py collectstatic --no-input`, and `python manage.py createsuperuser`.
5. In **Web → Static files**, map `/static/` to `/home/<username>/developer-portfolio/staticfiles` and `/media/` to `/home/<username>/developer-portfolio/media`. Reload the web app, then open its `<username>.pythonanywhere.com` URL.

The database and uploaded media stay on your PythonAnywhere filesystem. The local `db.sqlite3` and `media/` are intentionally not in Git, so migrations create the starter content on the hosted site; upload any local media separately if you want to keep it.

## Production checklist

Do not deploy with development settings. Set `DJANGO_DEBUG=0`, a long random `DJANGO_SECRET_KEY`, the exact `DJANGO_ALLOWED_HOSTS`, and optionally `DJANGO_CSRF_ORIGINS` (comma-separated trusted origins) when behind a proxy. Run `migrate` and `collectstatic` during deployment. Serve uploaded media from a properly configured web server or private object storage — Django's development media server is only enabled in debug mode. Back up `db.sqlite3` and `media/` together; use a managed database if multiple application instances will write concurrently. Configure proxy IP forwarding for django-axes only when the proxy strips untrusted forwarding headers.
