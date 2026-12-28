/* Header of every page (main/includes/header.html): menu, models panel, language list, bar -> capsule on scroll. No libraries. */
(function () {
  'use strict';
  var header = document.getElementById('siteHeader');
  if (!header) return;
  var root = document.documentElement, dim = document.getElementById('siteDim');
  var burger = header.querySelector('.sh__burger'), sheet = header.querySelector('.sh__sheet');
  var models = header.querySelector('.sh__models > button'), lang = header.querySelector('.sh__lang-btn');
  var brands = Array.prototype.slice.call(header.querySelectorAll('.sh__brand-btn'));
  var desktop = window.matchMedia('(min-width: 1100px)');

  function isOpen(btn) { return btn.getAttribute('aria-expanded') === 'true'; }
  function set(btn, open) { btn.setAttribute('aria-expanded', String(open)); }
  function setMenu(open) {
    set(burger, open);
    root.classList.toggle('sh-open', open);
    if (open) { set(lang, false); sheet.scrollTop = 0; }
    dock();
  }
  /* a bar at the very top of the page, the floating capsule below it and while the phone menu is open */
  function dock() { header.classList.toggle('is-float', window.scrollY > 8 || isOpen(burger)); }
  window.addEventListener('scroll', dock, { passive: true });
  dock();
  function closeAll() { setMenu(false); set(lang, false); if (desktop.matches) set(models, false); }

  burger.addEventListener('click', function () { setMenu(!isOpen(burger)); });
  dim.addEventListener('click', closeAll);
  lang.addEventListener('click', function () { var open = !isOpen(lang); if (open) setMenu(false); set(lang, open); });
  models.addEventListener('click', function () { set(models, !isOpen(models)); });
  brands.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var open = !isOpen(btn);
      brands.forEach(function (other) { set(other, other === btn && open); });
    });
  });

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    var back = isOpen(burger) ? burger : isOpen(lang) ? lang : desktop.matches && isOpen(models) ? models : null;
    closeAll();
    if (back) back.focus();
  });
  document.addEventListener('click', function (e) {
    if (!lang.parentNode.contains(e.target)) set(lang, false);
    if (desktop.matches && !models.parentNode.contains(e.target)) set(models, false);
  });
  header.addEventListener('focusout', function (e) {
    if (!e.relatedTarget) return;
    if (!lang.parentNode.contains(e.relatedTarget)) set(lang, false);
    if (desktop.matches && !models.parentNode.contains(e.relatedTarget)) set(models, false);
    if (isOpen(burger) && !header.contains(e.relatedTarget)) setMenu(false);
  });
  desktop.addEventListener('change', function () { closeAll(); set(models, false); });
  /* a page restored by the Back button must not come back with the menu open */
  window.addEventListener('pageshow', function (e) { if (e.persisted) closeAll(); });
})();
