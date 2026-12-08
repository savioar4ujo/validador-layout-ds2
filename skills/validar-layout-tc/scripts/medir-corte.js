() => {
  // Troque os dois marcadores antes de usar. Deixe '' no que não for usar.
  const SELETOR = '__SELETOR__';
  const TEXTO = '__TEXTO__';

  const norm = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const visivel = (el) => {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    return cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0 && r.width > 0 && r.height > 0;
  };
  const descr = (el) =>
    el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') +
    [...el.classList].slice(0, 3).map((c) => '.' + c).join('');

  let alvos = SELETOR ? [...document.querySelectorAll(SELETOR)] : [...document.querySelectorAll('body *')];
  if (TEXTO) {
    const t = norm(TEXTO).toLowerCase();
    alvos = alvos.filter((el) => {
      const own = norm(el.innerText || el.getAttribute('aria-label') || el.value || el.placeholder || '').toLowerCase();
      return own.includes(t) && ![...el.children].some((c) => norm(c.innerText).toLowerCase().includes(t));
    });
  }

  const vw = { left: 0, top: 0, right: innerWidth, bottom: innerHeight };
  const resultado = alvos.slice(0, 20).map((el) => {
    const r = el.getBoundingClientRect();
    if (!visivel(el)) return { el: descr(el), visivel: false };
    let box = { left: r.left, top: r.top, right: r.right, bottom: r.bottom };
    let cortador = null;
    for (let p = el.parentElement; p; p = p.parentElement) {
      const cs = getComputedStyle(p);
      if (cs.overflowX === 'visible' && cs.overflowY === 'visible') continue;
      const pr = p.getBoundingClientRect();
      const clip = {
        left: cs.overflowX === 'visible' ? box.left : Math.max(box.left, pr.left + p.clientLeft),
        right: cs.overflowX === 'visible' ? box.right : Math.min(box.right, pr.left + p.clientLeft + p.clientWidth),
        top: cs.overflowY === 'visible' ? box.top : Math.max(box.top, pr.top + p.clientTop),
        bottom: cs.overflowY === 'visible' ? box.bottom : Math.min(box.bottom, pr.top + p.clientTop + p.clientHeight),
      };
      if (clip.left > box.left + 0.5 || clip.right < box.right - 0.5 || clip.top > box.top + 0.5 || clip.bottom < box.bottom - 0.5) {
        if (!cortador) cortador = descr(p) + (p.scrollWidth > p.clientWidth + 1 ? ' (tem rolagem horizontal)' : '');
      }
      box = clip;
    }
    box = {
      left: Math.max(box.left, vw.left), right: Math.min(box.right, vw.right),
      top: Math.max(box.top, vw.top), bottom: Math.min(box.bottom, vw.bottom),
    };
    const area = r.width * r.height;
    const vis = Math.max(0, box.right - box.left) * Math.max(0, box.bottom - box.top);
    return {
      el: descr(el),
      texto: norm(el.innerText || el.getAttribute('aria-label') || el.value).slice(0, 60),
      visivel: true,
      pctCortado: Math.round((1 - vis / area) * 100),
      pxPerdidosL: Math.round(r.width - Math.max(0, box.right - box.left)),
      pxPerdidosA: Math.round(r.height - Math.max(0, box.bottom - box.top)),
      cortador,
      textoTruncado: el.scrollWidth > el.clientWidth + 1,
      temTooltip: !!(el.title || el.getAttribute('aria-label') || el.closest('[title],[vrctooltip],[ng-reflect-tooltip]')),
    };
  });
  return { viewport: `${innerWidth}x${innerHeight}`, encontrados: alvos.length, resultado };
}
