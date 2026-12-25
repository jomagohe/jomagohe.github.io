/* Lee el archivo contenido.txt y pinta artículos, versos y noticias.
   Formato de cada línea de contenido.txt:
   fecha | tipo | título | enlace | texto
   (enlace y texto son opcionales)                                      */
(function () {
  var LOC = document.documentElement.lang === 'ca' ? 'ca-ES' : 'es-ES';
  var promesa = null;

  function fecha(txt) {
    var m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(txt) || (function () {
      var x = /^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/.exec(txt); return x ? [0, x[3], x[2], x[1]] : null;
    })();
    return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null;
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
            out.push({ f: fecha(p[0]), tipo: p[1].toLowerCase(), titulo: p[2],
                       url: /^https?:\/\//i.test(p[3] || '') ? p[3] : '', texto: p.slice(4).join(' | ') });
          });
          out.sort(function (a, b) { return (b.f ? b.f.getTime() : 0) - (a.f ? a.f.getTime() : 0); });
          return out;
        });
    }
    return promesa;
  }
  function el(tag, cls, txt) {
    var x = document.createElement(tag); if (cls) x.className = cls; if (txt != null) x.textContent = txt; return x;
  }
  function fechaTxt(it) {
    return it.f ? it.f.toLocaleDateString(LOC, { day: 'numeric', month: 'long', year: 'numeric' }) : '';
  }
  function titulo(it, cls) {
    if (it.url) { var a = el('a', cls, it.titulo); a.href = it.url; a.target = '_blank'; a.rel = 'noopener'; return a; }
    return el('span', cls + ' sinlink', it.titulo);
  }
  function tarjeta(it) {
    var d;
    if (it.tipo === 'verso') {
      d = el('div', 'verso');
      d.appendChild(el('small', '', fechaTxt(it)));
      var h = el('h3'); h.appendChild(it.url ? titulo(it, '') : document.createTextNode(it.titulo)); d.appendChild(h);
      var p = el('p', 'poema');
      it.texto.split('/').forEach(function (v, i) { if (i) p.appendChild(document.createElement('br')); p.appendChild(document.createTextNode(v.trim())); });
      d.appendChild(p);
    } else {
      d = el('div', 'entrada');
      d.appendChild(el('small', '', fechaTxt(it)));
      var t = titulo(it, 'tit'); d.appendChild(t);
      if (it.texto) d.appendChild(el('p', '', it.texto));
    }
    return d;
  }
  window.JMGH = {
    lista: function (id, tipo, max) {
      var c = document.getElementById(id); if (!c) return;
      leer().then(function (todo) {
        var its = todo.filter(function (i) { return i.tipo === tipo; }).slice(0, max);
        c.textContent = '';
        if (!its.length) { c.textContent = c.getAttribute('data-vacio') || ''; return; }
        its.forEach(function (i) { c.appendChild(tarjeta(i)); });
      }).catch(function () { c.textContent = c.getAttribute('data-vacio') || ''; });
    }
  };
})();
