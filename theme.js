/* Light / dark mode. Follows the visitor's device setting until they press the toggle; the choice is remembered on this device. */
(function () {
  'use strict';
  var K = 'pw_theme', root = document.documentElement;
  if (root.hasAttribute('data-nodark')) return;
  var mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  function saved() { try { var v = localStorage.getItem(K); return v === 'light' || v === 'dark' ? v : null; } catch (e) { return null; } }
  function current() { return saved() || (mq && mq.matches ? 'dark' : 'light'); }
  function paint() {
    var t = current(); root.setAttribute('data-theme', t);
    var b = document.getElementById('pw-theme-toggle');
    if (b) { b.setAttribute('aria-pressed', t === 'dark' ? 'true' : 'false'); var l = t === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'; b.setAttribute('aria-label', l); b.title = l; }
    var m = document.querySelector('meta[name=theme-color]'); if (m) m.setAttribute('content', t === 'dark' ? '#0d1626' : '#142D4C');
  }
  paint();
  if (mq && mq.addEventListener) mq.addEventListener('change', function () { if (!saved()) paint(); });
  function mount() {
    if (document.getElementById('pw-theme-toggle')) return;
    var host = document.querySelector('header.nb .wrap') || document.querySelector('.top'); if (!host) return;
    var b = document.createElement('button'); b.type = 'button'; b.id = 'pw-theme-toggle'; b.className = 'theme-toggle';
    b.innerHTML = '<svg class="moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg><svg class="sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>';
    b.addEventListener('click', function () { var n = current() === 'dark' ? 'light' : 'dark'; try { localStorage.setItem(K, n); } catch (e) { } paint(); });
    var out = host.querySelector('#logoutBtn'); if (out) host.insertBefore(b, out); else host.appendChild(b); paint();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
})();
