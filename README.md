# Diccionario completo de español para PocketBook (`.dic` / SDIC)

Diccionario monolingüe de español en formato nativo de **PocketBook** (`Espanol_Wikcionario_2026.dic`), diseñado para sustituir al Wikcionario de fábrica del lector.

- **2.187.542 entradas** (131.447 lemas, 5.199 remisiones resueltas, 979.627 formas flexionadas y más de 1,1 millones de derivadas y verbos con pronombres enclíticos).
- **100 % en español** (0 definiciones en inglés, 0 fichas vacías).
- **Sin definiciones circulares:** más de medio millón de entradas derivadas (*desdeñosa* → «Que manifiesta desdén», *ignominioso*, *estrepitoso*, *vituperable*, *basáltico*, *insoslayable*…) incluyen justo debajo la definición breve de la palabra raíz (con salto doble si hace falta).
- **28.615 locuciones, expresiones y refranes** indexados tanto por frase completa como en cada palabra clave.
- **Sinónimos, antónimos, palabras afines, ejemplos y etimologías** en un archivo compacto de **52,0 MB**.

## Descarga directa

Descarga el archivo listo para usar desde la última publicación en Releases:

👉 **[Descargar `Espanol_Wikcionario_2026.dic` (52,0 MB)](https://github.com/AndreaVazquez/diccionario-espanol-pocketbook/releases/latest/download/Espanol_Wikcionario_2026.dic)**

(O visita la página de [Releases](https://github.com/AndreaVazquez/diccionario-espanol-pocketbook/releases) para ver las notas de la versión.)

## Instalación en PocketBook

Funciona en lectores PocketBook (Verse, Era, InkPad, Touch Lux, etc.):

1. Conecta el PocketBook al ordenador por cable USB.
2. Copia `Espanol_Wikcionario_2026.dic` dentro de la carpeta **`system/dictionaries/`** del lector.
   > *En macOS o Linux la carpeta `system` puede aparecer oculta; en Finder pulsa `⌘ + Shift + .` para mostrar carpetas ocultas.*
3. Expulsa el dispositivo de forma segura y **reinicia** el PocketBook.
4. Al abrir un libro y pulsar sobre una palabra, toca el selector de diccionario y elige **`Español (Wikcionario 2026)`** (también puedes dejarlo por defecto en *Ajustes → Idioma → Diccionarios*).

## Qué mejora respecto al diccionario de fábrica

- **Sin definiciones inútiles de flexión:** nunca muestra «forma del femenino plural de…», «tercera persona del…», «participio de…» ni tablas rotas. Tocar *vilipendiada*, *zafios* o *menoscababa* muestra directamente la definición de *vilipendiar*, *zafio* y *menoscabar*.
- **Sin callejones circulares:** cuando una definición remite a su raíz o a un sinónimo culto (*desdeñoso* → «Que manifiesta desdén», *vituperable* → «Que puede o debe ser vituperado», *insoslayable* → «Que no se puede soslayar», *basáltico* → «Perteneciente o relativo al basalto»), muestra justo debajo la definición breve de esa raíz (siguiendo hasta dos saltos si la raíz también era derivativa, y sin saturar palabras cotidianas como *agua* o *casa*).
- **Remisiones y verbos pronominales resueltos:** «Variante / grafía / forma pronominal de X» (*remplazado* → *remplazar*, variante de *reemplazar*; *desasosegarse* → *desasosegar*) muestra directamente el significado de X.
- **Orden inteligente por uso:** cuando una palabra es lema y forma a la vez (*casas*, *tristes*, *desdén*, *clavo*), aparece primero el significado más usado.
- **Tildes y eñe:** las palabras que el buscador del lector agrupa bajo la misma clave (*más*/*mas*, *año*/*ano*) comparten ficha bien separada.
- **Páginas vacías del Wikcionario completadas al 100 %:** miles de palabras cotidianas y cultas que en el Wikcionario español se quedaron sin definición al borrarse textos antiguos (*sonreír*, *retroceder*, *casualidad*, *divorciar*, *arramplar*, *malmeter*, *cromatografía*…) llevan ahora definición completa en español, con etiquetas de uso y ejemplos.
- **Locuciones, expresiones y refranes (28.615):** cada palabra lista sus expresiones con significado (*clavo* → «dar en el clavo», *tripas* → «hacer de tripas corazón»), las palabras que solo viven en locuciones tienen ficha (*bocajarro*, *mansalva*) y cualquier locución o refrán puede consultarse completo (*a carta cabal*, *armarse la marimorena*, *a Dios rogando, y con el mazo dando*).
- **Locuciones latinas y extranjerismos cultos:** incluye más de 220 expresiones frecuentes en narrativa y ensayo (*status quo*, *ad hoc*, *de facto*, *de jure*, *deus ex machina*, *mutatis mutandis*, *tábula rasa*, *amor fati*, *faux pas*, *savoir faire*, *sotto voce*, *zeitgeist*, *schadenfreude*, *doppelgänger*, *tsundoku*…).
- **Sinónimos y antónimos enriquecidos:** combina los del Wikcionario español (por acepción) con relaciones inversas, Wikcionario inglés y WordNet español (filtrados por categoría y confirmación cruzada).
- **Derivadas y verbos con enclíticos:** cubre adverbios en `-mente` (mostrando también el adjetivo base: *abyectamente* → *abyecto*, *ineluctablemente* → *ineluctable*), verbos con pronombres pegados —incluidas formas literarias clásicas— (*menoscabándolo*, *decírselo*, *siéntate*, *díjole*, *volviose*, *hallábase*), superlativos (*guapísima*), diminutivos (*hermanita*, *pececito* → *pez*), aumentativos/despectivos (*bocaza*, *escritorzuelo*, *empleaducho*), adjetivos en `-nte` (*deprimente* → *deprimir*) y prefijos productivos (*autosabotaje*, *sobrecompensar*).

## Ejemplos reales de consulta

```text
desdeñosa → desdeñoso
desdeñoso · adjetivo
1. Que manifiesta desdén.
  → desdén: Frialdad u hostilidad en el trato que reflejan la poca estima que se tiene por alguien.
Sinónimos: displicente
```

```text
vilipendiada → vilipendiar
vilipendiar · verbo transitivo
1. Tratar con vilipendio a una persona o despreciar algo.
  Sinónimos: menospreciar, denigrar, agraviar, denostar, infamar
Más sinónimos: blasfemar, injuriar, satanizar
```

```text
abyectamente · adverbio
1. De manera abyecta, vil o despreciable.

abyectamente → abyecto (adverbio: de manera abyecta)
abyecto · adjetivo
1. Digno de desprecio.
  Sinónimos: despreciable, vil, sórdido, ruin
```

```text
remplazado → remplazar, variante de reemplazar
reemplazar · verbo transitivo
1. Poner una cosa o persona en lugar de otra.
  Sinónimos: sustituir
```

```text
armarse la marimorena · locución verbal
1. Armarse un gran alboroto, escándalo o riña.
```

## Regenerar o consultar desde el código fuente

No hace falta ninguna dependencia externa más allá de **Python 3** (solo biblioteca estándar) y `curl`/`unzip`:

```sh
# Descargar fuentes (~500 MB) y regenerar Espanol_Wikcionario_2026.dic (~10-15 min)
./make_dic.sh

# Consultar palabras directamente en el archivo .dic
python3 sdic.py find Espanol_Wikcionario_2026.dic vilipendiada sonreír "a carta cabal" zeitgeist

# Volcar el diccionario a TSV
python3 sdic.py dump Espanol_Wikcionario_2026.dic salida.tsv
```

### Estructura del repositorio

- `build_dic.py` — Generador completo del diccionario a partir de las fuentes abiertas y los TSV locales.
- `sdic.py` — Lector y escritor nativo del formato binario SDIC de PocketBook (bloques zlib ≤ 4 KB e índice disperso UTF-16).
- `make_dic.sh` — Descarga las fuentes y compila `Espanol_Wikcionario_2026.dic`.
- `lang_es_v2/` — Metadatos, tabla de plegado (`collates.txt`), morfemas y teclado para el formato SDIC.
- `definiciones_es.tsv` — 56.675 definiciones en español para palabras, locuciones y refranes sin definición en el Wikcionario español.
- `definiciones_vacias_es.tsv` — 1.907 definiciones para páginas vacías del Wikcionario español sin entrada inglesa.
- `refranes_es.tsv` — 388 explicaciones de refranes citados sin significado en el Wikcionario.
- `suplemento.tsv` — 164 fichas y variantes de locuciones latinas y extranjerismos cultos.

## Fuentes y licencia

- **Datos del diccionario (`*.tsv`, `lang_es_v2/`, `.dic`):** licencia **[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)**, a partir de:
  - [Wikcionario](https://es.wiktionary.org/) en español e inglés vía [kaikki.org](https://kaikki.org/) (CC BY-SA 4.0).
  - WordNet español del [MCR / omw-data](https://github.com/omwn/omw-data) (CC BY 3.0).
  - [WordNet 3.0](https://wordnet.princeton.edu/) de la Universidad de Princeton.
  - Listas de frecuencia de [FrequencyWords](https://github.com/hermitdave/FrequencyWords) (CC BY-SA 4.0).
- **Código (`build_dic.py`, `sdic.py`, `make_dic.sh`):** licencia **MIT** (ver [LICENSE](LICENSE)).
