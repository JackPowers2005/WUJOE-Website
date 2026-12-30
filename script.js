// WUJOE shared behavior: mobile nav, section highlighting, landing on a section,
// scroll reveals, back-to-top, homepage entrance, archive search and topic filters.

(function () {
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  // ---- Mobile nav: closes on link tap, Escape, a tap elsewhere, or tabbing out ----
  var toggle = document.querySelector(".nav-toggle");
  var links = document.querySelector(".nav-links");
  if (toggle && links) {
    var setMenu = function (open) {
      links.classList.toggle("open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Close menu" : "Menu");
    };
    toggle.addEventListener("click", function () {
      setMenu(!links.classList.contains("open"));
    });
    links.addEventListener("click", function (e) {
      if (e.target.closest("a")) setMenu(false);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && links.classList.contains("open")) {
        setMenu(false);
        toggle.focus();
      }
    });
    // pointerdown, not click: iOS Safari sends no click for a tap on plain text
    document.addEventListener("pointerdown", function (e) {
      if (!e.target.closest(".nav-links, .nav-toggle")) setMenu(false);
    });
    toggle.parentNode.addEventListener("focusout", function (e) {
      if (e.relatedTarget && !this.contains(e.relatedTarget)) setMenu(false);
    });
  }

  // ---- Homepage: the nav marks whichever section is mid-screen ----
  var homeLink = document.querySelector(".nav-links a[aria-current]");
  var sectionLinks = [].slice.call(document.querySelectorAll('.nav-links a[href^="#"]'));
  if (homeLink && sectionLinks.length && "IntersectionObserver" in window) {
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        sectionLinks.forEach(function (a) {
          if (a.hash === "#" + entry.target.id) a.classList.toggle("active", entry.isIntersecting);
        });
      });
      homeLink.classList.toggle("active", !sectionLinks.some(function (a) {
        return a.classList.contains("active");
      }));
    }, { rootMargin: "-45% 0px -54% 0px" });
    sectionLinks.forEach(function (a) {
      var section = document.querySelector(a.hash);
      if (section) spy.observe(section);
    });
  }

  // ---- Opened at a section: the browser goes there before the web fonts are in,
  // and they move the text. Go there once more when they are, unless this is a
  // reload or Back, or the reader has already set off. ----
  var landing = location.hash && document.getElementById(location.hash.slice(1));
  var visit = performance.getEntriesByType("navigation")[0];
  if (landing && visit && visit.type === "navigate") {
    landing.classList.remove("reveal");   // its entrance would shift where it measures
    var setOff = false;
    ["wheel", "pointerdown", "keydown"].forEach(function (type) {
      window.addEventListener(type, function () { setOff = true; }, { once: true, passive: true });
    });
    window.addEventListener("load", function () {
      document.fonts.ready.then(function () {
        if (!setOff) landing.scrollIntoView();
      });
    });
  }

  // ---- Scroll-reveal (single + stagger) ----
  var reveals = document.querySelectorAll(".reveal, .reveal-stagger");
  if ("IntersectionObserver" in window && reveals.length) {
    // Only now is it safe to hide anything: the observer exists and is about
    // to run. Until this class lands, .reveal elements render normally.
    document.documentElement.classList.add("reveal-on");
    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-in");
            io.unobserve(entry.target);
          }
        });
      },
      // threshold MUST stay 0. A ratio of 0.12 meant an element had to show
      // 12% of its own area, which a section taller than ~8x the viewport can
      // never do -- on phones, where text reflows much taller, whole sections
      // of an article stayed invisible permanently.
      { threshold: 0, rootMargin: "0px 0px -8% 0px" }
    );
    reveals.forEach(function (el) { io.observe(el); });

    // Safety net for deep-links and restored scroll positions: anything
    // already at or above the viewport reveals immediately, one-shot.
    var revealInView = function () {
      var vh = window.innerHeight || document.documentElement.clientHeight;
      reveals.forEach(function (el) {
        if (el.classList.contains("is-in")) return;
        var rect = el.getBoundingClientRect();
        if (rect.top < vh && rect.bottom > 0) {
          el.classList.add("is-in");
          io.unobserve(el);
        }
      });
    };
    window.addEventListener("load", revealInView, { once: true });
    window.addEventListener("pageshow", revealInView);
    if (location.hash) setTimeout(revealInView, 80);

    // Backstop: if the observer ever fails to fire, scrolling still reveals
    // whatever has come into view, so no content can be scrolled past while
    // invisible. Costs nothing once everything has revealed.
    var ticking = false;
    var onScroll = function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        ticking = false;
        revealInView();
        for (var i = 0; i < reveals.length; i++) {
          if (!reveals[i].classList.contains("is-in")) return;
        }
        window.removeEventListener("scroll", onScroll);
        window.removeEventListener("resize", onScroll);
      });
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
  } else {
    reveals.forEach(function (el) { el.classList.add("is-in"); });
  }

  // ---- Nav scroll-state via sentinel (no scroll listeners) ----
  var nav = document.querySelector(".nav");
  if (nav && "IntersectionObserver" in window) {
    var navSentinel = document.createElement("div");
    navSentinel.setAttribute("aria-hidden", "true");
    navSentinel.style.cssText =
      "position:absolute;top:0;left:0;width:1px;height:40px;pointer-events:none;";
    document.body.prepend(navSentinel);
    new IntersectionObserver(function (entries) {
      nav.classList.toggle("is-scrolled", !entries[0].isIntersecting);
    }).observe(navSentinel);
  }

  // ---- Back-to-top: injected, shown after the first screenful ----
  if ("IntersectionObserver" in window) {
    var topBtn = document.createElement("button");
    topBtn.className = "back-to-top";
    topBtn.setAttribute("aria-label", "Back to top");
    topBtn.innerHTML =
      '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="square"><path d="M12 19V5M5 12l7-7 7 7"/></svg>';
    document.body.appendChild(topBtn);

    var topSentinel = document.createElement("div");
    topSentinel.setAttribute("aria-hidden", "true");
    topSentinel.style.cssText =
      "position:absolute;top:0;left:0;width:1px;height:85vh;pointer-events:none;";
    document.body.prepend(topSentinel);
    new IntersectionObserver(function (entries) {
      topBtn.classList.toggle("show", !entries[0].isIntersecting);
    }).observe(topSentinel);

    topBtn.addEventListener("click", function () {
      window.scrollTo({ top: 0 });
    });
  }

  // ---- Homepage entrance: the heading is split so it can settle in word by
  // word, then letter by letter across the gold accent. The animations live in
  // CSS and start on their own, so if this throws the heading is still there. ----
  (function heroIntro() {
    var title = document.querySelector(".intro .hero-title");
    if (!title || reduceMotion.matches) return;

    title.setAttribute("aria-label", title.textContent.replace(/\s+/g, " ").trim());

    var order = [];
    var split = function (node, cls) {
      var parts = cls === "l" ? node.textContent.split("")
                              : node.textContent.split(/(\s+)/);
      var frag = document.createDocumentFragment();
      parts.forEach(function (part) {
        if (!part) return;
        if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
        var outer = document.createElement("span");
        outer.className = cls;
        outer.setAttribute("aria-hidden", "true");   // the label above reads the title whole
        var inner = document.createElement("span");
        inner.textContent = part;
        outer.appendChild(inner);
        frag.appendChild(outer);
        order.push({ el: inner, type: cls });
      });
      node.parentNode.replaceChild(frag, node);
    };
    var walk = function (el, cls) {
      [].slice.call(el.childNodes).forEach(function (n) {
        if (n.nodeType === 3 && n.textContent.trim()) split(n, cls);
        else if (n.nodeType === 1) walk(n, n.classList.contains("gold-accent") ? "l" : cls);
      });
    };
    walk(title, "w");

    var t = 120;
    order.forEach(function (item, i) {
      if (i > 0) t += item.type === "l" ? 26 : 55;
      item.el.style.animationDelay = t + "ms";
    });
  })();

  // ---- Archive: live keyword search plus topic filters. The state lives in
  // the URL (?q=&topic=), so results can be linked to and survive Back. ----
  var archive = document.querySelector(".section-archive");
  if (archive) {
    var gallery = archive.querySelector(".gallery");
    var cards = [].slice.call(gallery.querySelectorAll(".article-card"));
    var pills = [].slice.call(archive.querySelectorAll(".filter-pill"));
    var pillRow = archive.querySelector(".filters");
    var status = archive.querySelector(".results-status");
    var form = archive.closest("main").querySelector(".search");
    var input = form.querySelector("input");
    var topicNames = {};
    var topic = "all";

    var inTopic = function (card, t) {
      return t === "all" || card.dataset.categories.split(",").indexOf(t) !== -1;
    };
    pills.forEach(function (pill) {
      var t = pill.dataset.filter;
      topicNames[t] = pill.textContent.trim();
      var badge = document.createElement("span");
      badge.className = "count";
      badge.textContent = cards.filter(function (card) { return inTopic(card, t); }).length;
      pill.append(" ", badge);
    });

    // Lower case, no accents, every run of punctuation a single space
    var plain = function (s) {
      return " " + s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
        .replace(/[^\p{L}\p{N}]+/gu, " ").trim();
    };
    var texts = cards.map(function (card) {
      var topics = card.dataset.categories.split(",").map(function (t) { return topicNames[t]; });
      return plain([card.textContent, card.dataset.keywords].concat(topics).join(" "));
    });

    var empty = document.createElement("div");
    empty.className = "gallery-empty";
    empty.hidden = true;
    empty.innerHTML = '<h3></h3><p></p><button type="button" class="btn btn-ghost">Show all articles</button>';
    gallery.appendChild(empty);

    var render = function (animate) {
      var query = input.value.trim();
      // Words match from their start, so "AI" does not find "Naira". Only one that
      // starts no word in the archive, like "coin", may match inside "stablecoin".
      var words = plain(query).split(" ").filter(Boolean).map(function (w) {
        return texts.some(function (text) { return text.indexOf(" " + w) !== -1; }) ? " " + w : w;
      });
      var hits = cards.filter(function (card, i) {
        return inTopic(card, topic) && words.every(function (w) { return texts[i].indexOf(w) !== -1; });
      });

      animate = animate && !reduceMotion.matches && !!gallery.getAnimations;
      var before = animate && cards.map(function (card) {
        return card.hidden ? null : { at: card.getBoundingClientRect(), opacity: getComputedStyle(card).opacity };
      });
      // The last change may still be gliding, which would shift where the cards measure next
      if (animate) cards.forEach(function (card) {
        card.getAnimations().forEach(function (glide) { glide.cancel(); });
      });
      cards.forEach(function (card) { card.hidden = hits.indexOf(card) === -1; });

      var scope = topic === "all" ? "" : " in " + topicNames[topic];
      var quoted = words.length ? "\u201c" + query + "\u201d" : "";
      empty.hidden = hits.length > 0;
      empty.querySelector("h3").textContent = quoted ? "No articles" + scope + " match " + quoted + "." : "Nothing on this topic yet.";
      empty.querySelector("p").textContent = quoted
        ? "Try another word, or browse the full archive."
        : "Browse the full archive, or pitch us the piece that should fill it.";
      status.textContent = !scope && !quoted
        ? "Showing all " + cards.length + " articles, newest first."
        : "Showing " + hits.length + (hits.length === 1 ? " article" : " articles") + scope + (quoted ? " for " + quoted : "") + ".";

      pills.forEach(function (pill) {
        var on = pill.dataset.filter === topic;
        pill.classList.toggle("active", on);
        pill.setAttribute("aria-pressed", on ? "true" : "false");
      });

      // Cards that stay glide to their new place; cards that return ease in
      if (animate) hits.forEach(function (card) {
        var was = before[cards.indexOf(card)];
        var now = card.getBoundingClientRect();
        var from = !was ? { opacity: 0, transform: "translateY(16px)" }
          : { opacity: was.opacity, transform: "translate(" + (was.at.left - now.left) + "px, " + (was.at.top - now.top) + "px)" };
        card.animate([from, {}], { duration: 450, easing: "cubic-bezier(0.22, 0.61, 0.36, 1)" });
      });
    };

    var save = function () {
      var params = new URLSearchParams();
      if (input.value.trim()) params.set("q", input.value.trim());
      if (topic !== "all") params.set("topic", topic);
      var qs = params.toString();
      try {
        history.replaceState(null, "", location.pathname + (qs ? "?" + qs : "") + location.hash);
      } catch (e) { /* a copy shown in a sandboxed frame has no address of its own */ }
    };
    var saving = 0;
    var change = function () {
      gallery.classList.remove("reveal-stagger");   // its entrance would replay on every returning card
      render(true);
      // After a pause in the typing: Safari allows only 100 address changes in 30 seconds
      clearTimeout(saving);
      saving = setTimeout(save, 250);
    };

    // On phones the topics are one swipeable row: keep the chosen one in sight
    var showPill = function (behavior) {
      var pill = pillRow.querySelector(".active").getBoundingClientRect();
      var row = pillRow.getBoundingClientRect();
      pillRow.scrollBy({ left: pill.left - row.left - (row.width - pill.width) / 2, behavior: behavior });
    };

    input.addEventListener("input", change);
    status.tabIndex = -1;
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      status.focus({ preventScroll: true });
      // A moment later: Firefox first scrolls to the search box, which would stop the glide
      requestAnimationFrame(function () { archive.scrollIntoView(); });
    });
    pills.forEach(function (pill) {
      pill.addEventListener("click", function () {
        topic = pill.dataset.filter;
        change();
        showPill(reduceMotion.matches ? "auto" : "smooth");
      });
    });
    empty.querySelector("button").addEventListener("click", function () {
      input.value = "";
      topic = "all";
      change();
      showPill("auto");
      pills[0].focus();
    });

    var start = new URLSearchParams(location.search);
    input.value = start.get("q") || "";
    if (topicNames.hasOwnProperty(start.get("topic"))) topic = start.get("topic");
    render(false);
    new ResizeObserver(function () { showPill("auto"); }).observe(pillRow);
  }
})();
