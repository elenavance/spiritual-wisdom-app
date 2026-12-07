(() => {
  const reduceMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const revealSelector = "[data-reveal], [data-reveal-stagger], .reveal, .reading-dashboard > .panel, .profile-page > .panel";
  const revealItems = [...document.querySelectorAll(revealSelector)];
  document.querySelectorAll("[data-element-chart]").forEach((chart) => {
    [...chart.querySelectorAll("[data-element-meter]")].forEach((meter, index) => {
      meter.style.setProperty("--element-delay", `${Math.min(index, 4) * 65}ms`);
    });
  });
  let observer = null;

  // Content stays visible without JavaScript, without IntersectionObserver, or
  // whenever the visitor prefers reduced motion.
  if (!reduceMotion && revealItems.length && "IntersectionObserver" in window) {
    document.documentElement.classList.add("motion-ready");
    observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      });
    }, {
      threshold: 0.01,
      rootMargin: "0px 0px 120px 0px",
    });

    revealItems.forEach((item) => {
      if (item.hasAttribute("data-reveal-stagger")) {
        const siblings = [...item.parentElement.querySelectorAll(":scope > [data-reveal-stagger]")];
        const delay = Math.min(Math.max(siblings.indexOf(item), 0), 3) * 55;
        item.style.setProperty("--reveal-delay", `${delay}ms`);
      }
      observer.observe(item);
    });

    // Never leave keyboard focus inside visually concealed content.
    document.addEventListener("focusin", (event) => {
      const item = event.target.closest?.(revealSelector);
      if (!item) return;
      item.classList.add("is-visible");
      observer?.unobserve(item);
    });
  }

  const finishNotice = document.querySelector("[data-reading-finish-notice]");
  const finishSentinel = document.querySelector("[data-reading-finish]");
  // Keep the fixed notice outside the main/footer stacking contexts so it
  // remains both visible and clickable at the bottom of a long reading.
  if (finishNotice) document.body.appendChild(finishNotice);
  if (finishNotice && finishSentinel && "IntersectionObserver" in window) {
    const finishObserver = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      finishNotice.hidden = false;
      requestAnimationFrame(() => finishNotice.classList.add("is-visible"));
      finishObserver.disconnect();
    }, { threshold: 0.1 });
    finishObserver.observe(finishSentinel);
  } else if (finishNotice) {
    // Older browsers without IntersectionObserver still receive the completion
    // prompt; reduced-motion users get the same notice without its transition.
    finishNotice.hidden = false;
    finishNotice.classList.add("is-visible");
  }

  document.querySelectorAll("[data-dismiss-reading-finish]").forEach((button) => {
    button.addEventListener("click", () => {
      const notice = button.closest("[data-reading-finish-notice]");
      if (!notice) return;
      notice.classList.remove("is-visible");
      window.setTimeout(() => { notice.hidden = true; }, reduceMotion ? 0 : 220);
    });
  });

  // The submit event only fires after native required-field validation passes.
  // This feedback is progressive enhancement; the form still submits normally.
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement) || !form.hasAttribute("data-submit-feedback")) return;

    const button = event.submitter;
    const pendingLabel = button?.dataset.pendingLabel;
    if (!button || !pendingLabel || button.disabled) return;

    form.setAttribute("aria-busy", "true");
    button.setAttribute("aria-busy", "true");
    button.classList.add("is-pending");
    button.textContent = pendingLabel;
    button.disabled = true;
  }, true);
})();
