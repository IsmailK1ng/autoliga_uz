/* Showrooms page: a card and its pin on the map light up together (main/templates/main/dealers.html). No libraries. */
(function () {
  'use strict';
  var all = Array.prototype.slice.call(document.querySelectorAll('[data-dealer], [data-pin]'));
  var idOf = function (el) { return el.dataset.dealer || el.dataset.pin; };
  function light(id) { all.forEach(function (el) { el.classList.toggle('is-active', idOf(el) === id); }); }
  all.forEach(function (el) {
    ['pointerenter', 'focusin', 'click'].forEach(function (type) { el.addEventListener(type, function () { light(idOf(el)); }); });
  });
})();
