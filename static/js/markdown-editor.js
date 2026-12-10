(() => {
  const csrf = document.querySelector('input[name="csrfmiddlewaretoken"]')?.value;

  function insertText(input, before, after = "", fallback = "text") {
    const start = input.selectionStart;
    const end = input.selectionEnd;
    const selected = input.value.slice(start, end) || fallback;
    input.setRangeText(`${before}${selected}${after}`, start, end, "select");
    input.focus();
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }

  function prefixLine(input, prefix) {
    const start = input.selectionStart;
    const lineStart = input.value.lastIndexOf("\n", start - 1) + 1;
    input.setRangeText(prefix, lineStart, lineStart, "end");
    input.focus();
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }

  document.querySelectorAll("[data-md-editor]").forEach(editor => {
    const input = editor.querySelector("textarea");
    const preview = editor.querySelector(".md-preview");
    const status = editor.querySelector(".md-status");
    const toolbar = editor.querySelector(".md-toolbar");
    if (!input || !preview || !status || !toolbar) return;
    preview.hidden = false;

    const panels = document.createElement("div");
    panels.className = "md-panels";
    input.classList.add("md-input");
    input.parentNode.insertBefore(panels, input);
    panels.append(input, preview);

    let previewTimer;
    let activeView = "write";
    const setStatus = (message, error = false) => {
      status.textContent = message;
      status.classList.toggle("is-error", error);
    };

    async function updatePreview() {
      const body = new URLSearchParams({ markdown: input.value });
      try {
        const response = await fetch(editor.dataset.previewUrl, {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded", "X-CSRFToken": csrf },
          body,
          credentials: "same-origin",
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Preview unavailable.");
        preview.innerHTML = result.html;
        setStatus(`${input.value.length.toLocaleString()} characters · preview synced`);
      } catch (error) {
        setStatus(error.message || "Preview unavailable. Your text is still saved when you submit.", true);
      }
    }

    function schedulePreview() {
      setStatus(`${input.value.length.toLocaleString()} characters · preview updating`);
      clearTimeout(previewTimer);
      previewTimer = setTimeout(updatePreview, 240);
    }

    toolbar.querySelectorAll("[data-md-action]").forEach(button => button.addEventListener("click", () => {
      const action = button.dataset.mdAction;
      const actions = {
        bold: () => insertText(input, "**", "**"),
        italic: () => insertText(input, "*", "*"),
        strike: () => insertText(input, "~~", "~~"),
        heading: () => prefixLine(input, "## "),
        quote: () => prefixLine(input, "> "),
        ul: () => prefixLine(input, "- "),
        ol: () => prefixLine(input, "1. "),
        code: () => insertText(input, "\n```\n", "\n```\n", "code"),
        link: () => insertText(input, "[", "](https://example.com)", "link text"),
        rule: () => insertText(input, "\n\n---\n\n", "", ""),
      };
      actions[action]?.();
    }));

    toolbar.querySelectorAll("[data-md-view]").forEach(button => button.addEventListener("click", () => {
      activeView = button.dataset.mdView;
      editor.classList.toggle("is-preview", activeView === "preview");
      editor.classList.toggle("is-write", activeView === "write");
      toolbar.querySelectorAll("[data-md-view]").forEach(tab => tab.classList.toggle("active", tab === button));
      if (activeView === "preview") updatePreview();
    }));

    input.addEventListener("input", schedulePreview);
    input.addEventListener("keydown", event => {
      if (!(event.ctrlKey || event.metaKey)) return;
      const action = { b: "bold", i: "italic", k: "link" }[event.key.toLowerCase()];
      if (action) {
        event.preventDefault();
        toolbar.querySelector(`[data-md-action="${action}"]`)?.click();
      }
    });

    const upload = toolbar.querySelector("[data-md-upload]");
    upload?.addEventListener("change", async () => {
      const file = upload.files?.[0];
      if (!file) return;
      if (file.size > 5 * 1024 * 1024) {
        setStatus("Image must be 5 MB or smaller.", true);
        upload.value = "";
        return;
      }
      const data = new FormData();
      data.append("image", file);
      try {
        setStatus("Uploading image…");
        const response = await fetch(editor.dataset.uploadUrl, {
          method: "POST",
          headers: { "X-CSRFToken": csrf },
          body: data,
          credentials: "same-origin",
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Image upload failed.");
        const alt = file.name.replace(/\.[^.]+$/, "").replace(/[\[\]()]/g, " ");
        insertText(input, `![${alt}](${result.url})`, "", "");
        setStatus("Image uploaded and added to Markdown.");
      } catch (error) {
        setStatus(error.message || "Image upload failed.", true);
      } finally {
        upload.value = "";
      }
    });

    updatePreview();
  });
})();