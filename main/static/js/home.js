/* Home page: catalogue filters, dialogs, callback form (main/templates/main/home.html). No libraries. */
(function () {
  'use strict';
  var $ = function (s, root) { return (root || document).querySelector(s); };
  var $$ = function (s, root) { return Array.prototype.slice.call((root || document).querySelectorAll(s)); };

  var dialogs = typeof HTMLDialogElement === 'function' && 'showModal' in HTMLDialogElement.prototype;
  var icon = function (name) { return '<svg class="h-i" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-' + name + '"/></svg>'; };
  var plainClick = function (e) { return !(e.metaKey || e.ctrlKey || e.shiftKey || e.button); };

  /* ---------- header (includes/header.html): app.js does this on the other pages ---------- */
  var root = document.documentElement, burger = $('#header .mxd-nav__hamburger'), overlay = $('#header .mxd-menu__wrapper');
  var brandsItem = $('#main-menu .main-menu__item--brands');
  if (burger && overlay) {
    var setMenu = function (open) {
      root.classList.toggle('menu-open', open);
      burger.setAttribute('aria-expanded', String(open));
    };
    burger.setAttribute('role', 'button');
    burger.setAttribute('aria-label', burger.closest('nav').querySelector('.main-menu__content').getAttribute('aria-label'));
    setMenu(false);
    burger.addEventListener('click', function (e) { e.preventDefault(); setMenu(!root.classList.contains('menu-open')); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && root.classList.contains('menu-open')) { setMenu(false); burger.focus(); }
    });
    window.matchMedia('(min-width: 1200px)').addEventListener('change', function () { setMenu(false); });
  }
  if (brandsItem) {
    $('.main-menu__toggle', brandsItem).addEventListener('click', function () { brandsItem.classList.toggle('open'); });
  }

  /* ---------- dialogs ---------- */
  $$('dialog.h-dialog').forEach(function (dialog) {
    $('[data-close]', dialog).addEventListener('click', function () { dialog.close(); });
    dialog.addEventListener('click', function (e) {
      if (e.target !== dialog) return;
      var r = dialog.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
    });
  });
  if (dialogs) {
    $$('[data-dialog]').forEach(function (el) {
      el.addEventListener('click', function (e) { e.preventDefault(); $('#' + el.dataset.dialog).showModal(); });
    });
  }

  /* ---------- catalogue: filters, brand tabs, comparison ---------- */
  var section = $('#cars'), openCallback = function () {};
  if (section) {
    var cars = $$('.h-car', section), tabs = $$('.h-tabs a', section), filters = $('#carFilters');
    var more = $('#carMore'), empty = $('#carEmpty'), chips = $('#filterChips'), pickRow = $('#pickChips');
    var limit = Number(section.dataset.visible) || cars.length, brand = '', expanded = false, picked = [];
    var field = function (name) { return filters.elements[name]; };
    var value = function (name) { return field(name) ? field(name).value : ''; };
    var bySlug = function (slug) { return cars.filter(function (c) { return c.dataset.slug === slug; })[0]; };
    var chip = function (parent, text, onClick) {
      var el = document.createElement('button');
      el.type = 'button';
      el.className = 'h-chip';
      el.innerHTML = '<span></span>' + icon('close');
      el.firstChild.textContent = text;
      el.addEventListener('click', onClick);
      parent.appendChild(el);
    };

    var applyFilters = function () {
      var budget = Number(value('budget')), fuel = value('fuel');
      var matched = cars.filter(function (car) {
        var price = Number(car.dataset.price);
        return (!brand || car.dataset.brand === brand) && (!fuel || car.dataset.fuel === fuel) &&
          (!budget || (price && price <= budget));
      });
      var short = !expanded && !brand && !budget && !fuel && matched.length > limit;
      cars.forEach(function (car) {
        var i = matched.indexOf(car);
        car.hidden = i < 0 || (short && i >= limit);
      });
      tabs.forEach(function (tab) { tab.setAttribute('aria-current', String(tab.dataset.brand === brand)); });
      more.hidden = !short;
      $('span', more).textContent = matched.length;
      empty.hidden = matched.length > 0;
      chips.textContent = '';
      ['budget', 'fuel'].forEach(function (name) {
        if (!value(name)) return;
        chip(chips, field(name).selectedOptions[0].textContent, function () { field(name).value = ''; applyFilters(); });
      });
      chips.hidden = !chips.children.length;
      $('#filterButton').classList.toggle('is-on', !chips.hidden);
    };
    var pickBrand = function (slug) { brand = slug; applyFilters(); };

    tabs.forEach(function (tab) {
      tab.addEventListener('click', function (e) {
        if (!plainClick(e)) return;
        e.preventDefault();
        pickBrand(tab.dataset.brand);
      });
    });
    $$('[data-brand-link]').forEach(function (link) {
      link.addEventListener('click', function (e) {
        if (!plainClick(e)) return;
        e.preventDefault();
        filters.reset();
        pickBrand(link.dataset.brandLink);
        section.scrollIntoView();
      });
    });
    $$('[data-reset]').forEach(function (el) {
      el.addEventListener('click', function () { filters.reset(); expanded = true; pickBrand(''); });
    });
    more.addEventListener('click', function () {
      expanded = true;
      applyFilters();
      var next = $('.h-car__link', cars[limit]);
      if (next) next.focus({ preventScroll: true });
    });
    $('[data-clear]', filters).addEventListener('click', function () { filters.reset(); applyFilters(); });
    filters.addEventListener('submit', function (e) {
      e.preventDefault();
      applyFilters();
      $('#filterDialog').close();
      section.scrollIntoView();
    });
    applyFilters();

    if (dialogs) {
      var compare = $('#compareDialog'), sides = $$('.h-compare > div', compare), diff = $('.h-compare__diff', compare);
      var money = function (n) { return String(n).replace(/\B(?=(\d{3})+$)/g, '\u00a0') + '\u00a0' + compare.dataset.sum; };
      var trimsOf = function (car) { return JSON.parse($('script', car).textContent); };
      var prices = [null, null];

      var drawPrice = function (i) {
        var side = sides[i], car = bySlug($('[data-model]', side).value), trims = trimsOf(car);
        prices[i] = trims.length ? trims[$('[data-trim]', side).selectedIndex].price : Number(car.dataset.price) || null;
        $('strong', side).textContent = prices[i] ? money(prices[i]) : compare.dataset.request;
        diff.hidden = !(prices[0] && prices[1]);
        $('b', diff).textContent = diff.hidden ? '' : money(Math.abs(prices[0] - prices[1]));
      };
      var drawSide = function (i) {
        var side = sides[i], car = bySlug($('[data-model]', side).value), trims = trimsOf(car), select = $('[data-trim]', side);
        var from = $('.h-car__link img', car), img = $('img', side), fuel = $('.h-car__top span', car).textContent.trim();
        img.src = from.currentSrc || from.src;
        img.alt = car.dataset.title;
        select.textContent = '';
        (trims.length ? trims : [{ name: '—' }]).forEach(function (t) { select.add(new Option(t.name)); });
        select.disabled = trims.length < 2;
        $('p b', side).textContent = fuel || '—';
        $('a', side).href = $('.h-car__link', car).href;
        drawPrice(i);
      };
      sides.forEach(function (side, i) {
        $('[data-model]', side).addEventListener('change', function () { drawSide(i); });
        $('[data-trim]', side).addEventListener('change', function () { drawPrice(i); });
      });
      var drawPicks = function () {
        var box = $('div', pickRow);
        box.textContent = '';
        cars.forEach(function (car) {
          var on = picked.indexOf(car.dataset.slug) >= 0, button = $('.h-pick', car);
          button.setAttribute('aria-pressed', String(on));
          button.innerHTML = icon(on ? 'check' : 'compare');
        });
        picked.forEach(function (slug) { chip(box, bySlug(slug).dataset.title, function () { toggle(slug); }); });
        pickRow.hidden = !picked.length;
        $('.h-btn span', pickRow).textContent = picked.length;
      };
      var toggle = function (slug) {
        var i = picked.indexOf(slug);
        if (i >= 0) picked.splice(i, 1);
        else picked = picked.concat(slug).slice(-2);           // two at most: the oldest one leaves
        drawPicks();
      };
      cars.forEach(function (car) {
        $('.h-pick', car).hidden = false;
        $('.h-pick', car).addEventListener('click', function () { toggle(car.dataset.slug); });
      });
      $$('[data-compare]').forEach(function (el) {
        el.addEventListener('click', function (e) {
          e.preventDefault();
          var pair = picked.concat(cars.map(function (c) { return c.dataset.slug; }).filter(function (s) { return picked.indexOf(s) < 0; }));
          sides.forEach(function (side, i) { $('[data-model]', side).value = pair[i] || pair[0]; drawSide(i); });
          compare.showModal();
        });
      });
      $('[data-both]', compare).addEventListener('click', function () {
        var names = sides.map(function (side) { return bySlug($('[data-model]', side).value).dataset.title; });
        compare.close();
        openCallback({ title: names[0] === names[1] ? names[0] : names.join(' + '), model: '', brand: '' });
      });
      $('.h-tools', section).hidden = false;
    }
  }

  /* without <dialog> support the callback links simply open the contact page */
  var callback = $('#callbackDialog');
  if (!callback || !dialogs) return;
  var form = $('#contactForm'), carLine = $('.h-form__car', form), status = $('.h-form__status', form);
  var car = { title: '', model: '', brand: '' };

  openCallback = function (about) {
    car = about;
    carLine.hidden = !car.title;
    $('b', carLine).textContent = car.title;
    say('', false);
    form.dataset.trackQuietFocus = '1';          // opening the dialog is not a form_start
    callback.showModal();
    delete form.dataset.trackQuietFocus;
  };
  $$('[data-callback]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      if (!plainClick(e)) return;
      e.preventDefault();
      openCallback({ title: el.dataset.car || el.dataset.topic || '', model: el.dataset.model || '', brand: el.dataset.brandSlug || '' });
    });
  });

  /* ---------- callback form: same API and dataLayer events as the old home form ---------- */
  var phone = form.elements.phone, button = $('button[type=submit]', form), sending = false;
  var ctx = function () {
    return { form_type: 'contact', car_model: car.model, car_brand: car.brand, dealer: '', page_type: 'home' };
  };
  function say(text, ok) { status.textContent = text; status.classList.toggle('is-ok', !!ok); }
  function digits() {
    var d = phone.value.replace(/\D/g, '');
    if (d.indexOf('998') === 0) d = d.slice(3);
    return d.slice(0, 9);
  }
  if (window.autoligaTrack) window.autoligaTrack.watchFormStart(form, ctx);

  phone.addEventListener('input', function (e) {
    if (e.inputType && e.inputType.indexOf('delete') === 0) return;   // let the visitor erase freely
    var d = digits();
    phone.value = '+998 ' + [d.slice(0, 2), d.slice(2, 5), d.slice(5, 7), d.slice(7, 9)].filter(Boolean).join(' ');
  });
  form.addEventListener('input', function (e) { e.target.removeAttribute('aria-invalid'); });

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    if (sending) return;
    var badPhone = digits().length !== 9;
    phone.setCustomValidity(badPhone ? form.dataset.badPhone : '');
    var invalid = $$('input, select', form).filter(function (el) { return !el.validity.valid; });
    if (invalid.length) {
      invalid.forEach(function (el) { el.setAttribute('aria-invalid', 'true'); });
      say(invalid[0] === phone ? form.dataset.badPhone : invalid[0].validationMessage, false);
      invalid[0].focus();
      return;
    }
    sending = true;
    button.disabled = true;
    var label = button.textContent, d = digits(), uid = null;
    button.textContent = form.dataset.sending;
    try { uid = sessionStorage.getItem('amo_visitor_uid'); } catch (err) { /* storage blocked */ }
    try {
      var response = await fetch('/api/uz/contact/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': form.elements.csrfmiddlewaretoken.value },
        body: JSON.stringify({
          name: form.elements.name.value.trim(), region: form.elements.region.value,
          phone: '+998 (' + d.slice(0, 2) + ') ' + d.slice(2, 5) + '-' + d.slice(5, 7) + '-' + d.slice(7, 9),
          product: car.title || null, message: form.elements.message.value,
          referer: document.referrer || location.href,
          utm_data: window.getUTMData ? window.getUTMData() : null, visitor_uid: uid || null
        })
      });
      if (!response.ok) throw new Error('HTTP ' + response.status);
      if (window.autoligaTrack) window.autoligaTrack.leadSubmit(ctx());
      form.reset();
      say(form.dataset.ok, true);
    } catch (err) {
      say(form.dataset.error, false);
    } finally {
      sending = false;
      button.disabled = false;
      button.textContent = label;
    }
  });
})();
