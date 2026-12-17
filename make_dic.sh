#!/bin/sh
# Descarga las fuentes y genera Espanol_Wikcionario_2026.dic para PocketBook.
# Uso: make_dic.sh [carpeta_de_trabajo]   (por defecto ./fuentes; hacen falta unos 2 GB y 6 GB de memoria)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
W=${1:-"$HERE/fuentes"}
mkdir -p "$W"
cd "$W"
get() { [ -s "$2" ] || curl -fsSL -o "$2" "$1"; }
get https://kaikki.org/eswiktionary/raw-wiktextract-data.jsonl.gz eswikt.jsonl.gz
get https://kaikki.org/dictionary/Spanish/kaikki.org-dictionary-Spanish.jsonl.gz enwikt-es.jsonl.gz
get https://raw.githubusercontent.com/omwn/omw-data/main/wns/mcr/wn-data-spa.tab wn-data-spa.tab
get https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/es/es_full.txt es_full.txt
if [ ! -d wordnet ]; then
  get https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip wordnet.zip
  unzip -q wordnet.zip
fi
python3 "$HERE/build_dic.py" "$W" "$W/diccionario.tsv"
python3 "$HERE/sdic.py" write "$W/diccionario.tsv" "$HERE/Espanol_Wikcionario_2026.dic" "$HERE/lang_es_v2"
python3 "$HERE/sdic.py" find "$HERE/Espanol_Wikcionario_2026.dic" vilipendiada zafios desdén ineluctablemente menoscabándolo díjole | head -60
