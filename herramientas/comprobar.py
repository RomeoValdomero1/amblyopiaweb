"""Comprueba que la web nueva conserve todo lo que decía la publicada antes (git: origin/main).
    python3 herramientas/comprobar.py
Compara palabra por palabra cada texto, los destinos de los enlaces, las anclas y los archivos."""
import html, json, pathlib, re, subprocess, sys, unicodedata
from html.parser import HTMLParser

RAIZ = pathlib.Path(__file__).resolve().parent.parent
BASE = '945ce7f'                                            # versión publicada antes del rediseño


class Lector(HTMLParser):
    BLOQUE = set('div p h1 h2 h3 li dt dd a button summary details section figure figcaption blockquote ol ul dl nav footer header main article address table br span b'.split())
    def __init__(s): super().__init__(); s.textos, s.enlaces, s.ids, s.recursos, s.alts, s.salto, s.b = [], [], set(), [], [], 0, ''
    def corte(s):
        t = ' '.join(s.b.split()); s.b = ''
        if t: s.textos.append(t)
    def handle_starttag(s, t, a):
        a = dict(a)
        if t in ('script', 'style'): s.salto += 1
        if t in s.BLOQUE and t != 'br': s.corte()
        if t == 'br': s.b += ' '
        if a.get('id'): s.ids.add(a['id'])
        if t == 'a': s.enlaces.append(a.get('href', ''))
        if t == 'img': s.alts.append(a.get('alt')); s.recursos.append(a.get('src', '')); s.recursos += [x.split()[0] for x in a.get('srcset', '').split(',') if x.strip()]
        if t in ('link', 'script'): s.recursos.append(a.get('href') or a.get('src') or '')
    def handle_endtag(s, t):
        if t in ('script', 'style'): s.salto -= 1
        if t in s.BLOQUE: s.corte()
    def handle_data(s, d):
        if not s.salto: s.b += d


def leer(t): l = Lector(); l.feed(t); l.corte(); return l
def palabras(t):
    t = unicodedata.normalize('NFD', html.unescape(t).lower()); t = ''.join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r'(\d)[.](\d)', r'\1,\2', t); return re.findall(r'[a-z0-9@+%≈×≥/]+(?:,\d+)?', t)


viejo = leer(subprocess.run(['git', 'show', f'{BASE}:index.html'], cwd=RAIZ, capture_output=True, text=True, check=True).stdout)
nuevo = leer((RAIZ / 'index.html').read_text(encoding='utf-8'))
hay = set(w for t in nuevo.textos + [a for a in nuevo.alts if a] for w in palabras(t))

# Cambios de redacción hechos a propósito: palabra vieja -> cómo quedó
CAMBIOS = {
    'rehabilita': 'rehabilitá (voseo, como el resto)', 'clinico': None, 'neuropladticidad': 'neuroplasticidad (errata)', 'min': 'minutos', 'm': None,
    'meta': 'metaanálisis', 'analisis': 'metaanálisis', 'posicionate': None, '6sem': '6 sem', 'ej': 'por ejemplo', 'dia': None, 'vs': 'comparado con', 'c': 'inicial del avatar', 'l': 'inicial del avatar',
    'faq': None, '+15': 'más de 15', '1–5': None, '150': None, '15': None, 'x': None, '4': None, 'binocular': None, 'ejercicios/dia': 'ejercicios por día', 'semanal': None, 'enfoque': None, 'cientifica': None, 'clinicos': 'ver abajo', '×': None, '+': 'signo de abrir de las preguntas',
}
faltan = []
for t in viejo.textos:
    f = [w for w in palabras(t) if w not in hay and not CAMBIOS.get(w)]
    if f: faltan.append((t[:110], f))
usados = sorted({(w, CAMBIOS[w]) for t in viejo.textos for w in palabras(t) if w not in hay and CAMBIOS.get(w)})

# Frases: qué parte de los pares de palabras seguidas de cada bloque sigue estando seguida en la web nueva
corrido = [w for t in nuevo.textos for w in palabras(t)]; pares = set(zip(corrido, corrido[1:]))
flojos = []
for t in dict.fromkeys(viejo.textos):
    p = palabras(t); q = list(zip(p, p[1:]))
    if len(p) >= 3 and sum(x in pares for x in q) / len(q) < .8: flojos.append((round(100 * sum(x in pares for x in q) / len(q)), t))

limpio = lambda u: html.unescape(u)
enl = sorted({limpio(u) for u in viejo.enlaces} - {limpio(u) for u in nuevo.enlaces})
anclas = [u for u in nuevo.enlaces if u.startswith('#') and u[1:] not in nuevo.ids]
idsv = sorted(i for i in viejo.ids if i not in nuevo.ids)
rotos = sorted({r for r in nuevo.recursos if r and not r.startswith(('http', 'data:')) and not (RAIZ / r).exists()})
sinalt = sum(a is None for a in nuevo.alts)
largos = [w for t in nuevo.textos for w in re.findall('[—–]', t)]
print(f'Textos del sitio anterior: {len(viejo.textos)} bloques, {sum(len(palabras(t)) for t in viejo.textos)} palabras')
print('Bloques con palabras que no están:', len(faltan)); [print('   ', a, '->', b) for a, b in faltan]
print('Frases reescritas o partidas, para leer a ojo (% igual):', len(flojos)); [print('   ', a, b) for a, b in sorted(flojos)]
print('Cambios de redacción intencionales:', '; '.join(f'{a} → {b}' for a, b in usados))
print(f'Enlaces anteriores distintos: {len(set(viejo.enlaces))}; faltan:', enl or 'ninguno')
print('Anclas internas rotas:', anclas or 'ninguna', '| identificadores de sección perdidos:', idsv or 'ninguno')
print('Archivos que no existen:', rotos or 'ninguno', '| imágenes sin alt:', sinalt, '| rayas largas:', len(largos))
sys.exit(bool(faltan or enl or anclas or rotos or sinalt))
