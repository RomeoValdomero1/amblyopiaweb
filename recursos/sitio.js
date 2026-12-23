/* Mejoras sobre una página que ya funciona sin JavaScript. */
(() => {
  const $ = (s, d = document) => d.querySelector(s), $$ = (s, d = document) => [...d.querySelectorAll(s)];
  const quieto = matchMedia('(prefers-reduced-motion: reduce)');
  const ver = (els, fn, op) => { const o = new IntersectionObserver(es => es.forEach(e => fn(e, o)), op); els.forEach(e => o.observe(e)); return o; };

  // El menú del celular se cierra al elegir una sección
  const menu = $('#menu');
  menu.addEventListener('click', e => { if (e.target.closest('a')) menu.hidePopover?.(); });

  // Títulos: de borroso a nítido, una sola vez y solo si todavía no se ven
  if (!quieto.matches) {
    const t = $$('.enfocar').filter(e => e.getBoundingClientRect().top > innerHeight);
    t.forEach(e => e.classList.add('borroso'));
    ver(t, (e, o) => { if (e.isIntersecting) { e.target.classList.remove('borroso'); o.unobserve(e.target); } }, { rootMargin: '0px 0px -12% 0px' });
  }

  // Sección actual en el menú
  const enlaces = new Map($$('.menu-ancho a').map(a => [a.hash.slice(1), a]));
  ver($$('main > section'), e => {
    if (!e.isIntersecting) return;
    enlaces.forEach(a => a.removeAttribute('aria-current'));
    enlaces.get(e.target.id)?.setAttribute('aria-current', 'true');
  }, { rootMargin: '-45% 0px -50% 0px' });

  // Botón de WhatsApp del celular: se esconde donde ya hay botones a la vista
  const flota = $('.flotante'), tapan = new Set();
  ver([$('#hero'), $('#cta')], e => { if (e.isIntersecting) tapan.add(e.target); else tapan.delete(e.target); flota.classList.toggle('oculto', tapan.size > 0); }, { threshold: .12 });

  // Riel de ejercicios
  const riel = $('.riel'), botones = $$('[data-riel]'), fichas = $$('li', riel);
  botones[0].parentElement.hidden = false;
  botones.forEach(b => b.addEventListener('click', () => riel.scrollBy({ left: b.dataset.riel * (fichas[1].offsetLeft - fichas[0].offsetLeft), behavior: quieto.matches ? 'auto' : 'smooth' })));
  ver([fichas[0], fichas.at(-1)], e => { botones[e.target === fichas[0] ? 0 : 1].disabled = e.isIntersecting; }, { root: riel, threshold: .95 });

  // Los ojos siguen al cursor
  if (quieto.matches || !matchMedia('(pointer: fine)').matches) return;
  const ojito = $('.ojito'), ojo = document.createElement('span'); ojo.className = 'ojo';
  const capas = ['esclera', 'iris'].map(n => { const i = new Image(); i.alt = ''; i.src = `imagenes/web/ojito-heroe-${n}.webp`; return i; });
  Promise.all(capas.map(i => i.decode())).then(() => { ojo.append(...capas); ojito.append(ojo); }).catch(() => {});
  const miran = $$('[data-mirada]'), tope = v => Math.max(-1, Math.min(1, v)); let x = 0, y = 0, pedido = 0;
  const mirar = () => {
    pedido = 0;
    miran.forEach(m => {
      const c = m.getBoundingClientRect(); if (c.bottom < 0 || c.top > innerHeight) return;
      const dx = tope((x - c.left - c.width / 2) / (innerWidth * .4)), dy = tope((y - c.top - c.height * .36) / (innerHeight * .5));
      // el ojito ya mira a la izquierda: tiene más recorrido hacia la derecha
      m.style.setProperty('--mx', (m === ojito ? dx * (dx < 0 ? 2 : 9) : dx * 14).toFixed(2));
      m.style.setProperty('--my', (dy * (m === ojito ? 2.2 : 12)).toFixed(2));
    });
  };
  addEventListener('pointermove', e => { x = e.clientX; y = e.clientY; pedido ||= requestAnimationFrame(mirar); }, { passive: true });
})();
