#!/usr/bin/env python3
"""Diccionario de español para PocketBook a partir del Wikcionario, con sinónimos y antónimos.

Fuentes (en la carpeta que se pasa como primer argumento):
  eswikt.jsonl.gz      Wikcionario en español, extracción de kaikki.org/eswiktionary (CC BY-SA)
  enwikt-es.jsonl.gz   entradas españolas del Wikcionario en inglés, kaikki.org/dictionary/Spanish (CC BY-SA)
  wn-data-spa.tab      WordNet español del MCR, github.com/omwn/omw-data (CC BY 3.0)
  wordnet/             WordNet 3.0 de Princeton (antonimia entre significados)
  es_full.txt          frecuencias de subtítulos, github.com/hermitdave/FrequencyWords (CC BY-SA 4.0)

Salida: término<TAB>definición HTML, ordenado como lo quiere sdic.py (que hace el .dic).

Qué hace:
- Nunca da como definición «forma del femenino plural de…», «tercera persona del…», «participio de…» ni
  las tablas de flexión («administrado ¦ plural: …»). Las formas llevan a su lema y muestran su definición:
  vilipendiada → vilipendiar, zafios → zafio, menoscababa → menoscabar.
- «Variante obsoleta de X», «grafía alternativa de X», «forma pronominal de X» muestran también la
  definición de X.
- Si una palabra es a la vez lema y forma de otra (casas, tristes, desdén), va primero la más usada.
- Cada acepción lleva sus sinónimos, antónimos y palabras afines del Wikcionario; al final de la entrada
  se añaden los del Wikcionario inglés, las relaciones inversas (si «respeto» tiene como antónimo «desdén»,
  «desdén» tiene como antónimo «respeto») y los del WordNet español, que solo entra cuando confirma
  lo que dice el Wikcionario o cuando el Wikcionario no da nada.
- Las palabras que solo se distinguen por tildes o eñe (más/mas, año/ano) comparten ficha, porque el
  lector las busca con la misma clave.
- Las palabras que no tienen página pero salen de otra también tienen ficha: adverbios en -mente
  (ineluctablemente), verbos con pronombres (menoscabándolo, decírselo, díjole), superlativos (guapísima),
  diminutivos (hermanita) y adjetivos en -nte (deprimente). Sin ellas, el lector salta a otra palabra.
- Muchas páginas del Wikcionario español se quedaron sin definiciones al borrar las copiadas del DRAE
  (sonreír, retroceder, casualidad): cuando una palabra no tiene ninguna en español, lleva la escrita
  en definiciones_es.tsv a partir de la del Wikcionario inglés o, si aún no la hay, la inglesa, marcada.

Uso: build_dic.py carpeta_fuentes salida.tsv
"""
import gzip
import html
import json
import os
import pickle
import re
import sys
import zlib
from collections import defaultdict

TAGS = {
    "colloquial": "coloquial", "outdated": "anticuado", "obsolete": "desusado", "derogatory": "despectivo",
    "rare": "poco usado", "figurative": "figurado", "vulgar": "vulgar", "literary": "literario",
    "jocular": "humorístico", "slang": "jerga", "formal": "formal", "euphemism": "eufemismo",
    "ironic": "irónico", "childish": "infantil", "neologism": "neologismo", "academic": "culto",
    "pronominal": "pronominal", "Lunfardo": "lunfardo",
    "Chile": "Chile", "Argentina": "Argentina", "Mexico": "México", "Venezuela": "Venezuela", "Spain": "España",
    "Colombia": "Colombia", "Uruguay": "Uruguay", "Peru": "Perú", "Río-de-la-Plata": "Río de la Plata",
    "Bolivia": "Bolivia", "Honduras": "Honduras", "Cuba": "Cuba", "El-Salvador": "El Salvador",
    "Ecuador": "Ecuador", "Nicaragua": "Nicaragua", "America": "América", "Puerto-Rico": "Puerto Rico",
    "Costa-Rica": "Costa Rica", "Guatemala": "Guatemala", "Paraguay": "Paraguay",
    "Dominican-Republic": "República Dominicana", "Andalusia": "Andalucía", "Panama": "Panamá",
    "Central-America": "Centroamérica", "Aragon": "Aragón", "Chiloé": "Chiloé", "Salamanca": "Salamanca",
    "South-America": "Sudamérica", "Canaries": "Canarias", "Asturias": "Asturias", "South-Cone": "Cono Sur",
    "León": "León", "Murcia": "Murcia", "Caribbean": "Caribe", "Cantabria": "Cantabria", "Navarra": "Navarra",
    "US": "EE. UU.", "Philippines": "Filipinas", "Álava": "Álava", "Extremadura": "Extremadura",
    "Southern-Chile": "sur de Chile", "Galicia": "Galicia", "Castile": "Castilla", "Yucatán": "Yucatán",
    "Basque Country": "País Vasco", "Burgos": "Burgos", "Hidalgo": "Hidalgo", "Zamora": "Zamora",
    "Mexico-City": "Ciudad de México", "Palencia": "Palencia", "Catalonia": "Cataluña", "La Rioja": "La Rioja",
    "Cádiz": "Cádiz", "Valencia": "Valencia", "Seville": "Sevilla", "Equatorial-Guinea": "Guinea Ecuatorial",
    "Michoacán": "Michoacán", "Grenada": "Granada",
}
TOPICS = {
    "medicine": "medicina", "nautical": "náutica", "religion": "religión", "botany": "botánica",
    "history": "historia", "architecture": "arquitectura", "anatomy": "anatomía", "music": "música",
    "biology": "biología", "chemistry": "química", "food": "gastronomía", "linguistics": "lingüística",
    "computing": "informática", "sports": "deportes", "military": "milicia", "zoology": "zoología",
    "mammals": "mamíferos", "geography": "geografía", "philosophy": "filosofía", "games": "juegos",
    "economics": "economía", "agriculture": "agricultura", "metrology": "metrología", "tools": "herramientas",
    "geology": "geología", "art": "arte", "soccer": "fútbol", "construction": "construcción",
    "mythology": "mitología", "fish": "peces", "astronomy": "astronomía", "psychology": "psicología",
    "geometry": "geometría", "literature": "literatura", "mechanics": "mecánica", "electronics": "electrónica",
    "insects": "insectos", "electricity": "electricidad", "vehicles": "vehículos", "meteorology": "meteorología",
    "textiles": "textiles", "printing": "imprenta", "heraldry": "heráldica", "LGBT": "LGBT", "poetry": "poesía",
    "dance": "danza", "weaponry": "armas", "Christianity": "cristianismo", "transport": "transporte",
    "chess": "ajedrez", "theater": "teatro", "education": "educación", "sociology": "sociología",
    "aeronautics": "aeronáutica", "bullfighting": "tauromaquia", "finance": "finanzas", "physiology": "fisiología",
    "mining": "minería", "engineering": "ingeniería", "ecology": "ecología", "Internet": "Internet",
    "pharmacology": "farmacología", "science": "ciencia", "zootomy": "zootomía", "optics": "óptica",
    "mineralogy": "mineralogía", "metallurgy": "metalurgia", "carpentry": "carpintería", "law": "derecho",
    "physics": "física", "mathematics": "matemáticas", "politics": "política", "grammar": "gramática",
    "rhetoric": "retórica", "fashion": "moda", "photography": "fotografía", "cinema": "cine",
}
RAW_SKIP = re.compile(r"^(u[tm][a-z]*|se usa más en plural)$")
WEAK_TAGS = {"obsolete", "outdated", "rare"}
# acepciones regionales, coloquiales o anticuadas: sus sinónimos no sirven para la palabra en general
MARKED_TAGS = set(TAGS) - {"formal", "literary", "academic", "pronominal", "figurative", "Spain"}

MAX_BODY = 9000          # un registro comprimido no puede pasar de 4 KB (límite del lector)
MAX_COMP = 3900

N_SYN, N_ANT, N_AFIN = 8, 6, 6          # por acepción
N_XSYN, N_XANT = 8, 5                   # al final de la entrada

SUBSCRIPT = re.compile("[₀-₉⁰-⁹¹²³]+")
WIKI_NOTE = re.compile(r"\^\(\[[^\]]+\]\)")
WIKI_JUNK = re.compile(r"\{\{.*\}\}|\[\[|\]\]")
CIRC_COMMON_FAM = 4000    # raíces muy cotidianas (agua, casa, mano, calor…) que no hace falta glosar
CIRC_RARE_FAM = 600       # palabras cultas/técnicas que conviene glosar aunque no compartan raíz
CIRC_SYN_FAM = 2500       # glosas de 1–2 sinónimos sin explicación (Blandir., Abrumar., Contera.)
PAREN_EXPLAIN = re.compile(r"\([^)]{15,}\)")
SHORT_SYN_RE = re.compile(r"^[A-ZÁÉÍÓÚÜÑa-záéíóúüñ]+(?:,\s*[a-záéíóúüñ]+){0,2}\.?$")
BARE_DERIV_RE = re.compile(
    r"^(?:acción\s+(?:y|o)\s+efecto\s+de|acción\s+de|efecto\s+de|resultado\s+de|"
    r"cualidad\s+(?:o\s+calidad\s+)?de|calidad\s+(?:o\s+cualidad\s+)?de|condición\s+(?:o\s+carácter\s+)?de|"
    r"perteneciente\s+o\s+relativo\s+a|relativo\s+a|sinónimo\s+de|variante\s+de|"
    r"que\s+(?:muestra|manifiesta|causa|produce|tiene|puede|debe|es\s+ocasión|no\s+se\s+puede|no\s+puede))\b",
    re.I,
)
PRON_STUB_RE = re.compile(r"^([^\s.,;:()«»\"]+)\s*\(uso\s+pronominal(?:\s+de\b[^)]*)?\)\s*\.?$", re.I)
STEM_PREFIXES = ("sobre", "contra", "anti", "des", "pre", "post", "pos", "sub", "in", "im", "ir", "en", "em", "re", "an", "a")
DERIV_GLOSS_RE = re.compile(
    r"^(?:(?:dicho|dicha|dícese|aplicado|referido|usado|propio)\s+de\s+[^:,.;]{2,35}[:,]\s*)?"
    r"(?:acción\s+(?:y|o)\s+efecto\s+de|acción\s+de|efecto\s+de|resultado\s+de|acto\s+de|proceso\s+de|hecho\s+de|"
    r"cualidad\s+(?:o\s+calidad\s+)?de|calidad\s+(?:o\s+cualidad\s+)?de|condición\s+(?:o\s+carácter\s+)?de|estado\s+de|carácter\s+de|"
    r"perteneciente\s+o\s+relativo\s+a|relativo\s+a|referente\s+a|propio\s+de|"
    r"concerniente\s+a|vinculado\s+a|relacionado\s+con|semejante\s+a|parecido\s+a|"
    r"que\s+(?:no\s+(?:se\s+puede|puede\s+ser|es|tiene|posee|admite|lleva|carece)|"
    r"muestra|manifiesta|expresa|denota|causa|genera|provoca|produce|ocasiona|implica|"
    r"tiene|posee|contiene|siente|padece|sufre|inspira|infunde|exhala|despide|irradia|"
    r"practica|ejerce|hace|realiza|emplea|usa|utiliza|tiende\s+a|propende\s+a|"
    r"es\s+(?:ocasión|causa|motivo|propio|digno|capaz|susceptible)\s+(?:o\s+\w+\s+)?de|"
    r"(?:puede|debe|suele|merece)\s+ser)|"
    r"especialista\s+en|estudio\s+(?:científico\s+)?de|ciencia\s+que\s+estudia|técnica\s+de|"
    r"partidario\s+de|seguidor\s+de|aficionado\s+a|amante\s+de|propenso\s+a|dado\s+a|"
    r"lleno\s+de|cargado\s+de|falto\s+de|carente\s+de|privado\s+de|privar\s+de|ausencia\s+de|falta\s+de|carencia\s+de|pérdida\s+de|sin|"
    r"superlativo\s+de|aumentativo\s+de|diminutivo\s+de|despectivo\s+de|"
    r"tratar\s+con|obrar\s+con|actuar\s+con|hablar\s+con|mirar\s+con|dar|causar|hacer|poner|"
    r"de\s+(?:manera|modo|forma)|con|sinónimo\s+de|antónimo\s+de|"
    r"persona\s+que|individuo\s+que|alguien\s+que|aquel\s+que|el\s+que|la\s+que|lo\s+que|"
    r"que\s+[a-záéíóúüñ]{4,})\b",
    re.I,
)

# «Forma del femenino plural de…», «Tercera persona del…», «Participio de…»: no son definiciones.
FORM_RE = re.compile(
    r"^(forma (del |de la |de )?(femenino|masculino|plural|singular|neutro)\b"
    r"|forma (conjugada|flexiva|flexionada|verbal|enclítica)\b"
    r"|(femenino|masculino)( plural| singular)? de "
    r"|(plural|singular) de "
    r"|(primera|segunda|tercera) persona\b"
    r"|participio( [a-záéíóú]+)? de "
    r"|gerundio( [a-záéíóú]+)? de "
    r"|infinitivo de )", re.I)
# «Variante obsoleta de ser.», «Grafía alternativa de psicología.»: remiten a otra palabra.
POINTER_RE = re.compile(
    r"^((?:variante|grafía|forma|sinónimo|diminutivo|aumentativo|superlativo|apócope|hipocorístico|"
    r"abreviatura|acortamiento|aféresis|síncopa|contracción)(?: [a-záéíóúüñ]+){0,3}?) de "
    r"([^\s.,;:()«»\"]+(?: [^\s.,;:()«»\"]+){0,4})\s*\.?$", re.I)
WORD_CHARS = re.compile(r"^[\wáéíóúüñÁÉÍÓÚÜÑ][\wáéíóúüñÁÉÍÓÚÜÑ' -]*$")
# categorías gramaticales comparables entre el Wikcionario y el WordNet
POS_GROUP = {"noun": "noun", "name": "noun", "verb": "verb", "adj": "adj", "participle": "adj", "adv": "adv",
             "n": "noun", "v": "verb", "a": "adj", "s": "adj", "r": "adv"}
N_EXPR, N_EXPR_FORM = 12, 8            # expresiones por palabra (lema / forma)
N_VERB_ALL = 3000                      # verbos más usados, con todas las combinaciones de pronombres
# palabras sin ninguna definición en español: se toma la del Wikcionario inglés
POS_ES = {
    "verb": "Verbo", "noun": "Sustantivo", "adj": "Adjetivo", "adv": "Adverbio", "intj": "Interjección",
    "phrase": "Locución", "proverb": "Refrán", "prep": "Preposición", "conj": "Conjunción",
    "prep_phrase": "Locución preposicional", "pron": "Pronombre", "contraction": "Contracción",
    "num": "Numeral", "det": "Determinante",
}
POS_ES_MULTI = {
    "verb": "Locución verbal", "noun": "Locución sustantiva", "adj": "Locución adjetiva",
    "adv": "Locución adverbial", "intj": "Locución interjectiva", "prep": "Locución preposicional",
    "conj": "Locución conjuntiva", "pron": "Locución pronominal", "det": "Locución determinativa",
}
BAD_EN_KEY = re.compile(r"^\d|^[¿¡]?cómo se dice|¡pues súbete")
N_EN_SENSES = 6
EN_POINTER = re.compile(r"\b(spelling|form|plural|singular|feminine|masculine|participle|gerund|diminutive|"
                        r"augmentative|superlative|abbreviation|contraction|apocope|misspelling|variant)\b.*\bof\b", re.I)
# palabras que no sirven para encontrar una expresión
STOP = set("""a al ante bajo cabe con contra de del desde durante en entre hacia hasta mediante para por
según sin so sobre tras el la lo los las un una unos unas uno y e o u ni que qué se me te le les nos os mi mis
tu tus su sus no sí si ya como cómo más muy cuando donde dónde quien quién cual cuál este esta esto ese esa eso
aquel aquella aquello es son era fue ha he hay yo tú él ella ello usted ustedes nosotros vosotros ellos ellas
todo toda todos todas otro otra tan tanto pero mas cada""".split())
# locuciones de verdad antes que los nombres compuestos («araña violinista»)
IDIOM_POS = ("verbal", "adverbial", "adjetiva", "interjectiva", "conjuntiva", "preposicional", "Refrán",
             "Interjección")
TOKEN = re.compile(r"[\wáéíóúüñÁÉÍÓÚÜÑ]+")
PHRASE_CHARS = re.compile(r"^[¡¿]?[\wáéíóúüñÁÉÍÓÚÜÑ][\wáéíóúüñÁÉÍÓÚÜÑ,;' -]*[!?]?$")
SMALL_WORDS = {"a", "de", "en", "con", "sin", "por", "la", "el", "lo", "los", "las", "un", "una", "y", "o", "se"}
CIRC_META = STOP | set("""acción efecto resultado acto proceso hecho cualidad calidad condición estado carácter
perteneciente relativo referente propio propia concerniente relacionado semejante parecido dicho dicha dícese
persona personas cosa cosas alguien algo individuo hombre mujer animal planta objeto lugar parte conjunto serie
tipo clase especie género forma modo manera grado nivel falta exceso causa motivo ocasión manifiesta muestra
expresa denota genera provoca produce ocasiona implica tiene posee contiene siente padece sufre inspira practica
ejerce hace realiza emplea usa utiliza puede debe suele merece ser estar haber tener hacer dar poner tratar
obrar actuar hablar decir llevar tomar usar ver privar gran grande pequeño pequeña mucho mucha poco poca buen
bueno buena mal malo mala nuevo nueva viejo vieja alto alta bajo baja mayor menor mejor peor mismo misma cierto
cierta varios varias especialista estudio ciencia técnica arte partidario seguidor aficionado lleno cargado falto
carente sinónimo antónimo variante grafía extensión sentido figurado especial especialmente generalmente
habitualmente público pública públicamente frecuente frecuentemente propenso digno capaz susceptible vez veces
tiempo vida mundo tierra agua aire fuego cuerpo mente uso obra trabajo campo sistema grupo número cantidad
medida valor""".split())


VOWELS = set("aeiouáéíóúü")
ACC = dict(zip("aeiou", "áéíóú"))
UNACC = {v: k for k, v in ACC.items()}
# pronombres que se pegan a cada forma del verbo: decírselo, siéntate, vámonos, díjole
ACCUS = ("lo", "la", "los", "las")
ONE = ("me", "te", "se", "le", "lo", "la", "nos", "os", "les", "los", "las")


def _cl(ones, firsts=(), extra=()):
    return [(c,) for c in ones] + [(a, b) for a in firsts for b in ACCUS] + list(extra)


_INF = _cl(ONE, ("se", "me", "te", "nos", "os"), [("se", b) for b in ("me", "te", "le", "les", "nos")])
_TU = _cl(("me", "te", "le", "lo", "la", "nos", "les", "los", "las"), ("me", "te", "se", "nos"))
_UD = _cl(("me", "se", "le", "lo", "la", "nos", "les", "los", "las"), ("me", "se", "nos"))
ENCLITICS = {
    "infinitivo": _INF, "gerundio": _INF, "tú": _TU, "vos": _TU, "usted": _UD, "ustedes": _UD,
    "vosotros": _cl(("me", "le", "lo", "la", "nos", "os", "les", "los", "las"), ("me", "se", "nos", "os")),
    "nosotros": _cl(("nos", "le", "lo", "la", "les", "los", "las"), ("se",)),
    # en la literatura de antes, también con el verbo conjugado: díjole, volviose, hallábase, diósele
    "antiguo": _cl(("se", "le", "lo", "la", "les", "los", "las", "me"), (),
                   [("se", b) for b in ("le", "lo", "la", "me", "les")]),
}
# diminutivos, aumentativos/despectivos y prefijos productivos
DIMINUTIVE = re.compile(r"^(.{2,}?)(ecit|cit|it|ecill|cill|ill)([oa]s?)$")
SUPERLATIVE = re.compile(r"^(.{2,}?)(ísim|érrim)([oa]s?)$")
AUG_DESP = re.compile(r"^(.{3,}?)(az|uch|zuel)([oa]s?)$")
PROD_PREFIXES = (
    ("super", "muy / por encima de"), ("súper", "muy / por encima de"),
    ("ultra", "extremadamente / más allá de"), ("hiper", "excesivamente"),
    ("anti", "contra"), ("semi", "medio / casi"), ("auto", "propio / por sí mismo"),
    ("contra", "en oposición a"), ("sobre", "en exceso / por encima"), ("multi", "múltiple / varios"),
)


def esc(s):
    return html.escape(s, quote=False)


def bare_verb(w, lemmas):
    """quitarse → quitar, sacármelo → sacar, sonreírse → sonreír: el infinitivo sin sus pronombres, si es lema."""
    for _ in range(2):
        c = next((c for c in sorted(ONE, key=len, reverse=True) if w.endswith(c) and len(w) > len(c) + 2), None)
        if not c:
            return None
        w = w[:-len(c)]
        for v in (w, "".join(UNACC.get(ch, ch) for ch in w)):
            if re.search(r"[aeií]r$", v) and v in lemmas:
                return v
    return None


def nuclei(w):
    """Núcleos silábicos de w: [[posiciones de sus vocales]], con diptongos y triptongos juntos."""
    out, prev_strong, prev_vowel = [], False, False
    for i, c in enumerate(w):
        silent = c == "u" and 0 < i < len(w) - 1 and w[i - 1] in "qg" and w[i + 1] in "eiéí"   # que, gui
        if c not in VOWELS or silent:
            prev_vowel = False
            continue
        strong = c in "aeoáéóíú"
        if prev_vowel and not (strong and prev_strong):
            out[-1].append(i)
        else:
            out.append([i])
        prev_vowel, prev_strong = True, strong
    return out


def stressed(w):
    """Núcleo tónico de w (índice en nuclei(w))."""
    ns = nuclei(w)
    for k, n in enumerate(ns):
        if any(w[i] in UNACC for i in n):
            return k
    if len(ns) < 2:
        return 0
    return len(ns) - 2 if w[-1] in VOWELS or w[-1] in "ns" else len(ns) - 1


def attach(base, clitics):
    """Verbo + pronombres con la tilde que toque: dijo + le → díjole, dando + se + lo → dándoselo,
    sentad + os → sentaos, digamos + se + lo → digámoselo."""
    k = stressed(base)
    if clitics[0] == "os" and base.endswith("d") and base != "id":
        base = base[:-1]
        if base.endswith("i"):                    # vestid + os → vestíos
            base = base[:-1] + "í"
    elif clitics[0] in ("nos", "se") and base.endswith("mos"):
        base = base[:-1]

    w = base + "".join(clitics)

    def hiatus(i):          # la tilde de reír, oír, vestíos se escribe siempre
        return w[i] in "íú" and ((i > 0 and w[i - 1] in "aeoáéó") or (i + 1 < len(w) and w[i + 1] in "aeoáéó"))
    w = "".join(UNACC[c] if c in UNACC and i < len(base) and not hiatus(i) else c for i, c in enumerate(w))
    ns = nuclei(w)
    if len(ns) - k - 1 < 2 or any(w[i] in UNACC for i in ns[k]):
        return w
    strong = [i for i in ns[k] if w[i] in "aeo"]
    i = strong[0] if strong else ns[k][-1]        # en «ui», «iu» la tilde va en la segunda
    return w[:i] + ACC[w[i]] + w[i + 1:]


def clean_gloss(g):
    return WIKI_NOTE.sub("", WIKI_JUNK.sub("", SUBSCRIPT.sub("", g or ""))).strip()


def _stem_match(a, b):
    shorter = min(len(a), len(b))
    if shorter < 4:
        return False
    cp = 0
    for ca, cb in zip(a, b):
        if ca != cb:
            break
        cp += 1
    return cp >= 5 or (cp >= 4 and cp >= shorter - 2)


def shares_stem(w1, w2):
    """True si dos palabras comparten raíz, incluso con prefijo (desdeñoso/desdén, insoslayable/soslayar)."""
    a, b = fold(w1), fold(w2)
    if a == b:
        return False
    if _stem_match(a, b):
        return True
    for p in STEM_PREFIXES:
        if a.startswith(p) and len(a) - len(p) >= 4 and _stem_match(a[len(p):], b):
            return True
        if b.startswith(p) and len(b) - len(p) >= 4 and _stem_match(a, b[len(p):]):
            return True
    return False


def labels(sense):
    out = []
    for t in sense.get("tags", []):
        if t in TAGS and TAGS[t] not in out:
            out.append(TAGS[t])
    for t in sense.get("topics", []):
        if t in TOPICS and TOPICS[t] not in out:
            out.append(TOPICS[t])
    for t in sense.get("raw_tags", []):
        if not RAW_SKIP.match(t) and t not in out:
            out.append(t)
    return out


def short_ref(ref):
    ref = re.sub(r"\s+", " ", ref or "").strip()
    parts = [p.strip() for p in ref.split(". ") if p.strip()]
    r = ". ".join(parts[:2])
    return r[:90] + ("…" if len(r) > 90 else "")


def form_target(gloss):
    """«Forma del femenino de vilipendiado, participio de vilipendiar.» → «vilipendiar»."""
    first = gloss.split("\n")[0]
    first = re.split(r"\s+o\s+de\s+", first)[0]
    m = list(re.finditer(r"\bde\s+([^\s.,;:()«»\"]+)", first))
    return clean_gloss(m[-1].group(1)) if m else None


def junk_target(gloss):
    """Lema al que remite una definición que no es tal («Participio de vilipendiar.»); None si es de verdad."""
    g = clean_gloss(gloss)
    if not g or len(g) > 250 or not FORM_RE.match(g):
        return None
    return form_target(g)


def classify(s):
    """('real', None) · ('form', [lemas]) · ('pointer', (tipo, destino)) · ('skip', None)"""
    g = clean_gloss(" ".join(x for x in s.get("glosses", []) if x))
    tags = s.get("tags", [])
    if s.get("form_of") or "form-of" in tags:
        if g and len(g) > 60 and not FORM_RE.match(g) and not POINTER_RE.match(g):
            return "real", None
        ts = [clean_gloss(fo["word"]) for fo in s.get("form_of") or [] if fo.get("word")]
        if not ts and g:
            t = form_target(g)
            ts = [t] if t else []
        return "form", ts
    if not g or "no-gloss" in tags or "¦" in g:
        return "skip", None
    if g.rstrip(". ").lower() == "apellido":
        return "skip", None
    if len(g) <= 250 and FORM_RE.match(g):
        t = form_target(g)
        return "form", [t] if t else []
    m = POINTER_RE.match(g)
    if m:
        return "pointer", (m.group(1), clean_gloss(m.group(2)))
    mp = PRON_STUB_RE.match(g)
    if mp:
        return "pointer", ("Forma pronominal", clean_gloss(mp.group(1)).lower())
    return "real", None


def real_senses(e):
    """Acepciones con definición de verdad (para gen_diarias.py)."""
    return [s for s in e.get("senses", []) if classify(s)[0] == "real"]


def fold(s):
    """Clave sin tildes ni eñe, como la que usa el ebook para buscar."""
    tr = str.maketrans("áéíóúüñÁÉÍÓÚÜÑàèìòùâêîôûäëïö", "aeiouunAEIOUUNaeiouaeiouaeio")
    return s.translate(tr).lower()


# ---------- fuentes ----------

def jsonl(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        for line in f:
            if '"lang_code": "es"' not in line:
                continue
            e = json.loads(line)
            if e.get("lang_code") == "es":
                yield e


def load_es(path):
    cache = path + ".pkl"
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(path):
        return pickle.load(open(cache, "rb"))
    out = []
    for e in jsonl(path):
        for k in ("translations", "categories", "sounds", "hyphenations", "etymology_links", "descendants",
                  "head_templates", "wikipedia", "inflection_templates"):
            e.pop(k, None)
        for s in e.get("senses", []):
            s.pop("categories", None)
        out.append(e)
    pickle.dump(out, open(cache, "wb"), protocol=5)
    return out


def load_en_relations(path):
    """palabra → {sinónimo: categorías}, palabra → {antónimo: categorías}"""
    syn, ant = defaultdict(dict), defaultdict(dict)
    for e in jsonl(path):
        w = e.get("word", "").strip()
        pos = POS_GROUP.get(e.get("pos"), e.get("pos")) or ""
        lists = [(e.get("synonyms"), syn), (e.get("antonyms"), ant)]
        for s in e.get("senses", []):
            lists += [(s.get("synonyms"), syn), (s.get("antonyms"), ant)]
        for items, d in lists:
            for it in items or []:
                x = clean_gloss(it.get("word"))
                if x and x != w:
                    d[w].setdefault(x, set()).add(pos)
    return syn, ant


def load_la(path):
    """Locuciones y refranes latinos con definición en español dentro de eswikt.jsonl.gz."""
    cache = path + ".la.pkl"
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(path):
        return pickle.load(open(cache, "rb"))
    out = []
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        for line in f:
            if '"lang_code": "la"' not in line:
                continue
            e = json.loads(line)
            if e.get("lang_code") != "la":
                continue
            w = e.get("word", "").strip()
            pt = e.get("pos_title", "") or ""
            if " " not in w or len(w) > 80 or not w[0].islower():
                continue
            if not any(k in pt for k in ("Locución", "Refrán", "Abreviatura")):
                continue
            for k in ("translations", "categories", "sounds", "hyphenations", "etymology_links", "descendants",
                      "head_templates", "wikipedia", "inflection_templates"):
                e.pop(k, None)
            for s in e.get("senses", []):
                s.pop("categories", None)
            out.append(e)
    pickle.dump(out, open(cache, "wb"), protocol=5)
    return out


def good_en_word(w):
    if not w or len(w) > 80 or BAD_EN_KEY.match(w):
        return False
    if " " not in w:
        return w.islower() and any(c.isalpha() for c in w)
    s = w.lstrip("¡¿")
    return bool(s) and s[0].islower() and any(c.isalpha() for c in s)


def load_en_glosses(path):
    """(en_rich, en_alt): palabra → ([(categoría, definición, tags, topics, ejemplo)], [formas])
    y variantes ortográficas limpias (remplazar → reemplazar) del Wikcionario inglés."""
    cache = path[:-len(".jsonl.gz")] + ".rich.pkl" if path.endswith(".jsonl.gz") else path + ".rich.pkl"
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(path):
        return pickle.load(open(cache, "rb"))
    out, alt = {}, {}
    for e in jsonl(path):
        w, pos = e.get("word", "").strip(), e.get("pos")
        if pos not in POS_ES or not good_en_word(w):
            continue
        gs, fs = out.setdefault(w, ([], []))
        seen_pg = {(x[0], x[1]) for x in gs}
        for s in e.get("senses", []):
            t = s.get("tags", []) or []
            if s.get("alt_of"):
                if "misspelling" not in t and "eye-dialect" not in t and "nonstandard" not in t:
                    for ao in s["alt_of"]:
                        aw = clean_gloss(ao.get("word"))
                        if aw and aw != w and fold(aw) != fold(w) and w not in alt:
                            alt[w] = aw
                continue
            if s.get("form_of") or "form-of" in t or "alt-of" in t:
                continue
            g = clean_gloss((s.get("glosses") or [""])[-1])
            if g and not EN_POINTER.search(g) and (pos, g) not in seen_pg:
                seen_pg.add((pos, g))
                tags = [x for x in t if x in TAGS]
                topics = [x for x in (s.get("topics") or []) if x in TOPICS]
                ex_text = ""
                for ex in s.get("examples") or []:
                    et = (ex.get("text") or "").strip()
                    if et and len(et) <= 300:
                        ex_text = et
                        break
                gs.append((pos, g, tags, topics, ex_text))
        for fm in e.get("forms", []) or []:
            f = (fm.get("form") or "").strip()
            if f and f != w and " " not in f and WORD_CHARS.match(f) and f not in fs:
                fs.append(f)
    out = {w: v for w, v in out.items() if v[0]}
    pickle.dump((out, alt), open(cache, "wb"), protocol=5)
    return out, alt


def load_wordnet(mcr_path, wn_dir):
    syn2w, w2syn = defaultdict(list), defaultdict(list)
    for line in open(mcr_path, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) != 3 or p[1] != "spa:lemma":
            continue
        w = p[2].replace("_", " ").strip()
        if w not in syn2w[p[0]]:
            syn2w[p[0]].append(w)
            w2syn[w].append(p[0])
    ant = defaultdict(set)
    for fn in ("data.noun", "data.verb", "data.adj", "data.adv"):
        for line in open(os.path.join(wn_dir, fn), encoding="latin-1"):
            if line.startswith("  "):
                continue
            parts = line.split(" | ")[0].split()
            off, ss_type = parts[0], parts[2]
            i = 4 + 2 * int(parts[3], 16)
            npt = int(parts[i])
            i += 1
            sid = f"{off}-{'a' if ss_type in 'as' else ss_type}"
            for _ in range(npt):
                sym, toff, tpos = parts[i:i + 3]
                i += 4
                if sym == "!":
                    ant[sid].add(f"{toff}-{'a' if tpos in 'as' else tpos}")
    return syn2w, w2syn, ant


def load_freq(path):
    freq = {}
    for line in open(path, encoding="utf-8"):
        p = line.split()
        if len(p) == 2 and p[0] not in freq:
            freq[p[0]] = int(p[1])
    return freq


# ---------- diccionario ----------

class Dic:
    def __init__(self, src):
        print("leyendo el Wikcionario…", file=sys.stderr)
        self.entries = defaultdict(list)     # palabra → entradas con acepciones reales o remisiones
        self.forms = defaultdict(set)        # forma → lemas
        self.pointer_only = {}               # palabra sin acepciones propias → (tipo, destino)
        self.real = set()
        empty = {}                           # páginas sin definiciones: sonreír, retroceder
        for e in load_es(os.path.join(src, "eswikt.jsonl.gz")):
            w = e.get("word", "").strip()
            if not w or len(w) > 80:
                continue
            cls = [classify(s) for s in e.get("senses", [])]
            e["_cls"] = cls
            kinds = {c[0] for c in cls}
            if "real" in kinds or "pointer" in kinds:
                self.entries[w].append(e)
            if "real" in kinds:
                self.real.add(w)
            elif kinds <= {"skip"} and e.get("pos") in POS_ES:     # solo acepciones vacías, no formas
                empty.setdefault(w, e)
            for k, v in cls:
                if k == "form":
                    for t in v:
                        if t and t != w:
                            self.forms[w].add(t)
            if kinds & {"real", "pointer"} and e.get("pos") in ("noun", "adj", "verb", "adv", "pron", "det", "num"):
                for fm in e.get("forms", []) or []:
                    fw = (fm.get("form") or "").strip()
                    if fw and fw != w and " " not in fw and WORD_CHARS.match(fw):
                        self.forms[fw].add(w)
        for w, es in self.entries.items():
            if w in self.real:
                continue
            for e in es:
                for k, v in e["_cls"]:
                    if k == "pointer" and w not in self.pointer_only and v[1] != w:
                        self.pointer_only[w] = v
        # Locuciones y refranes latinos con definición en español dentro de eswikt.jsonl.gz
        existing_fold = {fold(w) for w in self.entries}
        n_la = 0
        for e in load_la(os.path.join(src, "eswikt.jsonl.gz")):
            w = e.get("word", "").strip()
            if not w or fold(w) in existing_fold:
                continue
            cls = [classify(s) for s in e.get("senses", [])]
            e["_cls"] = cls
            if any(c[0] == "real" for c in cls):
                self.entries[w].append(e)
                self.real.add(w)
                existing_fold.add(fold(w))
                n_la += 1
        self.freq = load_freq(os.path.join(src, "es_full.txt"))
        self._english(src, empty)
        print(f"lemas: {len(self.real)} (latín: {n_la}, con definición en inglés: {len(self.english)})  "
              f"remisiones: {len(self.pointer_only)}  formas: {len(self.forms)}", file=sys.stderr)

        self._resolved = {}
        # frecuencia de la familia: el lema y sus formas que no son lemas por sí mismas
        self.fam = defaultdict(int)
        for w in self.real:
            self.fam[w] += self.freq.get(w.lower(), 0)
        for f in self.forms:
            if f in self.real:
                continue
            n = self.freq.get(f.lower(), 0)
            if n:
                ls = self.resolve(f)
                # una forma compartida (pienso: pensar y piensar) solo cuenta para los lemas del eswikt
                for l in [l for l in ls if l not in self.from_en] or ls:
                    self.fam[l] += n
        self.quality = {}
        for w in self.real:
            ok = any(k == "real" and not (set(s.get("tags", [])) & WEAK_TAGS)
                     for e in self.entries[w] for s, (k, _) in zip(e.get("senses", []), e["_cls"]))
            self.quality[w] = 1.0 if ok and not (w in self.from_en and w in self.forms) else 0.2
        # tiene alguna acepción general (ni regional, ni coloquial, ni anticuada): va antes que sus homónimos
        self.general = {w for w in self.real - self.english
                        if not (w in self.from_en and w in self.forms) and
                        any(k == "real" and not (set(s.get("tags", [])) & (MARKED_TAGS | WEAK_TAGS))
                            for e in self.entries[w] for s, (k, _) in zip(e.get("senses", []), e["_cls"]))}

        self._relations(src)
        self._expressions()
        self._derived()

    def _english(self, src, empty):
        """Completa las palabras y locuciones que el Wikcionario español no define (páginas vacías tras
        borrar el DRAE, formas sin lema, locuciones, refranes y léxico literario/técnico) con el
        Wikcionario inglés (traducido en definiciones_es.tsv), sus variantes ortográficas y
        definiciones_vacias_es.tsv para páginas vacías sin ficha inglesa."""
        en, en_alt = load_en_glosses(os.path.join(src, "enwikt-es.jsonl.gz"))
        here = os.path.dirname(os.path.abspath(__file__))
        # definiciones en español escritas a partir de las inglesas: palabra, categoría, inglés, español
        es = {}
        path = os.path.join(here, "definiciones_es.tsv")
        if os.path.exists(path):
            for line in open(path, encoding="utf-8"):
                p = line.rstrip("\n").split("\t")
                if len(p) == 4 and not line.startswith("#") and p[3].strip():
                    es[tuple(p[:3])] = p[3].strip()
        # definiciones en español para páginas vacías de eswikt sin entrada en enwikt: palabra, categoría, español
        es_empty = {}
        epath = os.path.join(here, "definiciones_vacias_es.tsv")
        if os.path.exists(epath):
            for line in open(epath, encoding="utf-8"):
                p = line.rstrip("\n").split("\t")
                if len(p) == 3 and not line.startswith("#") and p[2].strip():
                    es_empty[(p[0], p[1])] = p[2].strip()
        self.english = set()    # palabras con alguna acepción aún sin traducir
        self.from_en = set()    # palabras que vienen solo de enwikt (no eran página de eswikt)

        def to_verb():
            n = 0
            for t in {t for ts in self.forms.values() for t in ts if t not in self.entries and t not in self.forms}:
                v = bare_verb(t, self.real)
                if v:
                    self.forms[t].add(v)
                    n += 1
            return n
        to_verb()

        # Locuciones ya citadas con significado en eswikt: no hace falta duplicarlas desde enwikt
        cited_phrases = set()
        for es_list in self.entries.values():
            for e in es_list:
                for field in ("idioms", "proverbs"):
                    for it in e.get(field, []) or []:
                        p = re.sub(r"\s+", " ", clean_gloss(it.get("word"))).strip(" .,;")
                        if p and it.get("sense"):
                            cited_phrases.add(p.lower())

        for w in sorted(en):
            if w in self.entries:
                continue
            if w in self.forms and w not in empty:
                continue
            if " " in w and w.lower() in cited_phrases:
                continue
            glosses, en_forms = en[w]
            page = empty.get(w)
            by_pos = defaultdict(list)
            for item in glosses:
                by_pos[item[0]].append(item)
            has_untranslated = False
            for pos, items in by_pos.items():
                # formas: la tabla de la página española vacía (trae los imperativos con su persona) o la inglesa
                forms = page.get("forms", []) if page and page.get("pos") == pos else [{"form": f} for f in en_forms]
                items = items[:N_EN_SENSES]
                done = [es.get((w, pos, it[1])) for it in items]
                if not all(done):
                    has_untranslated = True
                senses = []
                for i, (it, t) in enumerate(zip(items, done)):
                    _, g, tags, topics, ex_text = it
                    s = {"glosses": [t if t else g], "sense_index": str(i + 1)}
                    if tags:
                        s["tags"] = tags
                    if topics:
                        s["topics"] = topics
                    if ex_text:
                        s["examples"] = [{"text": ex_text}]
                    if not t and any(done):
                        s["raw_tags"] = ["en inglés"]
                    senses.append(s)
                base_title = POS_ES_MULTI.get(pos, POS_ES[pos]) if " " in w else POS_ES[pos]
                title = base_title if any(done) else f"{base_title} (definición en inglés)"
                e = {"word": w, "pos": pos, "pos_title": title, "forms": forms, "senses": senses}
                e["_cls"] = [("real", None)] * len(e["senses"])
                self.entries[w].append(e)
                for fm in forms:
                    fw = (fm.get("form") or "").strip()
                    if fw and fw != w and " " not in fw and WORD_CHARS.match(fw):
                        self.forms[fw].add(w)
            self.real.add(w)
            if w not in empty:
                self.from_en.add(w)
            if has_untranslated:
                self.english.add(w)

        # Variantes ortográficas limpias para páginas vacías de eswikt (remplazar → reemplazar, trasmitir → transmitir)
        for w, page in sorted(empty.items()):
            if w in self.entries:
                continue
            target = en_alt.get(w)
            if target and target in self.real and w not in self.pointer_only:
                pos = page.get("pos") or "verb"
                forms = page.get("forms", [])
                e = {"word": w, "pos": pos, "pos_title": page.get("pos_title") or POS_ES.get(pos, ""),
                     "forms": forms, "senses": [{"glosses": [f"Variante de {target}."], "sense_index": "1"}]}
                e["_cls"] = [("pointer", ("Variante", target))]
                self.entries[w].append(e)
                self.pointer_only[w] = ("Variante", target)
                for fm in forms:
                    fw = (fm.get("form") or "").strip()
                    if fw and fw != w and " " not in fw and WORD_CHARS.match(fw):
                        self.forms[fw].add(w)

        # Páginas vacías de eswikt sin ficha en inglés: definiciones_vacias_es.tsv (conservando sus formas)
        for w, page in sorted(empty.items()):
            if w in self.entries or w in self.forms:
                continue
            pos = page.get("pos") or ""
            d_es = es_empty.get((w, pos))
            if not d_es:
                continue
            forms = page.get("forms", [])
            title = page.get("pos_title") or POS_ES.get(pos, "")
            e = {"word": w, "pos": pos, "pos_title": title, "forms": forms,
                 "senses": [{"glosses": [d_es], "sense_index": "1"}]}
            e["_cls"] = [("real", None)]
            self.entries[w].append(e)
            for fm in forms:
                fw = (fm.get("form") or "").strip()
                if fw and fw != w and " " not in fw and WORD_CHARS.match(fw):
                    self.forms[fw].add(w)
            self.real.add(w)

        to_verb()                                   # sonreírse → sonreír, que ya tiene ficha

    # --- formas y remisiones ---

    def resolve(self, w, depth=0, seen=None):
        """Lemas con definición de verdad a los que lleva una palabra (vilipendiada → vilipendiar)."""
        if depth == 0 and w in self._resolved:
            return self._resolved[w]
        seen = seen if seen is not None else set()
        if w in seen or depth > 3:
            return []
        seen.add(w)
        if depth > 0 and w in self.real:
            return [w]
        out = []
        nxt = sorted(self.forms.get(w, ()))
        if w in self.pointer_only:
            nxt.append(self.pointer_only[w][1])
        for l in nxt:
            for r in self.resolve(l, depth + 1, seen):
                if r not in out:
                    out.append(r)
        if depth == 0:
            self._resolved[w] = out
        return out

    def weight(self, w):
        return self.fam.get(w, 0) * self.quality.get(w, 1.0)

    def lemma_of(self, w):
        """La palabra tal cual si es lema; si no, su lema más usado."""
        if w in self.real:
            return w
        r = self.resolve(w)
        if r:
            return max(r, key=self.weight)
        return None

    def first_gloss(self, w):
        l = self.lemma_of(w)
        if not l:
            return None
        for e in self.entries[l]:
            for s, (k, _) in zip(e.get("senses", []), e["_cls"]):
                if k == "real":
                    return clean_gloss(" — ".join(g for g in s["glosses"] if g))
        return None

    # --- sinónimos y antónimos ---

    def _relations(self, src):
        print("relaciones…", file=sys.stderr)
        # inversas: si «respeto» da «desdén» como antónimo, «desdén» tiene «respeto» como antónimo
        self.inv_syn, self.inv_ant = defaultdict(dict), defaultdict(dict)
        self.known = defaultdict(set)       # lo que el Wikcionario ya relaciona con la palabra
        for w, es in self.entries.items():
            for e in es:
                pos = POS_GROUP.get(e.get("pos"), e.get("pos")) or ""
                marked = {s.get("sense_index", ""): bool(set(s.get("tags", [])) & MARKED_TAGS)
                          for s in e.get("senses", [])}
                for key, inv in (("synonyms", self.inv_syn), ("antonyms", self.inv_ant)):
                    for it in e.get(key, []) or []:
                        x = clean_gloss(it.get("word"))
                        if x and x != w:
                            idx = [i.strip() for i in re.split(r"[,;]", it.get("sense_index", "") or "") if i.strip()]
                            weak = bool(idx) and all(marked.get(i, False) for i in idx)
                            inv[x].setdefault(w, set()).add(pos + ("~" if weak else ""))
                            if key == "synonyms":
                                self.known[w].add(x)
                for it in e.get("related", []) or []:
                    x = clean_gloss(it.get("word"))
                    if x and x != w:
                        self.known[w].add(x)
                # definiciones que son sinónimos: «Cuerdo, prudente.»
                for sense, (k, _) in zip(e.get("senses", []), e["_cls"]):
                    if k != "real":
                        continue
                    g = clean_gloss(" ".join(sense.get("glosses", [])))
                    for part in re.split(r"[,;]\s*", g.rstrip(". ")):
                        part = part.strip().lower()
                        if part and len(part.split()) <= 2 and part != w and WORD_CHARS.match(part):
                            self.known[w].add(part)
        pk = os.path.join(src, "enwikt-es.relations2.pkl")
        if os.path.exists(pk):
            self.en_syn, self.en_ant = pickle.load(open(pk, "rb"))
        else:
            self.en_syn, self.en_ant = load_en_relations(os.path.join(src, "enwikt-es.jsonl.gz"))
            pickle.dump((self.en_syn, self.en_ant), open(pk, "wb"))
        self.syn2w, self.w2syn, self.wn_ant = load_wordnet(os.path.join(src, "wn-data-spa.tab"),
                                                           os.path.join(src, "wordnet"))

    # --- expresiones ---

    def _expressions(self):
        """Locuciones y refranes, y las palabras con las que se encuentran.

        Salen de las entradas de varias palabras del Wikcionario y de las que cada página cita en sus
        secciones de locuciones y refranes (con su significado cuando lo trae). Una cita tiene que
        contener la palabra de su página: así se descartan trozos rotos como «de espaldas» en «gato»."""
        print("expresiones…", file=sys.stderr)
        self.expr_def, self.expr_rank = {}, {}
        cited = defaultdict(set)
        for w, es in self.entries.items():
            if " " not in w or w[0].isupper() or len(w) > 80 or w not in self.real:
                continue
            if all(e.get("pos") == "name" for e in es):
                continue
            g = self.first_gloss(w)
            if not g:
                continue
            pos = " ".join(e.get("pos_title", "") for e in es)
            self.expr_def[w] = g
            is_idiom = any(k in pos for k in IDIOM_POS) or any((e.get("pos_title") or "").strip() == "Locución" for e in es)
            self.expr_rank[w] = 0 if is_idiom else 2
        # refranes citados sin definición en el Wikcionario: refranes_es.tsv
        prov_es = {}
        ppath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "refranes_es.tsv")
        if os.path.exists(ppath):
            for line in open(ppath, encoding="utf-8"):
                parts = line.rstrip("\n").split("\t")
                if len(parts) == 2 and not line.startswith("#") and parts[1].strip():
                    prov_es[parts[0]] = parts[1].strip()
        for w, es in self.entries.items():
            key = fold(w)[:4]
            for e in es:
                for field in ("idioms", "proverbs"):
                    for it in e.get(field, []) or []:
                        p = re.sub(r"\s+", " ", clean_gloss(it.get("word"))).strip(" .,;")
                        if " " not in p or len(p) > 80 or p[0].isupper() or not PHRASE_CHARS.match(p):
                            continue
                        if not any(fold(t).startswith(key) for t in TOKEN.findall(p)):
                            continue
                        cited[p].add(w)
                        sense = clean_gloss(it.get("sense", "")).strip(" .;:|")
                        if p not in self.expr_def:
                            if sense:
                                self.expr_def[p] = sense[0].upper() + sense[1:]
                                self.expr_rank[p] = 1
                            elif p in prov_es:
                                self.expr_def[p] = prov_es[p]
                                self.expr_rank[p] = 1
                            elif field == "proverbs":
                                self.expr_def[p] = ""
                                self.expr_rank[p] = 1
        self.expr_by_word = defaultdict(set)     # palabra tal como aparece → expresiones
        self.expr_by_lemma = defaultdict(set)    # lema → expresiones
        self.expr_key = defaultdict(set)         # expresión → palabras por las que más se identifica
        for p in self.expr_def:
            toks = [t.lower() for t in TOKEN.findall(p)]
            toks = [t for t in toks if t not in STOP and len(t) >= 3]
            if not toks:
                continue
            rare = min(self.freq.get(t, 0) for t in toks)
            for t in toks:
                l = self.lemma_of(t)
                self.expr_by_word[t].add(p)
                if l:
                    self.expr_by_lemma[l].add(p)
                if self.freq.get(t, 0) == rare:
                    self.expr_key[p].update({t, l})
            for w in cited.get(p, ()):
                self.expr_by_lemma[w].add(p)
                self.expr_key[p].add(w)
        print(f"expresiones: {len(self.expr_def)}  palabras que llevan a alguna: "
              f"{len(set(self.expr_by_word) | set(self.expr_by_lemma))}", file=sys.stderr)

    def expressions(self, w, surface_only=False):
        """Expresiones de una palabra: primero las que dependen de ella, luego las locuciones de verdad."""
        ps = set(self.expr_by_word.get(w.lower(), ()))
        if not surface_only:
            ps |= self.expr_by_lemma.get(w, set())
        ps.discard(w)
        return sorted(ps, key=lambda p: (w not in self.expr_key[p] and w.lower() not in self.expr_key[p],
                                         self.expr_rank.get(p, 1), not self.expr_def.get(p), len(p), p))

    def expr_html(self, title, ps, n):
        lines = []
        for p in ps[:n]:
            d = self.expr_def.get(p, "")
            if len(d) > 170:
                d = d[:170].rsplit(" ", 1)[0] + "…"
            lines.append(f"• <b>{esc(p)}</b>" + (f": {esc(d)}" if d else ""))
        if len(ps) > n:
            lines.append(f"<i>(y {len(ps) - n} más)</i>")
        return f"<i>{title}:</i><br/>" + "<br/>".join(lines) if lines else ""

    def expr_entry(self, p):
        """Ficha de una locución o refrán citado que no tiene entrada propia."""
        d = self.expr_def.get(p)
        if not d:
            return ""
        kind = "refrán" if d.startswith("Refrán") else "locución"
        return f"<b>{esc(p)}</b> · <i>{kind}</i><br/><b>1.</b> {esc(d)}"

    # --- palabras derivadas ---

    def _derived(self):
        """Palabras que el Wikcionario no trae pero se entienden por su base: adverbios en -mente
        (ineluctablemente → ineluctable), verbos con pronombres pegados (menoscabándolo, decírselo,
        siéntate, díjole), superlativos (guapísima), diminutivos (hermanita) y adjetivos en -nte
        (deprimente → deprimir). Solo entran las que no tienen ficha, ni tal cual ni con otras tildes.

        Los adverbios salen de todos los adjetivos. Los verbos llevan un pronombre en el infinitivo,
        el gerundio y el imperativo de tú y usted; las demás combinaciones solo en los verbos de uso
        frecuente o si aparecen en la lista de frecuencias; van al final para no tapar a las demás
        (deprimente no es «deprimen + te»). Superlativos, diminutivos y adjetivos en -nte, solo si
        aparecen en esa lista."""
        print("derivadas…", file=sys.stderr)
        self.derived = defaultdict(list)          # palabra → [(base, nota)]
        # lo que solo tiene la definición inglesa también se deduce; para adverbios en -mente de enwikt,
        # además de su definición en español, se añade debajo la ficha del adjetivo base (abyectamente → abyecto)
        taken = {fold(w) for w in set(self.entries) | set(self.forms) | set(self.expr_def) if w not in self.english}
        taken_es = {fold(w) for w in set(self.entries) | set(self.forms) | set(self.expr_def)
                    if w not in self.english and w not in self.from_en}
        done, other = set(), set()

        def add(w, base, note, exact=False, allow_en=False):
            """exact (verbos con pronombres): basta con que no exista tal cual (verte, aunque exista verté)
            o que lo que exista sea otra cosa (dime, aunque haya un «dime» sustantivo)."""
            if (fold(w), base) in done:
                return
            if exact:
                if w in self.forms or fold(w) in other or \
                        (w in self.entries and (w == base or {base, self.lemma_of(base)} & set(self.resolve(w)))):
                    return
            elif fold(w) in (taken_es if allow_en else taken):
                return
            else:
                other.add(fold(w))
            done.add((fold(w), base))
            self.derived[w].append((base, note))

        def pos_of(w):
            return {e.get("pos") for e in self.entries.get(w, ())}

        ffreq = defaultdict(int)                  # frecuencia sin tildes: en los subtítulos faltan muchas
        for w, n in self.freq.items():
            ffreq[fold(w)] += n

        # adverbios en -mente: ineluctable → ineluctablemente, rápido → rápidamente
        for a in self.real:
            if not (a.islower() and " " not in a and WORD_CHARS.match(a) and "adj" in pos_of(a)):
                continue
            fem = a[:-1] + "a" if a.endswith("o") else a
            for e in self.entries[a]:
                for fm in e.get("forms", []) or []:
                    f, t = (fm.get("form") or "").strip(), fm.get("tags", [])
                    if "feminine" in t and "plural" not in t and f and " " not in f and WORD_CHARS.match(f):
                        fem = f
            add(fem + "mente", a, f"adverbio: de manera {fem}", allow_en=True)
        for w, n in self.freq.items():             # desesperadamente: de un participio
            b = w[:-5]
            if w.endswith("mente") and n >= 2 and len(b) >= 4 and fold(w) not in taken and w not in self.derived \
                    and self.lemma_of(b):
                add(w, b, f"adverbio: de manera {b}")

        # superlativos y diminutivos que aparecen en la lista de frecuencias
        sup_bases, dim_bases = {}, {}
        for w in set(self.real) | set(self.forms):
            if not w.islower() or " " in w or len(w) < 3:
                continue
            ps = pos_of(w) if w in self.real else {p for l in self.resolve(w) for p in pos_of(l)}
            participle = w not in self.real and re.search(r"[ai]d[oa]s?$", w) and "verb" in ps
            if ps & {"adj", "adv", "det", "pron", "num"} or participle:
                sup_bases.setdefault(fold(w), w)
            if ps & {"adj", "adv", "noun"} or participle:
                dim_bases.setdefault(fold(w), w)
        for w, n in self.freq.items():
            if n < 2 or fold(w) in taken or not w.isalpha():
                continue
            m = SUPERLATIVE.match(w)
            if m:
                b = self.likeliest(sup_bases, self.superlative_bases(m.group(1), m.group(2)))
                if b:
                    add(w, b, f"superlativo de {b}")
                continue
            m = DIMINUTIVE.match(w)
            if m:
                b = self.likeliest(dim_bases, self.diminutive_bases(*m.groups()))
                if b:
                    add(w, b, f"diminutivo de {b}")
                continue
            m = AUG_DESP.match(w)
            if m and n >= 3:
                s, suf, end = m.groups()
                cands = [s + end, s + ("o" if end[0] == "a" else "a"), s + "e", s]
                if s.endswith(("qu", "gu")):
                    cands.append(s[:-2] + ("c" if s.endswith("qu") else "g") + end)
                b = self.likeliest(dim_bases, cands)
                if b:
                    b = self.lemma_of(b) or b
                if b and b in self.real - self.from_en and (len(s) >= 4 or self.freq.get(b, 0) >= 100):
                    kind = "despectivo" if suf in ("uch", "zuel") else "aumentativo"
                    add(w, b, f"{kind} de {b}")

        # prefijos productivos inequívocos (antivicio, autosabotaje, sobrecompensar, superdivertido…)
        pref_bases = {}
        for w in self.real - self.from_en:
            if w.islower() and " " not in w and len(w) >= 5 and w.isalpha() and pos_of(w) & {"noun", "adj", "verb", "adv"}:
                pref_bases.setdefault(fold(w), w)
        for w, n in self.freq.items():
            if n < 3 or fold(w) in taken or not w.isalpha() or len(w) < 9:
                continue
            for pref, gloss in PROD_PREFIXES:
                if w.startswith(pref):
                    rest = w[len(pref):]
                    if len(rest) < 5:
                        continue
                    cands = [rest]
                    if rest.startswith("rr") and pref[-1] in "aeiou":
                        cands.append(rest[1:])
                    b = self.likeliest(pref_bases, cands)
                    if b:
                        add(w, b, f"{pref}- ({gloss}) + {b}")
                        break

        # adjetivos en -nte de un verbo: deprimente → deprimir (que deprime)
        for w, n in self.freq.items():
            m = re.match(r"^(.{3,})(ante|iente|ente)s?$", w)
            if n < 5 or not m or fold(w) in taken:
                continue
            s = m.group(1)
            for v in ([s + "ar"] if m.group(2) == "ante" else [s + "ir", s + "er"]):
                if v in self.real and "verb" in pos_of(v):
                    p3 = next((b for k, b in self.verb_bases(v, finite=True) if k == "presente"), None)
                    add(w, v, f"adjetivo: que {p3}" if p3 else "adjetivo")
                    break

        # verbos con pronombres
        n_other = len(self.derived)
        verbs = sorted((v for v in self.real if re.fullmatch(r"[a-zñ]*([aei]r|ír)", v) and "verb" in pos_of(v)),
                       key=lambda v: -self.fam.get(v, 0))
        top = set(verbs[:N_VERB_ALL])
        for v in verbs:
            for kind, base in self.verb_bases(v):
                for cl in ENCLITICS[kind]:
                    w = attach(base, cl)
                    basic = len(cl) == 1 and kind in ("infinitivo", "gerundio", "tú", "usted")
                    if v not in top and not basic and not ffreq.get(fold(w)):
                        continue
                    reflexive = (cl[0] == "se" and (len(cl) == 1 or cl[1] not in ACCUS)) or \
                        (kind, cl[0]) in (("tú", "te"), ("vosotros", "os"), ("nosotros", "nos"))
                    src = v + "se" if reflexive and v + "se" in self.entries else v
                    add(w, src, " + ".join((base,) + cl), exact=True)
        print(f"derivadas: {n_other} y verbos con pronombres: {len(self.derived) - n_other}", file=sys.stderr)

    def verb_bases(self, v, finite=False):
        """[(clase, forma)] de un verbo para pegarle pronombres: infinitivo, gerundio, imperativos y,
        para la literatura de antes, algunas formas conjugadas («antiguo»). finite: con el presente."""
        out = [("infinitivo", v)]
        for e in self.entries.get(v, ()):
            if e.get("pos") != "verb":
                continue
            for fm in e.get("forms", []) or []:
                f, t = (fm.get("form") or "").strip(), set(fm.get("tags", []))
                raw = " ".join(fm.get("raw_tags") or [])
                if not f or " " in f or not WORD_CHARS.match(f) or "x" in (fm.get("raw_tags") or []):
                    continue
                if "gerund" in t:
                    out.append(("gerundio", f))
                elif "imperative" in t:
                    k = next((p for p in ("ustedes", "usted", "vosotros", "nosotros", "vos", "tú") if f"({p})" in raw),
                             None)
                    if k:
                        out.append((k, f))
                elif "vos-form" not in t and "compound" not in t:
                    core = t - {"first-person", "second-person", "third-person", "singular", "plural"}
                    third = "third-person" in t
                    if finite and core == {"indicative", "present"} and third and "singular" in t:
                        out.append(("presente", f))
                    if (third and core in ({"indicative", "present"}, {"indicative", "present", "perfect"},
                                           {"indicative", "past", "imperfect"})) or \
                            (third and "singular" in t and core == {"conditional"}):
                        out.append(("antiguo", f))
            break
        return list(dict.fromkeys(out))

    def likeliest(self, bases, cands):
        """La más usada de las palabras candidatas que existen (pececito → pez, no «pece»)."""
        found = [bases[fold(c)] for c in cands if fold(c) in bases]
        return max(found, key=lambda b: self.weight(self.lemma_of(b) or b)) if found else None

    @staticmethod
    def superlative_bases(s, suf):
        """Palabras de las que puede salir un superlativo (s + ísim/érrim + o, a, os, as)."""
        if suf == "érrim":
            return [s + "re", s + "ro", s + "o"]                       # libérrimo, misérrimo
        out = [s + "o", s + "e", s]
        if s.endswith("qu"):
            out += [s[:-2] + "co", s[:-2] + "ca"]                      # riquísimo, cerquísima
        if s.endswith("gu"):
            out += [s[:-2] + "go", s[:-1] + "o"]                       # larguísimo, antiquísimo → antiguo
        if s.endswith("c"):
            out += [s[:-1] + "z", s[:-1]]                              # ferocísimo, jovencísimo
        if s.endswith("bil"):
            out.append(s[:-3] + "ble")                                 # amabilísimo
        out.append(s + "io")                                           # amplísimo
        for a, b in (("o", "ue"), ("e", "ie")):                        # novísimo, fortísimo, certísimo
            i = s.rfind(a)
            if i > 0:
                out += [s[:i] + b + s[i + 1:] + x for x in ("o", "e")]
        return out

    @staticmethod
    def diminutive_bases(s, suf, end):
        """Palabras de las que puede salir un diminutivo (s + suf + end), con su mismo género y número."""
        pl = ("s", "es") if end.endswith("s") else ("",)
        if suf in ("it", "ill"):                                       # hermanita, lejitos, poquito, amiguito
            out = [s + end]
            if s.endswith(("qu", "gu")):
                out.append(s[:-2] + ("c" if s.endswith("qu") else "g") + end)
            return out
        if suf in ("cit", "cill"):                                     # madrecita, camioncito, amorcitos
            return [s + p for p in pl]
        out = [s + "e" + p for p in pl[:1]] + [s + p for p in pl] + [s + end]   # cochecito, panecillo, viejecito
        if s.endswith("c"):
            out.append(s[:-1] + "z")                                   # pececito, lucecita
        return out

    def derived_parts(self, w, short_cache, skip=()):
        """Secciones de una palabra derivada: [(lema, html)] con su base y lo que significa."""
        parts = []
        for src, note in self.derived.get(w, ()):
            for l in ([src] if src in self.real else self.sections(src)[:2]):
                if l in skip or any(l == x for x, _ in parts):
                    continue
                if l not in short_cache:
                    short_cache[l] = self.article(l, full=False, max_senses=6)
                if short_cache[l]:          # como las formas: la app saca el lema de «<b>w</b> → <b>lema</b>»
                    parts.append((l, f"<b>{esc(w)}</b> → <b>{esc(l)}</b> <i>({esc(note)})</i><br/>" + short_cache[l]))
        return parts

    def norm_candidate(self, c, w):
        """Lema de un sinónimo propuesto, o None si no sirve (es la propia palabra, una forma suya…)."""
        c = clean_gloss(c)
        if not c or c == w or len(c) > 40:
            return None
        if c in self.real:
            l = c
        elif " " in c:
            l = c if all(p in SMALL_WORDS or self.lemma_of(p) for p in c.split()) else None
        else:
            l = None
            # femeninos y plurales de adjetivos y participios: concisa → conciso, consternadas → consternado
            for suf, rep in (("as", "o"), ("os", "o"), ("a", "o"), ("es", ""), ("s", "")):
                if c.endswith(suf) and len(c) > len(suf) + 2:
                    m = c[: len(c) - len(suf)] + rep
                    if m in self.real or (re.search(r"[ai]do$", m) and m in self.forms):
                        l = m
                        break
            if not l and re.search(r"[ai]do$", c) and c in self.forms:
                l = c
            if not l:
                l = self.lemma_of(c)
        if not l or l == w or w in self.resolve(l) or l in self.resolve(w):
            return None
        if l == w + "se" or w == l + "se":      # llevar / llevarse
            return None
        return l

    def rank(self, cands):
        """{palabra: puntos} → los que tienen al menos 2, ordenados: más puntos, mejor calidad, más frecuente."""
        good = [c for c in cands if cands[c] >= 2]
        return sorted(good, key=lambda c: (-cands[c], -self.quality.get(c, 1.0), -self.freq.get(c.lower(), 0), c))

    def extra_relations(self, w, shown_syn, shown_ant, pos, has_syn):
        """Sinónimos y antónimos que no vienen en las acepciones del Wikcionario en español.

        Cada indicio suma: lista inversa del Wikcionario o Wikcionario inglés, 2 puntos (1 si la acepción
        de origen es regional, coloquial o anticuada); cada significado del WordNet confirmado por el
        Wikcionario, 1 punto (la antonimia, 2); estar en la propia definición («Cuerdo, prudente.»), 1 punto.
        Si el Wikcionario no da ningún sinónimo, el WordNet cuenta 2 puntos cuando la palabra tiene pocos
        significados. Entra lo que llega a 2 puntos, es de la misma categoría gramatical que lo mostrado
        y no es un arcaísmo."""
        syn, ant = defaultdict(int), defaultdict(int)

        def add(d, c, shown, pts, cpos=None):
            if cpos is not None:
                ok = {p.rstrip("~") for p in cpos} & pos
                if not ok:
                    return
                if all(p.endswith("~") for p in cpos if p.rstrip("~") in pos):
                    pts = 1
            l = self.norm_candidate(c, w)
            if l and l not in shown and self.quality.get(l, 1.0) >= 1.0:
                d[l] += pts

        for c, ps in self.inv_syn.get(w, {}).items():
            add(syn, c, shown_syn, 2, ps)
        for c, ps in self.en_syn.get(w, {}).items():
            add(syn, c, shown_syn, 2, ps)
        for c, ps in self.inv_ant.get(w, {}).items():
            add(ant, c, shown_ant, 2, ps)
        for c, ps in self.en_ant.get(w, {}).items():
            add(ant, c, shown_ant, 2, ps)

        gloss_words = self.known.get(w, set())
        known = gloss_words | set(self.inv_syn.get(w, ())) | set(self.en_syn.get(w, ())) | shown_syn
        all_syn = self.w2syn.get(w, [])
        synsets = [s for s in all_syn if POS_GROUP[s[-1]] in pos]
        few = len(all_syn) <= 3
        alone = not (has_syn or self.inv_syn.get(w) or self.en_syn.get(w)) and len(all_syn) <= 5
        same = set()
        for s in synsets:
            same.update(self.syn2w[s])
        for s in synsets:
            members = self.syn2w[s]
            confirmed = bool(set(members) & known)
            if confirmed or alone:
                for c in members[:8]:
                    add(syn, c, shown_syn, 1 if confirmed else 2)
                    if c in gloss_words:
                        add(syn, c, shown_syn, 1)
            if confirmed or few:
                for a in self.wn_ant.get(s, ()):
                    for c in self.syn2w.get(a, []):
                        if c not in same:
                            add(ant, c, shown_ant, 2)
        for c in list(ant):
            syn.pop(c, None)
        return self.rank(syn), self.rank(ant)

    # --- fichas ---

    @staticmethod
    def by_idx(items, w):
        d = defaultdict(list)
        for it in items or []:
            x = clean_gloss(it.get("word"))
            if not x or x == w:
                continue
            idx = it.get("sense_index", "") or ""
            for i in re.split(r"[,;]\s*", idx) if idx else [""]:
                if x not in d[i.strip()]:
                    d[i.strip()].append(x)
        return d

    def sort_rel(self, xs, n):
        xs = [clean_gloss(x) for x in xs if x]
        return list(dict.fromkeys(sorted(xs, key=lambda c: -self.freq.get(c.lower(), 0))))[:n]

    def non_circular_gloss(self, target, source_w, depth=0):
        """Primera definición real y sustancial de target que no vuelva en círculo a source_w;
        si solo tiene glosas breves derivativas (calidad de vehemente, acción de consternar), sigue 1 salto más."""
        fs = fold(source_w)
        fallback = None
        for e in self.entries.get(target, ()):
            for s, (k, _) in zip(e.get("senses", []), e["_cls"]):
                if k != "real":
                    continue
                g = clean_gloss(" — ".join(x.strip() for x in s.get("glosses", []) if x and x.strip()))
                if not g or len(g) < 4:
                    continue
                toks = [t.lower() for t in TOKEN.findall(g)]
                loops = any(shares_stem(source_w, t) or fold(t) == fs for t in toks)
                if loops and len(g) < 75:
                    continue
                is_stub = (len(g) < 18 and SHORT_SYN_RE.match(g)) or (len(g) <= 65 and BARE_DERIV_RE.match(g))
                if not is_stub and len(g) >= 14:
                    if len(g) > 160:
                        g = g[:160].rsplit(" ", 1)[0].rstrip(",;:") + "…"
                    if g[-1] not in ".!?…)»\"":
                        g += "."
                    return g
                if fallback is None:
                    fallback = g
        if not fallback:
            return None
        g = fallback
        if depth == 0:
            hop = self.circular_gloss(target, g, {source_w, target}, depth=1)
            if hop:
                hw, hg = hop
                hg_low = (hg[0].lower() + hg[1:]) if len(hg) > 1 and hg[0].isupper() and hg[1].islower() else hg
                hg_low = hg_low.rstrip(".")
                if fold(hw) in fold(g) or any(shares_stem(hw, t) for t in TOKEN.findall(g)):
                    g = f"{g.rstrip('.')} ({hg_low})."
                else:
                    g = f"{g.rstrip('.')} ({hw}: {hg_low})."
        if len(g) > 175:
            g = g[:175].rsplit(" ", 1)[0].rstrip(",;:") + "…"
        if g[-1] not in ".!?…)»\"":
            g += "."
        return g

    def circular_gloss(self, w, g, seen, depth=0):
        """Si la definición g de w depende de su raíz o de una palabra poco común (desdeñoso → desdén,
        insoslayable → soslayar, vituperable → vituperar, basáltico → basalto), devuelve (lema, glosa breve)."""
        if not g or " " in w or len(w) < 4 or len(g) > 125 or PAREN_EXPLAIN.search(g):
            return None
        raw_toks = TOKEN.findall(g)
        toks = [t for i, t in enumerate(raw_toks) if len(t) >= 4 and (i == 0 or t[0].islower())]
        if not toks:
            return None
        is_deriv = bool(DERIV_GLOSS_RE.match(g))
        is_short_syn = bool(SHORT_SYN_RE.match(g)) and len(g) <= 45
        # 1) Misma familia morfológica (desdeñoso → desdén, insoslayable → soslayar, menoscabo → menoscabar)
        if len(g) <= 65 or is_deriv:
            explained = len(g) > 75 and ("," in g or ";" in g) and len(re.split(r"[,;]", g, maxsplit=1)[-1]) > 35
            if not explained:
                for t in toks:
                    tl = t.lower()
                    if tl in CIRC_META:
                        continue
                    l = self.lemma_of(tl)
                    if not l or l == w or l not in self.real or l in seen or " " in l:
                        continue
                    if shares_stem(w, l) and self.fam.get(l, 0) < CIRC_COMMON_FAM:
                        tg = self.non_circular_gloss(l, w, depth=depth)
                        if tg:
                            return l, tg
        # 2) Definición breve derivativa o de 1–2 sinónimos cultos hacia una palabra poco frecuente
        if is_short_syn or (len(g) <= 65 and is_deriv and len(raw_toks) <= 8):
            lim = CIRC_SYN_FAM if is_short_syn else CIRC_RARE_FAM
            cands = []
            for t in toks:
                tl = t.lower()
                if tl in CIRC_META:
                    continue
                l = self.lemma_of(tl)
                if not l or l == w or l not in self.real or l in seen or " " in l or l in CIRC_META:
                    continue
                f = self.fam.get(l, 0)
                if f < lim:
                    cands.append((f, l))
            if cands:
                cands.sort()
                if is_short_syn or len(cands) == 1 or cands[0][0] < 200:
                    _, l = cands[0]
                    tg = self.non_circular_gloss(l, w, depth=depth)
                    if tg:
                        return l, tg
        return None

    def article(self, w, full=True, max_senses=None):
        """Ficha de una palabra con todas sus categorías gramaticales."""
        parts = []
        etym = None
        total = 0
        shown_syn, shown_ant, shown_pos, shown_circ = set(), set(), set(), set()
        max_circ = 3 if full else 2
        has_syn = False
        for e in self.entries.get(w, []):
            ss = [(s, c) for s, c in zip(e.get("senses", []), e["_cls"]) if c[0] in ("real", "pointer")]
            if w in self.real:      # «Variante de rebinar.» sin saber qué es rebinar no aporta nada
                ss = [(s, c) for s, c in ss if c[0] == "real" or (c[1][1] != w and self.first_gloss(c[1][1]))]
            if not ss:
                continue
            shown_pos.add(POS_GROUP.get(e.get("pos"), e.get("pos")))
            syn, ant = self.by_idx(e.get("synonyms"), w), self.by_idx(e.get("antonyms"), w)
            rel = self.by_idx(e.get("related"), w)
            pos = (e.get("pos_title") or e.get("pos") or "").strip()
            lines = [f"<b>{esc(w)}</b>" + (f" · <i>{esc(pos[0].lower() + pos[1:])}</i>" if pos else "")]
            for s, (k, v) in ss:
                if max_senses and total >= max_senses:
                    break
                total += 1
                lab = labels(s)
                h = f"<b>{total}.</b> "
                if lab:
                    h += "<i>(" + esc(", ".join(lab)) + ")</i> "
                if k == "pointer":
                    kind, target = v
                    tg = self.first_gloss(target)
                    h += f"{esc(kind[0].upper() + kind[1:])} de <b>{esc(target)}</b>"
                    h += f": {esc(tg)}" if tg else "."
                else:
                    gloss_txt = clean_gloss(" — ".join(g.strip() for g in s.get("glosses", []) if g and g.strip()))
                    h += esc(gloss_txt)
                    if len(shown_circ) < max_circ:
                        cg = self.circular_gloss(w, gloss_txt, shown_circ)
                        if cg:
                            shown_circ.add(cg[0])
                            h += f"<br/>&nbsp;&nbsp;→ <i>{esc(cg[0])}:</i> {esc(cg[1])}"
                if full:
                    exs = s.get("examples", [])
                    if exs and exs[0].get("text"):
                        t = clean_gloss(exs[0]["text"]).strip("«»\"“” ")
                        if len(t) > 320:
                            t = t[:320].rsplit(" ", 1)[0] + "…"
                        if t:
                            h += "<br/>&nbsp;&nbsp;<i>«" + esc(t) + "»</i>"
                            ref = short_ref(clean_gloss(exs[0].get("ref", "")))
                            if ref:
                                h += " — " + esc(ref)
                idx = s.get("sense_index", "")
                sy = self.sort_rel(syn.get(idx, []) + [x.get("word") for x in s.get("synonyms", []) or []],
                                   N_SYN if full else 5)
                an = self.sort_rel(ant.get(idx, []) + [x.get("word") for x in s.get("antonyms", []) or []],
                                   N_ANT if full else 4)
                if sy:
                    h += "<br/>&nbsp;&nbsp;<i>Sinónimos:</i> " + esc(", ".join(sy))
                    shown_syn.update(sy)
                    has_syn = True
                if an:
                    h += "<br/>&nbsp;&nbsp;<i>Antónimos:</i> " + esc(", ".join(an))
                    shown_ant.update(an)
                if full and rel.get(idx):
                    af = [x for x in self.sort_rel(rel[idx], N_AFIN + 4) if x not in sy][:N_AFIN]
                    if af:
                        h += "<br/>&nbsp;&nbsp;<i>Afines:</i> " + esc(", ".join(af))
                        shown_syn.update(af)
                lines.append(h)
            if syn.get(""):
                sy = [x for x in self.sort_rel(syn[""], N_SYN) if x not in shown_syn]
                if sy:
                    lines.append("<i>Sinónimos:</i> " + esc(", ".join(sy)))
                    shown_syn.update(sy)
                    has_syn = True
            if ant.get(""):
                an = [x for x in self.sort_rel(ant[""], N_ANT) if x not in shown_ant]
                if an:
                    lines.append("<i>Antónimos:</i> " + esc(", ".join(an)))
                    shown_ant.update(an)
            parts.append("<br/>".join(lines))
            if full:
                if not etym and e.get("etymology_texts"):
                    etym = clean_gloss(e["etymology_texts"][0])
            if max_senses and total >= max_senses:
                break
        if not parts:
            return ""
        body = "<br/><br/>".join(parts)
        if w in self.real:
            xs, xa = self.extra_relations(w, {self.lemma_of(x) or x for x in shown_syn} | shown_syn,
                                          {self.lemma_of(x) or x for x in shown_ant} | shown_ant, shown_pos, has_syn)
            xs, xa = xs[:N_XSYN if full else 5], xa[:N_XANT if full else 4]
            if xs:
                body += "<br/><i>" + ("Más sinónimos" if has_syn else "Sinónimos") + ":</i> " + esc(", ".join(xs))
            if xa:
                body += "<br/><i>" + ("Más antónimos" if shown_ant else "Antónimos") + ":</i> " + esc(", ".join(xa))
        if full:
            if etym and not etym.startswith(("Si puedes, incorpórala", "Si puedes incorporarla")):
                if len(etym) > 350:
                    etym = etym[:350].rsplit(" ", 1)[0] + "…"
                body += "<br/><br/><i>Etimología:</i> " + esc(etym)
            ex = self.expr_html("Locuciones y expresiones", self.expressions(w), N_EXPR)
            if ex:
                body += "<br/><br/>" + ex
        return body

    def sections(self, w):
        """Lemas que se muestran para una palabra: la propia si tiene un sentido general (clavo antes que
        clavar); si no, el más usado primero (casas → casa antes que «casas», anticuado y regional)."""
        others = sorted((l for l in self.resolve(w) if l != w), key=lambda l: -self.weight(l))
        if w not in self.real:
            return others
        if w in self.general:
            return [w] + others
        return sorted([w] + others, key=lambda l: (-self.weight(l), l != w))

    def path(self, w, l):
        """Camino de formas y remisiones de w a l: [w, …, l]."""
        stack, seen = [[w]], set()
        while stack:
            p = stack.pop()
            x = p[-1]
            if x == l:
                return p
            if x in seen or len(p) > 5 or (x in self.real and x != w):
                continue
            seen.add(x)
            nxt = list(self.forms.get(x, ()))
            if x in self.pointer_only:
                nxt.append(self.pointer_only[x][1])
            stack += [p + [y] for y in nxt]
        return [w, l]

    def body(self, w, full_cache, short_cache):
        """Secciones de la ficha: [(lema, html)], la más usada primero."""
        secs = self.sections(w)
        der = self.derived_parts(w, short_cache, skip=secs[:4]) if w in self.derived else []
        if not secs:
            if w in self.entries:
                a = self.article(w)
                return ([(w, a)] if a else []) + der
            if self.expr_def.get(w):                    # locución o refrán citado con definición
                return [(w, self.expr_entry(w))] + der
            if der:                                     # ineluctablemente, menoscabándolo, díjole
                return der
            ps = self.expressions(w, surface_only=True)  # «bocajarro»: solo en «a bocajarro»
            if ps and " " not in w and len(w) >= 3:
                return [(w, f"<b>{esc(w)}</b> · <i>palabra que se usa en expresiones</i><br/>"
                            + self.expr_html("Expresiones", ps, N_EXPR))]
            return []
        parts = []
        for l in secs[:4]:
            if l == w:
                if w not in full_cache:
                    full_cache[w] = self.article(w)
                if full_cache[w]:
                    parts.append((w, full_cache[w]))
                continue
            if l not in short_cache:
                short_cache[l] = self.article(l, full=False, max_senses=6)
            if not short_cache[l]:
                continue
            # subtraerá → subtraer, variante de sustraer
            p = self.path(w, l)
            mid = next((x for x in p[:-1] if x in self.pointer_only), None)
            if mid == w:
                head = f"<b>{esc(w)}</b> → <b>{esc(l)}</b> <i>({esc(self.pointer_only[w][0].lower())})</i>"
            elif mid:
                head = (f"<b>{esc(w)}</b> → <b>{esc(mid)}</b>, <i>{esc(self.pointer_only[mid][0].lower())} de</i> "
                        f"<b>{esc(l)}</b>")
            else:
                head = f"<b>{esc(w)}</b> → <b>{esc(l)}</b>"
            parts.append((l, head + "<br/>" + short_cache[l]))
        parts = der + parts if w in self.english else parts + der
        if w not in self.real:                          # tripas → «hacer de tripas corazón»
            ex = self.expr_html(f"Expresiones con «{esc(w)}»", self.expressions(w, surface_only=True),
                                N_EXPR_FORM)
            if ex:
                parts.append(("expr:" + w, ex))
        return [x for x in parts if x[1]]


def fit(body):
    """Recorta la ficha para que el registro comprimido quepa en un bloque del lector."""
    def ok(b):
        raw = b.encode("utf-8")
        return len(raw) <= MAX_BODY and len(zlib.compress(raw, 9)) <= MAX_COMP
    if ok(body):
        return body
    b = body.encode("utf-8")[:MAX_BODY].decode("utf-8", "ignore")
    while True:
        cut = b.rfind("<br/>")
        if cut <= 0:
            return b
        b = b[:cut]
        if ok(b + "<br/>…"):
            return b + "<br/>…"


def main(src, out_path):
    d = Dic(src)
    words = set(d.entries) | set(d.forms) | set(d.expr_def) | set(d.expr_by_word) | set(d.derived)
    full_cache, short_cache = {}, {}
    bodies = {}
    for i, w in enumerate(sorted(words)):
        b = d.body(w, full_cache, short_cache)
        if b:
            bodies[w] = b
        if i % 100000 == 0:
            print(f"  {i}/{len(words)}", file=sys.stderr)
    sup = os.path.join(os.path.dirname(os.path.abspath(__file__)), "suplemento.tsv")
    if os.path.exists(sup):
        extra = {}
        for line in open(sup, encoding="utf-8"):
            if line.startswith("#") or "\t" not in line:
                continue
            w, b = line.rstrip("\n").split("\t", 1)
            extra[w] = b
        for w, b in extra.items():
            key = w
            if b.startswith("="):           # «tabula rasa	=tábula rasa»
                key = b[1:]
                b = extra.get(key, "")
            if b and w not in bodies:
                bodies[w] = [(key, b)]
    print(f"fichas: {len(bodies)}", file=sys.stderr)

    groups = defaultdict(list)
    for w in bodies:
        groups[fold(w)].append(w)

    def tok(w):
        return d.freq.get(w.lower(), 0)

    order = sorted(bodies, key=lambda w: (fold(w), -tok(w), w))
    merged = 0
    with open(out_path, "w", encoding="utf-8") as out:
        for w in order:
            secs = bodies[w]
            seen = {l for l, _ in secs}
            b = "<br/><br/>".join(h for _, h in secs)
            mates = sorted((m for m in groups[fold(w)] if m != w), key=lambda m: (-tok(m), m))
            extra = []
            for m in mates:
                new = [(l, h) for l, h in bodies[m] if l not in seen]
                if new:
                    seen.update(l for l, _ in new)
                    extra.append("<br/><br/>".join(h for _, h in new))
            if extra:
                merged += 1
                b += "".join("<br/><hr/>" + x for x in extra[:4])
            b = fit(b).replace("\t", " ").replace("\n", " ")
            out.write(f"{w}\t{b}\n")
    print(f"fichas compartidas por tildes/eñe: {merged}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
