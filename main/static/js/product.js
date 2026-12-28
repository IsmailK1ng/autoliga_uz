/* Model page: photo viewer (main/templates/main/product_detail.html). Without <dialog> a photo opens as a plain link. */
(function () {
  'use strict';
  var viewer = document.getElementById('photoViewer');
  var links = Array.prototype.slice.call(document.querySelectorAll('[data-photo]'));
  if (!viewer || !viewer.showModal || !links.length) return;
  var image = viewer.querySelector('img'), steps = viewer.querySelectorAll('[data-step]'), current = 0;

  function show(i) {
    current = (i + links.length) % links.length;
    image.src = links[current].href;
    image.alt = links[current].querySelector('img').alt;
  }
  links.forEach(function (link, i) {
    link.addEventListener('click', function (e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
      e.preventDefault();
      show(i);
      viewer.showModal();
    });
  });
  Array.prototype.forEach.call(steps, function (button) {
    var step = Number(button.dataset.step);
    button.hidden = step !== 0 && links.length < 2;
    button.addEventListener('click', function () { if (step) show(current + step); else viewer.close(); });
  });
  viewer.addEventListener('click', function (e) { if (e.target === viewer) viewer.close(); });
  viewer.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowLeft') show(current - 1);
    if (e.key === 'ArrowRight') show(current + 1);
  });
})();
