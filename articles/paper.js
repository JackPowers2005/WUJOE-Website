// WUJOE article pages: the contents list (current section, plus a bar that
// follows the reader on small screens), printing, and the figure lightbox.
// Layered on top of script.js, which handles nav, reveals and progress.

(function () {
  // ---- Contents list ----
  document.querySelectorAll(".paper-toc").forEach((toc) => {
    const list = toc.querySelector("ul");
    const targetOf = (link) => document.getElementById(link.hash.slice(1));
    const links = Array.from(list.querySelectorAll("a")).filter(targetOf);   // a mistyped one is left out

    // Small screens: the list folds into a bar that names the current section.
    // The CSS keys off .is-collapsible, so without this script it stays a list.
    const bar = document.createElement("button");
    bar.type = "button";
    bar.className = "toc-toggle";
    bar.setAttribute("aria-controls", list.id);
    bar.innerHTML =
      '<span class="toc-title">Contents</span> <span class="toc-now"></span>' +
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';
    toc.insertBefore(bar, list);
    toc.classList.add("is-collapsible");

    const isOpen = () => toc.classList.contains("is-open");
    const setOpen = (open) => {
      toc.classList.toggle("is-open", open);
      bar.setAttribute("aria-expanded", open ? "true" : "false");
    };
    setOpen(false);
    bar.addEventListener("click", () => setOpen(!isOpen()));
    document.addEventListener("pointerdown", (e) => {
      if (!toc.contains(e.target)) setOpen(false);
    });
    toc.addEventListener("focusout", (e) => {
      if (e.relatedTarget && !toc.contains(e.relatedTarget)) setOpen(false);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && isOpen()) {
        setOpen(false);
        bar.focus();
      }
    });

    let marked = null;
    const mark = (link) => {
      if (link === marked) return;
      marked = link;
      links.forEach((a) => {
        a.classList.toggle("active", a === link);
        if (a === link) a.setAttribute("aria-current", "true");
        else a.removeAttribute("aria-current");
      });
      bar.querySelector(".toc-now").textContent = link.textContent;
      toc.scrollTop = link.offsetTop - toc.clientHeight / 2;   // on a short window the list itself scrolls
    };

    // The current section is the last to have passed a line 30% down the window.
    // The line stays below the spot where a link lands, even on a short window.
    const update = () => {
      const line = Math.max(window.innerHeight * 0.3, 160);
      const passed = links.filter((link) => targetOf(link).getBoundingClientRect().top <= line);
      mark(passed.pop() || links[0]);
    };
    update();

    // A chosen link stays marked until the page has stopped gliding to it, or the
    // reader takes over
    let glide = 0;
    const hold = () => {
      clearTimeout(glide);
      glide = setTimeout(() => { glide = 0; }, 250);
    };
    ["scroll", "resize"].forEach((type) => {
      window.addEventListener(type, () => (glide ? hold() : update()), { passive: true });
    });
    ["wheel", "touchmove"].forEach((type) => {
      window.addEventListener(type, () => { glide = 0; }, { passive: true });
    });

    links.forEach((link) => {
      link.addEventListener("click", (e) => {
        if (e.metaKey || e.ctrlKey || e.shiftKey) return;   // it opens in a new tab or window
        mark(link);
        hold();
        setOpen(false);
        const target = targetOf(link);
        if (target.matches("details")) target.open = true;
      });
    });
  });

  // ---- References: a link straight to them opens the list, and they are printed
  // in full, then folded again ----
  const landing = location.hash && document.getElementById(location.hash.slice(1));
  if (landing && landing.matches("details")) landing.open = true;

  const unfolded = [];
  window.addEventListener("beforeprint", () => {
    document.querySelectorAll("details:not([open])").forEach((el) => {
      el.open = true;
      unfolded.push(el);
    });
  });
  window.addEventListener("afterprint", () => {
    unfolded.splice(0).forEach((el) => { el.open = false; });
  });

  // ---- Figure lightbox (with caption) ----
  const frames = document.querySelectorAll(".figure .frame");
  if (frames.length) {
    const lightbox = document.createElement("div");
    lightbox.id = "lightbox";
    lightbox.className = "lightbox";
    lightbox.setAttribute("role", "dialog");
    lightbox.setAttribute("aria-modal", "true");
    lightbox.setAttribute("aria-label", "Enlarged figure");
    lightbox.setAttribute("aria-hidden", "true");
    lightbox.innerHTML =
      '<button type="button" class="lb-close" aria-label="Close"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>' +
      '<figure><img alt="" /><div class="lb-caption"></div></figure>';
    document.body.appendChild(lightbox);
    const lbImg = lightbox.querySelector("img");
    const lbCaption = lightbox.querySelector(".lb-caption");
    const lbClose = lightbox.querySelector(".lb-close");
    let opener = null;

    const open = (frame) => {
      const img = frame.querySelector("img");
      const caption = frame.parentNode.querySelector("figcaption");
      lbImg.src = img.src;
      lbImg.alt = img.alt;
      lbCaption.textContent = caption ? caption.textContent.trim() : "";
      lightbox.classList.add("open");
      lightbox.setAttribute("aria-hidden", "false");
      document.body.style.overflow = "hidden";
      opener = frame;
      lbClose.focus();
    };
    const close = () => {
      lightbox.classList.remove("open");
      lightbox.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
      lbImg.removeAttribute("src");
      opener.focus({ preventScroll: true });
    };

    frames.forEach((frame) => {
      frame.setAttribute("role", "button");
      frame.setAttribute("tabindex", "0");
      frame.setAttribute("aria-label", "Enlarge figure: " + frame.querySelector("img").alt);
      frame.addEventListener("click", () => open(frame));
      frame.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          open(frame);
        }
      });
    });

    lightbox.addEventListener("click", close);
    document.addEventListener("keydown", (e) => {
      if (!lightbox.classList.contains("open")) return;
      if (e.key === "Escape") close();
      // Close is the only control in the dialog, so Tab has nowhere else to go
      if (e.key === "Tab") {
        e.preventDefault();
        lbClose.focus();
      }
    });
  }
})();
