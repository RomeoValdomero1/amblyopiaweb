"""Convierte los originales del manifiesto (imagenes.json) a los WebP que usa la web.
    python3 herramientas/imagenes.py            todas
    python3 herramientas/imagenes.py ojito-heroe captura-menu    solo esas
Necesita Pillow, numpy y opencv-python (solo para separar el iris que sigue al cursor)."""
import json, pathlib, sys
import numpy as np
from PIL import Image

AQUI = pathlib.Path(__file__).resolve().parent
SALIDA = AQUI.parent / 'imagenes' / 'web'
M = json.loads((AQUI / 'imagenes.json').read_text(encoding='utf-8'))
SOLO = set(sys.argv[1:])


def ruta(d):
    raiz, _, resto = d['origen'].partition('/'); base = AQUI.parent / M['raices'].get(raiz, raiz)
    hay = sorted(p for p in base.glob(resto) if '(' not in p.name) if '*' in resto else [base / resto]
    if hay and hay[0].exists(): return hay[0]
    if 'provisorio' in d: print('   PROVISORIO:', d['provisorio']); return pathlib.Path(d['provisorio'])
    raise SystemExit(f"No está el original: {base / resto}")


def guardar(im, nombre, anchos, calidad):
    for a in anchos:
        alto = round(im.height * a / im.width)
        im.resize((a, alto), Image.LANCZOS).save(SALIDA / f'{nombre}-{a}.webp', quality=calidad, method=6, alpha_quality=92)
    print(f'{nombre:24s} {im.width}x{im.height} -> {anchos}')


def captura(nombre, d):
    im = Image.open(ruta(d)).convert('RGB')
    if 'marco' in d: im = im.crop(tuple(round(v * k) for v, k in zip(d['marco'], im.size * 2)))   # acercamiento
    w, h = M['proporcion_captura']
    if im.width * h > im.height * w:                       # sobra ancho
        a = round(im.height * w / h); x = round((im.width - a) * d.get('ancla', .5)); im = im.crop((x, 0, x + a, im.height))
    else:
        b = round(im.width * h / w); y = round((im.height - b) * d.get('ancla', .5)); im = im.crop((0, y, im.width, y + b))
    guardar(im, nombre, M['anchos_captura'], 80)


def mirada(nombre, im, d, marco):
    """Separa el iris del personaje: 'esclera' tapa el iris original y 'iris' se mueve encima. Medidas relativas al original."""
    import cv2
    W, H = im.size; E = max(1, round(1400 / W)); g = im.resize((W * E, H * E), Image.LANCZOS); W, H = g.size
    ix, iy, rx, ry = (v * k for v, k in zip(d['iris'], (W, H, W, H)))
    a = np.asarray(g).astype(np.float32); Y, X = np.mgrid[0:H, 0:W]
    dist = np.hypot((X - ix) / rx, (Y - iy) / ry)
    x0, y0, x1, y1 = (round(v) for v in (ix - rx * 1.3, iy - ry * 1.3, ix + rx * 1.3, iy + ry * 1.3))
    rec = a[y0:y1, x0:x1, :3]; dr = dist[y0:y1, x0:x1]
    chico = cv2.resize(rec, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); dc = cv2.resize(dr.astype(np.float32), (chico.shape[1], chico.shape[0]))
    rell = chico.copy(); hueco = dc < 1.075; rell[hueco] = chico[(dc > 1.075) & (dc < 1.12)].mean(0)
    for _ in range(4000):                                  # la esclera continúa suave debajo del iris
        s = cv2.blur(rell, (3, 3)); rell[hueco] = s[hueco]
    rell = cv2.resize(rell, (rec.shape[1], rec.shape[0]), interpolation=cv2.INTER_CUBIC)
    suave = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
    capa = lambda rgb, al: Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al * 255]).round().astype(np.uint8), 'RGBA')
    capa(rell, suave((1.13 - dr) / .06)).resize((420, round(420 * rec.shape[0] / rec.shape[1])), Image.LANCZOS).save(SALIDA / f'{nombre}-esclera.webp', quality=88, method=6)
    capa(rec, suave((1.035 - dr) / .05)).resize((420, round(420 * rec.shape[0] / rec.shape[1])), Image.LANCZOS).save(SALIDA / f'{nombre}-iris.webp', quality=88, method=6)
    mx0, my0, mx1, my1 = (v * k for v, k in zip(marco, (W, H, W, H))); mw, mh = mx1 - mx0, my1 - my0
    print('   CSS del ojo (variables de .ojo):', f'--x:{(x0-mx0)/mw*100:.2f}%; --y:{(y0-my0)/mh*100:.2f}%; --w:{(x1-x0)/mw*100:.2f}%; --h:{(y1-y0)/mh*100:.2f}%')


def recorte(nombre, d):
    im = Image.open(ruta(d)).convert('RGBA')
    if 'marco' in d: marco = d['marco']
    else:
        b = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox(); marco = [b[0] / im.width, b[1] / im.height, b[2] / im.width, b[3] / im.height]
    guardar(im.crop(tuple(round(v * k) for v, k in zip(marco, (im.width, im.height) * 2))), nombre, d['anchos'], 86)
    if 'mirada' in d: mirada(nombre, im, d['mirada'], marco)


SALIDA.mkdir(parents=True, exist_ok=True)
quiero = lambda n: not SOLO or n in SOLO
for n, d in M['capturas'].items():
    if quiero(n): captura(n, d)
for n, d in M['recortes'].items():
    if quiero(n): recorte(n, d)
if quiero('iris'):
    im = Image.open(ruta(M['iris'])).convert('RGBA'); n = im.width; k = (np.arange(n) + .5) / n * 2 - 1; X, Y = np.meshgrid(k, k)
    a = np.asarray(im).copy(); r = np.hypot(X, Y); t = np.clip((.300 - r) / .022, 0, 1)[..., None]; a[..., :3] = a[..., :3] * (1 - t) + np.array([4, 8, 16]) * t   # borde de pupila parejo
    a[..., 3] = (np.clip((.755 - r) / .035, 0, 1) * 255).astype(np.uint8); m = round(n * .115)
    guardar(Image.fromarray(a).crop((m, m, n - m, n - m)), 'iris', M['iris']['anchos'], 82)
