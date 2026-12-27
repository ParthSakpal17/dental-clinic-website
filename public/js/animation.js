/* ===========================================================
   animation.js — Vikrant Kavitake Dental Clinic
   Minimal vanilla JS. Deleting this file (and its <script>
   tag) removes all scroll-triggered motion; static content
   and layout are completely unaffected.
   =========================================================== */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 3. Fade-up elements with .animate-on-scroll — once only
  var revealEls = document.querySelectorAll(".animate-on-scroll");
  if (reduceMotion || !("IntersectionObserver" in window)) {
    revealEls.forEach(function (el) { el.classList.add("is-visible"); });
  } else if (revealEls.length) {
    var revealObserver = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            revealObserver.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.15 }
    );
    revealEls.forEach(function (el) { revealObserver.observe(el); });
  }

  // 6. Technology progress bars — animate width when visible, once only
  var consoleRows = document.querySelectorAll(".console-row");
  consoleRows.forEach(function (row) {
    var fill = row.querySelector(".console-bar__fill");
    if (!fill) return;
    var target = fill.style.width || getComputedStyle(fill).width;
    fill.style.setProperty("--fill-target", target);
  });

  if (reduceMotion || !("IntersectionObserver" in window)) {
    consoleRows.forEach(function (row) { row.classList.add("is-visible"); });
  } else if (consoleRows.length) {
    var barObserver = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            barObserver.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.4 }
    );
    consoleRows.forEach(function (row) { barObserver.observe(row); });
  }

  // 5. Testimonial track — brief fade class while scrolling/changing slide
  var track = document.getElementById("testimonialTrack");
  if (track && !reduceMotion) {
    var fadeTimeout;
    var triggerFade = function () {
      track.classList.add("is-scrolling");
      clearTimeout(fadeTimeout);
      fadeTimeout = setTimeout(function () {
        track.classList.remove("is-scrolling");
      }, 220);
    };
    var prevBtn = document.getElementById("prevTestimonial");
    var nextBtn = document.getElementById("nextTestimonial");
    if (prevBtn) prevBtn.addEventListener("click", triggerFade);
    if (nextBtn) nextBtn.addEventListener("click", triggerFade);
  }
})();
