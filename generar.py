# -*- coding: utf-8 -*-
"""Genera una página por cada noticia de contenido.txt y las miniaturas de sus fotos.
Se ejecuta sola en GitHub cada vez que guardas cambios (no hace falta tocarlo)."""
import os, re, html, shutil, unicodedata, datetime
from urllib.parse import quote

try:
    from PIL import Image, ImageOps
except Exception:
    Image = None

MESES = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]
e = html.escape

def leer_url():
    try:
        return open("url-sitio.txt", encoding="utf-8").read().strip().rstrip("/")
    except Exception:
        return "https://jomagohe.github.io"

# Mismo algoritmo que contenido.js (no cambiar uno sin el otro)
def slug(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c)).lower()
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", t))

def fecha(txt):
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", txt)
    if not m:
        x = re.match(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$", txt)
        if x: m = (None, x.group(3), x.group(2), x.group(1))
        else: return None
    y, mo, d = int(m[1]), int(m[2]), int(m[3])
    return y, mo, d

def leer_contenido():
    items = []
    for linea in open("contenido.txt", encoding="utf-8").read().splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"): continue
        p = [x.strip() for x in linea.split("|")]
        if len(p) < 3 or not p[1] or not p[2]: continue
        f = fecha(p[0])
        items.append(dict(f=f, tipo=p[1].lower(), titulo=p[2],
                          url=p[3] if len(p) > 3 and re.match(r"^https?://", p[3], re.I) else "",
                          texto=p[4] if len(p) > 4 else "", imagen=p[5] if len(p) > 5 else "",
                          cat=p[6] if len(p) > 6 else ""))
    return items

def propia(it):
    """True si el elemento tiene página propia en la web: las noticias y los artículos de Granada Costa que llevan texto."""
    return it["tipo"] == "noticia" or (it["tipo"] == "granadacosta" and bool(it["texto"].strip()))

def buscar_imagen(nombre):
    for c in (nombre, os.path.join("img", nombre), os.path.basename(nombre)):
        if c and os.path.isfile(c): return c
    return None

def hacer_imagenes(src, s):
    """Devuelve (ruta_og, ruta_mini) dentro de img-web/, o (None, None)."""
    os.makedirs("img-web", exist_ok=True)
    og, mini = "img-web/%s-og.jpg" % s, "img-web/%s-mini.jpg" % s
    if Image is None:
        shutil.copyfile(src, og); shutil.copyfile(src, mini); return og, mini
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    g = im.copy(); g.thumbnail((1200, 1200)); g.save(og, "JPEG", quality=84, optimize=True)
    m = im.copy(); m.thumbnail((640, 640)); m.save(mini, "JPEG", quality=82, optimize=True)
    return og, mini

def arreglar(h):
    """Convierte los enlaces relativos del menú y del pie en enlaces desde la raíz."""
    h = re.sub(r'href="#([\w-]+)"', r'href="/index.html#\1"', h)
    return re.sub(r'href="(?!https?:|mailto:|/|#)([^"]+)"', r'href="/\1"', h)

def main():
    base = leer_url()
    idx = open("index.html", encoding="utf-8").read()
    cab = arreglar(re.search(r'<header class="top">.*?</header>', idx, re.S).group(0))
    pie = arreglar(re.search(r'<footer>.*?</footer>', idx, re.S).group(0))
    if os.path.isdir("noticias"): shutil.rmtree("noticias")
    os.makedirs("noticias", exist_ok=True)
    usados, n = set(), 0
    if os.path.isdir("img-web") is False: os.makedirs("img-web", exist_ok=True)
    for it in leer_contenido():
        if propia(it) or it["tipo"] == "verso" or not it["imagen"]: continue
        f_ = it["f"]; s_ = ((("%04d-%02d-%02d-" % f_) if f_ else "") + slug(it["titulo"])).strip("-")
        src_ = buscar_imagen(it["imagen"])
        if src_: hacer_imagenes(src_, s_)
        else: print("AVISO: no encuentro la imagen", it["imagen"], "(artículo:", it["titulo"] + ")")
    for it in leer_contenido():
        if not propia(it): continue
        f = it["f"]
        iso = "%04d-%02d-%02d" % f if f else ""
        s = ((iso + "-") if iso else "") + slug(it["titulo"])
        s = s.strip("-")
        if s in usados: continue
        usados.add(s)
        og = None
        if it["imagen"]:
            src = buscar_imagen(it["imagen"])
            if src: og, _ = hacer_imagenes(src, s)
            else: print("AVISO: no encuentro la imagen", it["imagen"], "(noticia:", it["titulo"] + ")")
        enlace = "%s/noticias/%s.html" % (base, s)
        resumen = re.sub(r"\s*//\s*", " ", it["texto"]).strip()
        desc = (resumen[:157] + "…") if len(resumen) > 160 else (resumen or it["titulo"])
        fecha_txt = "%d de %s de %d" % (f[2], MESES[f[1]-1], f[0]) if f else ""
        parrafos = "".join("<p>%s</p>" % e(x.strip()) for x in it["texto"].split("//") if x.strip())
        titulo_pag = e(it["titulo"] + " · José Manuel Gómez Hernández")
        meta_img = '<meta property="og:image" content="%s/og-defecto.png"><meta name="twitter:image" content="%s/og-defecto.png">' % (base, base)
        if og:
            meta_img = ('<meta property="og:image" content="%s/%s"><meta name="twitter:image" content="%s/%s">' % (base, og, base, og))
        figura = ('<figure><img src="/%s" alt="%s"></figure>' % (og, e(it["titulo"]))) if og else ""
        leer_mas = ('<p><a class="btn out" href="%s" target="_blank" rel="noopener">%s</a></p>' % (e(it["url"]), "Leer en Granada Costa" if it["tipo"] == "granadacosta" else "Leer más")) if it["url"] else ""
        u, tq = quote(enlace, safe=""), quote(it["titulo"], safe="")
        texto_redes = "%s\n%s" % (it["titulo"], enlace)
        descarga = ('<a class="btn out" href="/%s" download>Descargar imagen</a> ' % og) if og else ""
        cat = e(it["cat"] or ("Granada Costa" if it["tipo"] == "granadacosta" else "Noticias"))
        pagina = """<!DOCTYPE html>
<html lang="es">
<head>
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" href="/favicon-512.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(titulo_pag)s</title>
<meta name="description" content="%(desc)s">
<meta property="og:type" content="article">
<meta property="og:title" content="%(tit)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(enlace)s">
<meta property="og:site_name" content="José Manuel Gómez Hernández">
<meta name="twitter:card" content="%(card)s">
<link rel="canonical" href="%(enlace)s">
%(meta_img)s
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700&family=Playfair+Display:ital@0;1&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fortawesome/fontawesome-free@6.5.2/css/all.min.css">
<link rel="stylesheet" href="/style.css">
</head>
<body>
%(cab)s
<main><section><div class="wrap texto noticia-pg">
<p><a href="/noticias.html">← Noticias</a></p>
<p class="fecha-cat"><span class="etq">%(cat)s</span> %(fecha)s</p>
<h1>%(tit)s</h1>
%(figura)s
%(parrafos)s
%(leer_mas)s
<div class="compartir">
<h3>Compartir</h3>
<ul>
<li><a class="ic" href="https://www.facebook.com/sharer/sharer.php?u=%(u)s" target="_blank" rel="noopener" aria-label="Facebook" title="Facebook"><i class="fa-brands fa-facebook-f"></i></a></li>
<li><a class="ic" href="https://twitter.com/intent/tweet?url=%(u)s&amp;text=%(tq)s" target="_blank" rel="noopener" aria-label="X" title="X"><i class="fa-brands fa-x-twitter"></i></a></li>
<li><a class="ic" href="https://www.linkedin.com/sharing/share-offsite/?url=%(u)s" target="_blank" rel="noopener" aria-label="LinkedIn" title="LinkedIn"><i class="fa-brands fa-linkedin-in"></i></a></li>
<li><a class="ic" href="https://wa.me/?text=%(tq)s%%20%(u)s" target="_blank" rel="noopener" aria-label="WhatsApp" title="WhatsApp"><i class="fa-brands fa-whatsapp"></i></a></li>
<li><a class="ic" href="https://t.me/share/url?url=%(u)s&amp;text=%(tq)s" target="_blank" rel="noopener" aria-label="Telegram" title="Telegram"><i class="fa-brands fa-telegram"></i></a></li>
<li><a class="ic" href="mailto:?subject=%(tq)s&amp;body=%(u)s" aria-label="Email" title="Email"><i class="fa-solid fa-envelope"></i></a></li>
<li><button class="ic" type="button" data-copiar="%(enlace)s" aria-label="Copiar enlace" title="Copiar enlace"><i class="fa-solid fa-link"></i></button></li>
<li id="nativo" hidden><button class="ic" type="button" aria-label="Compartir…" title="Compartir…"><i class="fa-solid fa-share-nodes"></i></button></li>
</ul>
<div class="ig"><p><strong>Instagram</strong> no permite compartir un enlace con un botón. Descarga la imagen, súbela a tu publicación y pega el texto:</p>
<p>%(descarga)s<button class="btn out" type="button" data-copiar="%(texto_redes)s">Copiar texto</button></p></div>
</div>
</div></section></main>
%(pie)s
<script>
document.querySelectorAll('[data-copiar]').forEach(function(b){b.addEventListener('click',function(){
  var t=b.getAttribute('data-copiar'),o=b.innerHTML;
  function ok(){b.innerHTML='✓';if(b.classList.contains('btn'))b.textContent='✓ Copiado';setTimeout(function(){b.innerHTML=o},1800)}
  if(navigator.clipboard){navigator.clipboard.writeText(t).then(ok)}else{var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();ok()}
})});
if(navigator.share){var n=document.getElementById('nativo');n.hidden=false;n.firstChild.addEventListener('click',function(){navigator.share({title:document.title,url:'%(enlace)s'}).catch(function(){})})}
</script>
</body></html>
""" % dict(titulo_pag=titulo_pag, desc=e(desc), tit=e(it["titulo"]), enlace=e(enlace), card="summary_large_image",
           meta_img=meta_img, cab=cab, pie=pie, cat=cat, fecha=e(fecha_txt), figura=figura, parrafos=parrafos, leer_mas=leer_mas,
           u=u, tq=tq, descarga=descarga, texto_redes=e(texto_redes))
        with open("noticias/%s.html" % s, "w", encoding="utf-8") as fh: fh.write(pagina)
        n += 1
    print("Noticias generadas:", n)

# ---------- Listados escritos directamente en el HTML (se ven sin JavaScript y los lee Google) ----------
MES = {"es": MESES, "ca": ["gener","febrer","març","abril","maig","juny","juliol","agost","setembre","octubre","novembre","desembre"]}
def fecha_larga(f, L):
    if not f: return ""
    m = MES[L][f[1]-1]
    if L == "ca":
        return "%d %s%s de %d" % (f[2], "d'" if m[0] in "aeiou" else "de ", m, f[0])
    return "%d de %s de %d" % (f[2], m, f[0])

def resumen_txt(t):
    r = re.sub(r"\s*//\s*", " ", t).strip()
    return (r[:170] + "…") if len(r) > 170 else r

def tarjeta_html(it, L, con_etq):
    fl = fecha_larga(it["f"], L)
    P = {"es": dict(noticia="Noticias", basketpasion="BasketPasion", granadacosta="Granada Costa", verso="Versos"),
         "ca": dict(noticia="Notícies", basketpasion="BasketPasion", granadacosta="Granada Costa", verso="Versos")}[L]
    if propia(it):
        iso = "%04d-%02d-%02d" % it["f"] if it["f"] else ""
        s = (((iso + "-") if iso else "") + slug(it["titulo"])).strip("-")
        mini = "img-web/%s-mini.jpg" % s
        im = ('<img src="%s" alt="" loading="lazy">' % mini) if os.path.isfile(mini) else ""
        vac = "" if im else " vacia"
        return ('<div class="noti"><a class="mini%s" href="noticias/%s.html">%s</a><div class="cuerpo"><small><span class="etq">%s</span>%s</small>'
                '<a class="tit" href="noticias/%s.html">%s</a>%s</div></div>') % (
                vac, s, im, e(it["cat"] or P.get(it["tipo"], P["noticia"]) if it["tipo"] != "noticia" else (it["cat"] or P["noticia"])), e(fl), s, e(it["titulo"]),
                ("<p>%s</p>" % e(resumen_txt(it["texto"]))) if it["texto"] else "")
    etq = ('<span class="etq">%s</span>' % e(P.get(it["tipo"], it["tipo"]))) if con_etq else ""
    if it["tipo"] == "verso":
        tit = ('<a href="%s" target="_blank" rel="noopener">%s</a>' % (e(it["url"]), e(it["titulo"]))) if it["url"] else e(it["titulo"])
        versos = "<br>".join(e(v.strip()) for v in it["texto"].split("/"))
        return '<div class="verso"><small>%s%s</small><h3>%s</h3><p class="poema">%s</p></div>' % (etq, e(fl), tit, versos)
    tit = ('<a class="tit" href="%s" target="_blank" rel="noopener">%s</a>' % (e(it["url"]), e(it["titulo"]))) if it["url"] else '<span class="tit sinlink">%s</span>' % e(it["titulo"])
    return '<div class="entrada"><small>%s%s</small>%s%s</div>' % (etq, e(fl), tit, ("<p>%s</p>" % e(resumen_txt(it["texto"]))) if it["texto"] else "")


def carta_html(it, L):
    fl = fecha_larga(it["f"], L)
    iso = "%04d-%02d-%02d" % it["f"] if it["f"] else ""
    s = (((iso + "-") if iso else "") + slug(it["titulo"])).strip("-")
    mini = "img-web/%s-mini.jpg" % s
    tiene = os.path.isfile(mini)
    P = {"noticia": "Notícies" if L == "ca" else "Noticias", "basketpasion": "BasketPasion", "granadacosta": "Granada Costa"}
    dest = ("noticias/%s.html" % s) if propia(it) else it["url"]
    ext = ' target="_blank" rel="noopener"' if not propia(it) else ""
    if dest:
        img = '<a class="nimg%s" href="%s"%s>%s</a>' % ("" if tiene else " vacia", e(dest), ext, ('<img src="%s" alt="" loading="lazy">' % mini) if tiene else "")
        tit = '<a class="tit" href="%s"%s>%s</a>' % (e(dest), ext, e(it["titulo"]))
    else:
        img = '<span class="nimg%s">%s</span>' % ("" if tiene else " vacia", ('<img src="%s" alt="" loading="lazy">' % mini) if tiene else "")
        tit = '<span class="tit">%s</span>' % e(it["titulo"])
    return ('<article class="ncard">%s<div class="ncuerpo"><small><span class="etq">%s</span>%s</small>%s</div></article>') % (
            img, e((it["cat"] or P["noticia"]) if it["tipo"] == "noticia" else P.get(it["tipo"], "")), e(fl), tit)

def prerender(base):
    items = sorted(leer_contenido(), key=lambda i: -(datetime.date(*i["f"]).toordinal() if i["f"] else 0))
    for fich, L in (("index.html", "es"), ("ca.html", "ca"), ("noticias.html", "es"), ("noticies.html", "ca"), ("premios.html", "es"), ("premis.html", "ca")):
        if not os.path.isfile(fich): continue
        h = open(fich, encoding="utf-8").read()
        def relleno(div_id, filtro, maximo, con_etq, carta=False):
            nonlocal h
            sel = [i for i in items if filtro(i)]
            if maximo: sel = sel[:maximo]
            if not sel: return
            cuerpo = "".join((carta_html(i, L) if carta else tarjeta_html(i, L, con_etq)) for i in sel)
            h = re.sub(r'(<div id="%s"[^>]*>).*?(</div>)' % div_id, lambda m: m.group(1) + cuerpo + m.group(2), h, count=1, flags=re.S)
        if fich in ("index.html", "ca.html"):
            relleno("entradas", lambda i: i["tipo"] == "noticia", 10, False, True)
            relleno("bp", lambda i: i["tipo"] == "basketpasion", 10, False, True)
            relleno("gc", lambda i: i["tipo"] == "granadacosta", 10, False, True)
        elif fich in ("noticias.html", "noticies.html"):
            relleno("destacadas", lambda i: i["tipo"] != "verso" and os.path.isfile("img-web/%s-mini.jpg" % ((("%04d-%02d-%02d-" % i["f"]) if i["f"] else "") + slug(i["titulo"])).strip("-")), 10, False, True)
            relleno("hub", lambda i: True, None, True)
        else:
            relleno("np", lambda i: i["tipo"] == "noticia" and re.search("premi", i["cat"] or "", re.I), 10, False, True)
        h = h.replace("https://jomagohe.github.io", base)
        open(fich, "w", encoding="utf-8").write(h)
    # el resto de páginas: solo la dirección del sitio
    for carp in ("libro", "llibre", "premio", "premi"):
        if base != "https://jomagohe.github.io" and os.path.isdir(carp):
            for fn in os.listdir(carp):
                rut = os.path.join(carp, fn); h = open(rut, encoding="utf-8").read()
                open(rut, "w", encoding="utf-8").write(h.replace("https://jomagohe.github.io", base))
    for fich in os.listdir("."):
        if fich.endswith(".html") and fich not in ("index.html","ca.html","noticias.html","noticies.html","premios.html","premis.html"):
            h = open(fich, encoding="utf-8").read()
            if "https://jomagohe.github.io" in h and base != "https://jomagohe.github.io":
                open(fich, "w", encoding="utf-8").write(h.replace("https://jomagohe.github.io", base))


# ---------- Textos de las fichas de libros y premios (fichas.txt) ----------
def aplicar_fichas():
    if not os.path.isfile("fichas.txt"): return
    datos = {}
    for l in open("fichas.txt", encoding="utf-8"):
        l = l.strip()
        if not l or l.startswith("#"): continue
        p = [x.strip() for x in l.split("|")]
        if len(p) < 3 or ":" not in p[0]: continue
        datos[p[0].lower()] = (p[1], p[2])
    for carp, tipo, idx in (("libro", "libro", 0), ("llibre", "libro", 1), ("premio", "premio", 0), ("premi", "premio", 1)):
        if not os.path.isdir(carp): continue
        for fn in os.listdir(carp):
            if not fn.endswith(".html"): continue
            clave = "%s:%s" % (tipo, fn[:-5])
            txt = datos.get(clave, ("", ""))[idx] or datos.get(clave, ("", ""))[1 - idx]
            if not txt: continue
            ruta = os.path.join(carp, fn)
            h = open(ruta, encoding="utf-8").read()
            parrafos = "".join("<p>%s</p>" % e(q.strip()) for q in txt.split("//") if q.strip())
            open(ruta, "w", encoding="utf-8").write(h.replace("<!--TEXTO-->", parrafos))

main()
prerender(leer_url())
aplicar_fichas()
