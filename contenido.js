/* Lee contenido.txt y pinta noticias, artículos y versos.
   Formato de cada línea:  fecha | tipo | título | enlace | texto | imagen | categoría  */
(function () {
  var CA = document.documentElement.lang === 'ca';
  var LOC = CA ? 'ca-ES' : 'es-ES';
  var TXT = CA
    ? { todo: 'Tot', noticia: 'Notícies', basketpasion: 'BasketPasion', granadacosta: 'Granada Costa', verso: 'Versos', altres: 'Altres', totes: 'Totes' }
    : { todo: 'Todo', noticia: 'Noticias', basketpasion: 'BasketPasion', granadacosta: 'Granada Costa', verso: 'Versos', altres: 'Otras', totes: 'Todas' };
  var ORDEN = ['noticia', 'basketpasion', 'granadacosta', 'verso'];
  var promesa = null;

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function fecha(txt) {
    var m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(txt);
    if (!m) { var x = /^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/.exec(txt); if (x) m = [0, x[3], x[2], x[1]]; }
    return m ? { d: new Date(+m[1], +m[2] - 1, +m[3]), iso: m[1] + '-' + pad(+m[2]) + '-' + pad(+m[3]) } : null;
  }
  // Mismo algoritmo que generar.py (no cambiar uno sin el otro)
  function slug(t) {
    return t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  }
  function leer() {
    if (!promesa) {
      promesa = fetch('contenido.txt?v=' + Date.now(), { cache: 'no-store' })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
        .then(function (txt) {
          var out = [];
          txt.split(/\r?\n/).forEach(function (linea) {
            linea = linea.trim();
            if (!linea || linea.charAt(0) === '#') return;
            var p = linea.split('|').map(function (x) { return x.trim(); });
            if (p.length < 3 || !p[1] || !p[2]) return;
            var f = fecha(p[0]);
            var it = { f: f ? f.d : null, tipo: p[1].toLowerCase(), titulo: p[2],
                       url: /^https?:\/\//i.test(p[3] || '') ? p[3] : '', texto: p[4] || '', imagen: p[5] || '', cat: p[6] || '' };
            var s = ((f ? f.iso + '-' : '') + slug(p[2])).replace(/-+$/, '');
            it.mini = it.imagen ? 'img-web/' + s + '-mini.jpg' : '';
            if (it.tipo === 'noticia' || (it.tipo === 'granadacosta' && it.texto.trim())) it.pagina = 'noticias/' + s + '.html';
            out.push(it);
          });
          out.sort(function (a, b) { return (b.f ? b.f.getTime() : 0) - (a.f ? a.f.getTime() : 0); });
          return out;
        });
    }
    return promesa;
  }
  function el(tag, cls, txt) { var x = document.createElement(tag); if (cls) x.className = cls; if (txt != null) x.textContent = txt; return x; }
  function fechaTxt(it) { return it.f ? it.f.toLocaleDateString(LOC, { day: 'numeric', month: 'long', year: 'numeric' }) : ''; }
  function enlace(href, cls, txt, externo) {
    var a = el('a', cls, txt); a.href = href;
    if (externo) { a.target = '_blank'; a.rel = 'noopener'; }
    return a;
  }
  function resumen(it) { var r = it.texto.replace(/\s*\/\/\s*/g, ' ').trim(); return r.length > 170 ? r.slice(0, 170) + '…' : r; }
  function etiqueta(txt) { return el('span', 'etq', txt); }

  /* Foto de la tarjeta: primero la miniatura generada; si no existe (por ejemplo si el generador no se ha ejecutado), la foto original. */
  function ponerFoto(m, it) {
    if (!it.mini && !it.imagen) { m.classList.add('vacia'); return; }
    var im = document.createElement('img'), probada = false;
    im.alt = ''; im.loading = 'lazy';
    im.onerror = function () {
      if (!probada && it.imagen) { probada = true; im.src = it.imagen.charAt(0) === '/' ? it.imagen : '/' + it.imagen; }
      else { m.classList.add('vacia'); im.remove(); }
    };
    im.src = it.mini || it.imagen; m.appendChild(im);
  }
  function tNoticia(it) {
    var d = el('div', 'noti');
    var m = el('a', 'mini'); m.href = it.pagina;
    ponerFoto(m, it);
    d.appendChild(m);
    var c = el('div', 'cuerpo'), sm = el('small');
    sm.appendChild(etiqueta(it.cat || (it.tipo === 'noticia' ? TXT.noticia : TXT[it.tipo]))); sm.appendChild(document.createTextNode(fechaTxt(it)));
    c.appendChild(sm); c.appendChild(enlace(it.pagina, 'tit', it.titulo));
    if (it.texto) c.appendChild(el('p', '', resumen(it)));
    d.appendChild(c); return d;
  }
  function tArticulo(it, conEtq) {
    var d = el('div', 'entrada'), sm = el('small');
    if (conEtq) sm.appendChild(etiqueta(TXT[it.tipo] || it.tipo));
    sm.appendChild(document.createTextNode(fechaTxt(it))); d.appendChild(sm);
    d.appendChild(it.url ? enlace(it.url, 'tit', it.titulo, true) : el('span', 'tit sinlink', it.titulo));
    if (it.texto) d.appendChild(el('p', '', resumen(it)));
    return d;
  }
  function tVerso(it, conEtq) {
    var d = el('div', 'verso'), sm = el('small');
    if (conEtq) sm.appendChild(etiqueta(TXT.verso));
    sm.appendChild(document.createTextNode(fechaTxt(it))); d.appendChild(sm);
    var h = el('h3'); h.appendChild(it.url ? enlace(it.url, '', it.titulo, true) : document.createTextNode(it.titulo)); d.appendChild(h);
    var p = el('p', 'poema');
    it.texto.split('/').forEach(function (v, i) { if (i) p.appendChild(document.createElement('br')); p.appendChild(document.createTextNode(v.trim())); });
    d.appendChild(p); return d;
  }
  function tarjeta(it, conEtq) {
    if (it.pagina) return tNoticia(it);
    if (it.tipo === 'verso') return tVerso(it, conEtq);
    return tArticulo(it, conEtq);
  }
  function pintar(c, its, conEtq) {
    c.textContent = '';
    if (!its.length) { c.textContent = c.getAttribute('data-vacio') || ''; return; }
    its.forEach(function (i) { c.appendChild(tarjeta(i, conEtq)); });
  }
  function vacio(c) { if (!c.children.length) c.textContent = c.getAttribute('data-vacio') || ''; }

  function lista(id, tipo, max) {
    var c = document.getElementById(id); if (!c) return;
    leer().then(function (todo) { pintar(c, todo.filter(function (i) { return i.tipo === tipo; }).slice(0, max), false); })
      .catch(function () { vacio(c); });
  }
  function chips(cont, opciones, activo, alElegir) {
    cont.textContent = '';
    opciones.forEach(function (o) {
      var b = el('button', 'chip' + (o.clave === activo ? ' activo' : ''), o.texto); b.type = 'button';
      b.onclick = function () { alElegir(o.clave); }; cont.appendChild(b);
    });
  }
  function hub(idLista, idChips, idChips2) {
    var c = document.getElementById(idLista), c1 = document.getElementById(idChips), c2 = document.getElementById(idChips2);
    if (!c) return;
    leer().then(function (todo) {
      var st = { tipo: 'todo', cat: 'todas' };
      function dibujar() {
        var tipos = ORDEN.filter(function (t) { return todo.some(function (i) { return i.tipo === t; }); });
        chips(c1, [{ clave: 'todo', texto: TXT.todo }].concat(tipos.map(function (t) { return { clave: t, texto: TXT[t] }; })), st.tipo,
          function (k) { st.tipo = k; st.cat = 'todas'; dibujar(); });
        var cats = [];
        if (st.tipo === 'noticia') todo.forEach(function (i) { if (i.tipo === 'noticia') { var k = i.cat || TXT.altres; if (cats.indexOf(k) < 0) cats.push(k); } });
        if (cats.length > 1) chips(c2, [{ clave: 'todas', texto: TXT.totes }].concat(cats.map(function (k) { return { clave: k, texto: k }; })), st.cat,
          function (k) { st.cat = k; dibujar(); }); else c2.textContent = '';
        var its = todo.filter(function (i) {
          if (st.tipo !== 'todo' && i.tipo !== st.tipo) return false;
          if (st.tipo === 'noticia' && st.cat !== 'todas' && (i.cat || TXT.altres) !== st.cat) return false;
          return true;
        });
        pintar(c, its, st.tipo === 'todo');
      }
      dibujar();
    }).catch(function () { vacio(c); });
  }

  function tCarta(it) {
    var d = el('article', 'ncard');
    var dest = it.pagina || it.url;
    var m = el(dest ? 'a' : 'span', 'nimg'); if (dest) { m.href = dest; if (!it.pagina) { m.target = '_blank'; m.rel = 'noopener'; } }
    ponerFoto(m, it);
    d.appendChild(m);
    var c = el('div', 'ncuerpo'), sm = el('small');
    sm.appendChild(etiqueta(it.tipo === 'noticia' ? (it.cat || TXT.noticia) : (TXT[it.tipo] || it.tipo))); sm.appendChild(document.createTextNode(fechaTxt(it)));
    c.appendChild(sm); c.appendChild(dest ? enlace(dest, 'tit', it.titulo, !it.pagina) : el('span', 'tit', it.titulo));
    d.appendChild(c); return d;
  }
  function carrusel(id, filtro, max) {
    var c = document.getElementById(id); if (!c) return;
    leer().then(function (todo) {
      var its = todo.filter(function (i) {
        if (filtro === 'imagen') return i.tipo !== 'verso' && !!i.mini;
        if (filtro === 'premios') return i.tipo === 'noticia' && /premi/i.test(i.cat || '');
        return i.tipo === filtro;
      }).slice(0, max);
      if (!its.length) { var b = c.closest('.bloque-car'); if (b) b.style.display = 'none'; else vacio(c); return; }
      c.textContent = ''; its.forEach(function (i) { c.appendChild(tCarta(i)); });
    }).catch(function () { vacio(c); });
  }
  window.JMGH = { carrusel: carrusel, lista: lista, noticias: function (id, max) { lista(id, 'noticia', max); }, hub: hub };
})();
