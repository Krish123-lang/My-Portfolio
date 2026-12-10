(() => {
  "use strict";

  const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const csrf = () => document.querySelector('meta[name="csrf-token"]')?.content || "";

  /* ---------------- Toast ---------------- */
  function toast(message, error = false) {
    const stack = $("[data-toast-stack]");
    if (!stack) return;
    const node = document.createElement("div");
    node.className = "toast" + (error ? " is-error" : "");
    node.innerHTML = error
      ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 8v5m0 3h.01"/></svg>'
      : '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/></svg>';
    node.append(document.createTextNode(" " + message));
    stack.append(node);
    setTimeout(() => {
      node.style.opacity = "0";
      node.style.transform = "translateY(8px)";
      setTimeout(() => node.remove(), 300);
    }, 3600);
  }
  window.portfolioToast = toast;

  /* ---------------- Navigation ---------------- */
  const menuButton = $("[data-menu-trigger]");
  const navigation = $("[data-nav-links]");
  if (menuButton && navigation) {
    menuButton.addEventListener("click", () => {
      const open = navigation.classList.toggle("open");
      menuButton.setAttribute("aria-expanded", String(open));
    });
    $$("a", navigation).forEach((link) => link.addEventListener("click", () => {
      navigation.classList.remove("open");
      menuButton.setAttribute("aria-expanded", "false");
    }));
  }

  const topbar = $("[data-topbar]");
  const progress = $("[data-scroll-progress]");
  const toTop = $("[data-to-top]");
  const readingProgress = $("[data-reading-progress]");

  function onScroll() {
    const y = window.scrollY;
    const max = document.documentElement.scrollHeight - window.innerHeight;
    if (progress) progress.style.width = (max > 0 ? (y / max) * 100 : 0) + "%";
    if (topbar) topbar.classList.toggle("is-scrolled", y > 20);
    if (toTop) toTop.classList.toggle("is-visible", y > 500);

    if (readingProgress) {
      const article = $(".article-body");
      if (article) {
        const start = article.offsetTop - window.innerHeight * 0.3;
        const end = article.offsetTop + article.offsetHeight - window.innerHeight * 0.6;
        const value = end > start ? Math.max(0, Math.min(100, ((y - start) / (end - start)) * 100)) : 0;
        readingProgress.style.width = value + "%";
      }
    }
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  toTop?.addEventListener("click", () => window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" }));

  /* ---------------- Theme ---------------- */
  const themeButton = $("[data-theme-toggle]");
  themeButton?.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("portfolio-theme", next); } catch (e) {}
    themeButton.setAttribute("aria-label", next === "light" ? "Switch to dark theme" : "Switch to light theme");
  });

  /* ---------------- Reveal ---------------- */
  const reveals = $$(".reveal:not(.is-visible)");
  if (!("IntersectionObserver" in window) || reduceMotion) {
    reveals.forEach((item) => item.classList.add("is-visible"));
  } else {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1, rootMargin: "0px 0px -40px 0px" });
    reveals.forEach((item) => observer.observe(item));
  }

  /* ---------------- Active nav ---------------- */
  const navLinks = $$(".nav-link[data-nav]");
  const sections = navLinks.map((link) => document.getElementById(link.dataset.nav)).filter(Boolean);
  if ("IntersectionObserver" in window && sections.length) {
    const navObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        navLinks.forEach((link) => link.classList.toggle("is-active", link.dataset.nav === entry.target.id));
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    sections.forEach((section) => navObserver.observe(section));
  }

  /* ---------------- Typewriter ---------------- */
  const typer = $("[data-typewriter]");
  if (typer && !reduceMotion) {
    const words = (typer.dataset.words || "").split("|").filter(Boolean);
    if (words.length) {
      let word = 0;
      let index = 0;
      let deleting = false;
      const tick = () => {
        const current = words[word];
        index += deleting ? -1 : 1;
        typer.textContent = current.slice(0, index);
        let delay = deleting ? 55 : 95;
        if (!deleting && index === current.length) { deleting = true; delay = 1900; }
        else if (deleting && index === 0) { deleting = false; word = (word + 1) % words.length; delay = 350; }
        setTimeout(tick, delay);
      };
      setTimeout(tick, 700);
    }
  }

  /* ---------------- Count up ---------------- */
  const counters = $$(".count-up");
  if (counters.length && "IntersectionObserver" in window && !reduceMotion) {
    const countObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const el = entry.target;
        const target = Number(el.dataset.count) || 0;
        const started = performance.now();
        const duration = 1300;
        const step = (now) => {
          const p = Math.min(1, (now - started) / duration);
          const eased = 1 - Math.pow(1 - p, 3);
          el.textContent = String(Math.round(target * eased));
          if (p < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
        countObserver.unobserve(el);
      });
    }, { threshold: 0.6 });
    counters.forEach((el) => countObserver.observe(el));
  } else {
    counters.forEach((el) => { el.textContent = el.dataset.count || "0"; });
  }

  /* ---------------- Cursor + tilt ---------------- */
  if (finePointer && !reduceMotion) {
    const dot = $("[data-cursor-dot]");
    const ring = $("[data-cursor-ring]");
    let mx = 0, my = 0, rx = 0, ry = 0;
    window.addEventListener("mousemove", (event) => {
      mx = event.clientX; my = event.clientY;
      if (dot) { dot.style.transform = `translate3d(${mx}px, ${my}px, 0)`; }
      document.body.classList.add("cursor-ready");
    }, { passive: true });
    const ringLoop = () => {
      rx += (mx - rx) * 0.16;
      ry += (my - ry) * 0.16;
      if (ring) ring.style.transform = `translate3d(${rx}px, ${ry}px, 0)`;
      requestAnimationFrame(ringLoop);
    };
    requestAnimationFrame(ringLoop);
    document.addEventListener("mouseover", (event) => {
      if (event.target.closest("a, button, [data-cursor-hover], input, textarea, select")) {
        document.body.classList.add("cursor-hover");
      }
    });
    document.addEventListener("mouseout", (event) => {
      if (event.target.closest("a, button, [data-cursor-hover], input, textarea, select")) {
        document.body.classList.remove("cursor-hover");
      }
    });

    $$("[data-tilt]").forEach((el) => {
      el.addEventListener("mousemove", (event) => {
        const rect = el.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width - 0.5;
        const y = (event.clientY - rect.top) / rect.height - 0.5;
        el.style.setProperty("--ry", (x * 5).toFixed(2) + "deg");
        el.style.setProperty("--rx", (-y * 5).toFixed(2) + "deg");
      });
      el.addEventListener("mouseleave", () => {
        el.style.setProperty("--ry", "0deg");
        el.style.setProperty("--rx", "0deg");
      });
    });
  }

  /* ---------------- Command palette ---------------- */
  const palette = $("[data-command-palette]");
  const paletteInput = $("[data-palette-input]");
  const paletteResults = $("[data-palette-results]");
  let selected = 0;
  let paletteItems = [];

  function renderPalette(items) {
    if (!paletteResults) return;
    paletteItems = items || [];
    selected = 0;
    paletteResults.innerHTML = "";
    if (!paletteItems.length) {
      paletteResults.innerHTML = '<p class="palette-hint">No matches. Try another word.</p>';
      return;
    }
    paletteItems.forEach((item, index) => {
      const link = document.createElement("a");
      link.className = "palette-result" + (index === 0 ? " is-selected" : "");
      link.href = item.url;
      link.innerHTML = `<small>${item.type.toUpperCase()}</small><span></span>`;
      $("span", link).textContent = item.title;
      link.addEventListener("mouseenter", () => selectPalette(index));
      paletteResults.append(link);
    });
  }

  function selectPalette(index) {
    if (!paletteItems.length) return;
    selected = (index + paletteItems.length) % paletteItems.length;
    $$(".palette-result", paletteResults || document).forEach((el, i) => el.classList.toggle("is-selected", i === selected));
  }

  function openPalette() {
    if (!palette) return;
    palette.hidden = false;
    document.body.style.overflow = "hidden";
    if (paletteInput) { paletteInput.value = ""; paletteInput.focus(); }
    renderPalette([]);
    if (paletteResults) paletteResults.innerHTML = '<p class="palette-hint">Type at least two characters to search.</p>';
  }

  function closePalette() {
    if (!palette) return;
    palette.hidden = true;
    document.body.style.overflow = "";
  }

  $("[data-command-open]")?.addEventListener("click", openPalette);
  $("[data-palette-close]")?.addEventListener("click", closePalette);
  document.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      palette && (palette.hidden ? openPalette() : closePalette());
    }
    if (palette && !palette.hidden) {
      if (event.key === "Escape") closePalette();
      if (event.key === "ArrowDown") { event.preventDefault(); selectPalette(selected + 1); }
      if (event.key === "ArrowUp") { event.preventDefault(); selectPalette(selected - 1); }
      if (event.key === "Enter" && paletteItems[selected]) window.location.href = paletteItems[selected].url;
    }
  });

  let searchTimer;
  paletteInput?.addEventListener("input", () => {
    clearTimeout(searchTimer);
    const query = paletteInput.value.trim();
    if (query.length < 2) {
      renderPalette([]);
      if (paletteResults) paletteResults.innerHTML = '<p class="palette-hint">Type at least two characters to search.</p>';
      return;
    }
    searchTimer = setTimeout(async () => {
      try {
        const response = await fetch(`/search/api/?q=${encodeURIComponent(query)}`, { credentials: "same-origin" });
        const data = await response.json();
        renderPalette(data.items || []);
      } catch (e) {
        renderPalette([]);
      }
    }, 180);
  });

  /* ---------------- Copy buttons ---------------- */
  document.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-copy]");
    if (!button) return;
    const value = button.dataset.copyValue || button.closest("[data-copy-value]")?.dataset.copyValue || "";
    if (!value) return;
    try {
      await navigator.clipboard.writeText(value);
      toast("Copied to clipboard.");
    } catch (e) {
      toast("Could not copy automatically.", true);
    }
  });

  /* ---------------- Contact form ---------------- */
  const contactForm = $("[data-contact-form]");
  contactForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const status = $("[data-contact-status]", contactForm);
    const button = $('button[type="submit"]', contactForm);
    if (button) button.disabled = true;
    try {
      const response = await fetch(contactForm.action, {
        method: "POST",
        body: new FormData(contactForm),
        headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": csrf() },
        credentials: "same-origin",
      });
      const data = await response.json();
      if (response.ok && data.ok) {
        contactForm.reset();
        if (status) { status.textContent = data.message; status.className = "form-status is-success"; }
        toast(data.message);
      } else {
        const message = data.error || Object.values(data.errors || {}).flat().join(" ");
        if (status) { status.textContent = message; status.className = "form-status is-error"; }
        toast(message || "Please check the form.", true);
      }
    } catch (e) {
      if (status) { status.textContent = "Couldn't send right now. Please try again."; status.className = "form-status is-error"; }
    } finally {
      if (button) button.disabled = false;
    }
  });

  /* ---------------- Newsletter ---------------- */
  $$("[data-newsletter-form]").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const status = $("[data-newsletter-status]", form.parentElement);
      try {
        const response = await fetch(form.action, {
          method: "POST",
          body: new FormData(form),
          headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": csrf() },
          credentials: "same-origin",
        });
        const data = await response.json();
        if (status) status.textContent = data.ok ? data.message : (data.error || "Please check your email.");
        toast(data.ok ? data.message : (data.error || "Subscription failed."), !data.ok);
        if (data.ok) form.reset();
      } catch (e) {
        if (status) status.textContent = "Subscription unavailable right now.";
      }
    });
  });

  /* ---------------- Testimonials ---------------- */
  const track = $("[data-testimonial-track]");
  const dots = $$("[data-testimonial-dots] button");
  if (track) {
    const cards = $$(".testimonial-card", track);
    let current = 0;
    const go = (index) => {
      if (!cards.length) return;
      current = (index + cards.length) % cards.length;
      cards[current]?.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", inline: "center", block: "nearest" });
      dots.forEach((dot, i) => dot.classList.toggle("is-active", i === current));
    };
    $("[data-testimonial-next]")?.addEventListener("click", () => go(current + 1));
    $("[data-testimonial-prev]")?.addEventListener("click", () => go(current - 1));
    dots.forEach((dot) => dot.addEventListener("click", () => go(Number(dot.dataset.slide))));
  }

  /* ---------------- Lightbox ---------------- */
  document.addEventListener("click", (event) => {
    const tile = event.target.closest("[data-lightbox-src]");
    if (!tile) return;
    const overlay = document.createElement("figure");
    overlay.className = "lightbox";
    overlay.innerHTML = '<button type="button" aria-label="Close image">×</button>';
    const img = document.createElement("img");
    img.src = tile.dataset.lightboxSrc;
    img.alt = tile.dataset.lightboxCaption || "";
    overlay.append(img);
    if (tile.dataset.lightboxCaption) {
      const caption = document.createElement("figcaption");
      caption.textContent = tile.dataset.lightboxCaption;
      overlay.append(caption);
    }
    const close = () => { overlay.remove(); document.removeEventListener("keydown", onKey); };
    const onKey = (e) => { if (e.key === "Escape") close(); };
    $("button", overlay).addEventListener("click", close);
    overlay.addEventListener("click", (e) => { if (e.target === overlay) close(); });
    document.addEventListener("keydown", onKey);
    document.body.append(overlay);
  });

  /* ---------------- Article TOC ---------------- */
  if ("IntersectionObserver" in window) {
    const tocLinks = $$("[data-toc-link]");
    const headings = tocLinks.map((link) => document.getElementById(link.getAttribute("href")?.slice(1))).filter(Boolean);
    if (headings.length) {
      const tocObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          tocLinks.forEach((link) => link.classList.toggle("is-active", link.getAttribute("href") === "#" + entry.target.id));
        });
      }, { rootMargin: "-80px 0px -70% 0px" });
      headings.forEach((heading) => tocObserver.observe(heading));
    }
  }

  /* ---------------- Work view toggle ---------------- */
  $$("[data-view]").forEach((button) => {
    button.addEventListener("click", () => {
      const container = $("[data-project-view]");
      if (!container) return;
      $$("[data-view]").forEach((el) => el.classList.toggle("is-active", el === button));
      container.classList.toggle("is-list", button.dataset.view === "list");
    });
  });

  /* ---------------- Media upload panel ---------------- */
  const uploadPanel = $("[data-upload-panel]");
  $("[data-open-upload]")?.addEventListener("click", () => {
    if (uploadPanel) { uploadPanel.hidden = false; $("input", uploadPanel)?.focus(); }
  });
  $("[data-close-upload]")?.addEventListener("click", () => { if (uploadPanel) uploadPanel.hidden = true; });

  /* ---------------- Flash auto-dismiss ---------------- */
  setTimeout(() => {
    $$(".flash").forEach((flash) => {
      flash.style.transition = "opacity .4s, transform .4s";
      flash.style.opacity = "0";
      flash.style.transform = "translateY(-8px)";
      setTimeout(() => flash.remove(), 400);
    });
  }, 5000);
})();
