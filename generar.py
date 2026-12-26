# -*- coding: utf-8 -*-
"""Genera una página por cada noticia de contenido.txt y las miniaturas de sus fotos.
Se ejecuta sola en GitHub cada vez que guardas cambios (no hace falta tocarlo)."""
import os, re, html, shutil, unicodedata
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
    for it in leer_contenido():
        if it["tipo"] != "noticia": continue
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
        meta_img = ""
        if og:
            meta_img = ('<meta property="og:image" content="%s/%s"><meta name="twitter:image" content="%s/%s">' % (base, og, base, og))
        figura = ('<figure><img src="/%s" alt="%s"></figure>' % (og, e(it["titulo"]))) if og else ""
        leer_mas = ('<p><a class="btn out" href="%s" target="_blank" rel="noopener">Leer más</a></p>' % e(it["url"])) if it["url"] else ""
        u, tq = quote(enlace, safe=""), quote(it["titulo"], safe="")
        texto_redes = "%s\n%s" % (it["titulo"], enlace)
        descarga = ('<a class="btn out" href="/%s" download>Descargar imagen</a> ' % og) if og else ""
        cat = e(it["cat"] or "Noticias")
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
""" % dict(titulo_pag=titulo_pag, desc=e(desc), tit=e(it["titulo"]), enlace=e(enlace), card="summary_large_image" if og else "summary",
           meta_img=meta_img, cab=cab, pie=pie, cat=cat, fecha=e(fecha_txt), figura=figura, parrafos=parrafos, leer_mas=leer_mas,
           u=u, tq=tq, descarga=descarga, texto_redes=e(texto_redes))
        with open("noticias/%s.html" % s, "w", encoding="utf-8") as fh: fh.write(pagina)
        n += 1
    print("Noticias generadas:", n)

main()
