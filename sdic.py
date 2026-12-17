#!/usr/bin/env python3
"""Lectura y escritura de diccionarios de PocketBook (.dic, formato SDIC).

Estructura del archivo:
  0x00  «SDIC», versión 0x0101, número de entradas, 0xfffc
  0x20  posiciones de las secciones: metadatos, plegado (collates), morfemas, teclado
  0x38  posición del índice disperso y del primer bloque
  0x40  nombre (64 bytes)
  secciones: u32 longitud + datos (los morfemas, el teclado y el índice van comprimidos con zlib)
  bloques: zlib de registros «u16 longitud, palabra\\0, « » + cuerpo + « \\n»\\0», terminados en \\0\\0;
           cada bloque comprimido ocupa como mucho 4096 bytes y lleva como mucho 100 registros.
El lector busca plegando la palabra con la tabla de collates y compara con la primera palabra de cada bloque.

Uso:
  sdic.py write entrada.tsv salida.dic carpeta_lang     (palabra<TAB>cuerpo HTML; carpeta con metadata.json,
                                                          collates.txt, morphems.txt y keyboard.txt)
  sdic.py dump entrada.dic salida.tsv
  sdic.py find entrada.dic palabra…
"""
import json
import struct
import sys
import zlib

MAX_COMP = 4096
MAX_RECS = 100
MAX_RAW = 0xFFFC


# ---------- plegado ----------

def load_collates(path):
    """collates.txt → {carácter: sustituto} ('' para los que se ignoran)."""
    table = {}
    for line in open(path, encoding="utf-8").read().split("\n"):
        if not line or "=" not in line[1:]:
            continue
        chars, to = line[: line.rindex("=")], line[line.rindex("=") + 1:]
        for c in chars:
            table[c] = to
    return table


def fold_key(word, table):
    return "".join(table.get(c, c) for c in word)


def sort_key(word, table):
    # el lector compara cadenas UTF-16
    return fold_key(word, table).encode("utf-16-be")


def collates_section(table):
    out = bytearray()
    for c in sorted(table, key=lambda ch: ch.encode("utf-16-be")):
        if len(c.encode("utf-16-le")) != 2:
            continue
        to = table[c]
        out += c.encode("utf-16-le") + (to.encode("utf-16-le") if to else b"\0\0")
    return bytes(out)


def morphems_section(text, table):
    out = bytearray()
    for line in text.split("\n"):
        line = fold_key(line.strip(), table)
        if not line:
            continue
        out += line.encode("utf-16-le") + b"\0\0"
    return bytes(out + b"\0\0")


# ---------- escritura ----------

def record(word, body):
    rec = word.encode("utf-8") + b"\0" + (" " + body + " \n").encode("utf-8") + b"\0"
    if len(rec) + 2 > MAX_RAW:
        raise ValueError(f"entrada demasiado larga: {word}")
    return struct.pack("<H", len(rec) + 2) + rec


def make_blocks(entries):
    """Agrupa los registros en bloques que, comprimidos, no pasen de 4096 bytes."""
    blocks = []
    i, n = 0, len(entries)
    while i < n:
        c = zlib.compressobj(9)
        out = bytearray()
        raw_len = 0
        best = None
        j = i
        while j < n and j - i < MAX_RECS:
            r = record(*entries[j])
            if raw_len + len(r) + 2 > MAX_RAW - 2:
                break
            t = c.copy()
            tail = t.compress(r + b"\0\0") + t.flush()
            if len(out) + len(tail) > MAX_COMP:
                break
            best = bytes(out) + tail
            out += c.compress(r)
            raw_len += len(r)
            j += 1
        if best is None:
            raise ValueError(f"la entrada «{entries[i][0]}» no cabe en un bloque")
        blocks.append((entries[i][0], best))
        i = j
    return blocks


def write(entries, out_path, lang_dir):
    import os
    meta = json.load(open(os.path.join(lang_dir, "metadata.json"), encoding="utf-8"))
    table = load_collates(os.path.join(lang_dir, "collates.txt"))
    morph = open(os.path.join(lang_dir, "morphems.txt"), encoding="utf-8").read()
    keyboard = open(os.path.join(lang_dir, "keyboard.txt"), encoding="utf-8").read()

    entries = sorted(entries, key=lambda e: sort_key(e[0], table))
    blocks = make_blocks(entries)

    full_meta = {"version": 0, "specialProject": 0, "name": meta.get("name", ""),
                 "localeFrom": meta.get("localeFrom", ""), "localeTo": meta.get("localeTo", ""),
                 "description": meta.get("description", ""), "category": meta.get("category", ""),
                 "provider": meta.get("provider", ""), "set": meta.get("set", "")}
    meta_b = json.dumps(full_meta, ensure_ascii=False, indent=2).encode("utf-8")
    coll_b = collates_section(table)
    morph_raw = morphems_section(morph, table)
    kb_raw = keyboard.rstrip("\n").encode("utf-8")
    sparse = bytearray()
    for w, comp in blocks:
        sparse += struct.pack("<H", len(comp)) + w.encode("utf-8") + b"\0"
    sparse += b"\0\0"

    out = bytearray(0x80)
    pos = {}
    pos["meta"] = len(out); out += struct.pack("<I", len(meta_b)) + meta_b
    pos["coll"] = len(out); out += struct.pack("<I", len(coll_b)) + coll_b
    pos["morph"] = len(out); out += struct.pack("<I", len(morph_raw)) + zlib.compress(morph_raw, 9)
    pos["kb"] = len(out); out += struct.pack("<I", len(kb_raw)) + zlib.compress(kb_raw, 9)
    pos["sparse"] = len(out); out += struct.pack("<I", len(sparse)) + zlib.compress(bytes(sparse), 9)
    pos["first"] = len(out)
    for _, comp in blocks:
        out += comp

    struct.pack_into("<4sIII", out, 0, b"SDIC", 0x0101, len(entries), 0xFFFC)
    struct.pack_into("<4I", out, 0x20, pos["meta"], pos["coll"], pos["morph"], pos["kb"])
    struct.pack_into("<II", out, 0x38, pos["sparse"], pos["first"])
    name = meta.get("name", "").encode("utf-8")[:63]
    out[0x40:0x40 + len(name)] = name
    with open(out_path, "wb") as f:
        f.write(out)
    return len(entries), len(blocks)


# ---------- lectura ----------

class Reader:
    def __init__(self, path):
        self.data = data = open(path, "rb").read()
        assert data[:4] == b"SDIC", "no es un diccionario de PocketBook"
        self.count, = struct.unpack_from("<I", data, 8)
        coll_off, = struct.unpack_from("<I", data, 0x24)
        n, = struct.unpack_from("<I", data, coll_off)
        raw = data[coll_off + 4: coll_off + 4 + n]
        self.table = {}
        for i in range(0, n, 4):
            a = raw[i:i + 2].decode("utf-16-le")
            b = raw[i + 2:i + 4]
            self.table[a] = "" if b == b"\0\0" else b.decode("utf-16-le")
        sparse_off, first = struct.unpack_from("<II", data, 0x38)
        sparse = zlib.decompress(data[sparse_off + 4:first])
        self.index, p, o = [], 0, first
        while p + 2 <= len(sparse):
            bs, = struct.unpack_from("<H", sparse, p)
            if bs == 0:
                break
            e = sparse.index(b"\0", p + 2)
            self.index.append((o, bs, sparse[p + 2:e].decode("utf-8")))
            o += bs
            p = e + 1
        assert o == len(data), "los bloques no cuadran con el tamaño del archivo"
        self.keys = [sort_key(w, self.table) for _, _, w in self.index]

    def block(self, i):
        o, bs, _ = self.index[i]
        raw = zlib.decompress(self.data[o:o + bs])
        q, out = 0, []
        while q + 2 <= len(raw):
            n, = struct.unpack_from("<H", raw, q)
            if n == 0:
                break
            w, body = raw[q + 2:q + n].split(b"\0", 1)
            out.append((w.decode("utf-8"), body.rstrip(b"\0").decode("utf-8")[1:-2]))
            q += n
        return out

    def __iter__(self):
        for i in range(len(self.index)):
            yield from self.block(i)

    def find(self, word):
        import bisect
        k = sort_key(word, self.table)
        i = max(0, bisect.bisect_right(self.keys, k) - 1)
        hits = []
        for j in (i - 1, i, i + 1):
            if 0 <= j < len(self.index):
                hits += [(w, b) for w, b in self.block(j) if sort_key(w, self.table) == k]
        exact = [h for h in hits if h[0] == word]
        return exact or hits


def main():
    cmd = sys.argv[1]
    if cmd == "write":
        entries = []
        for line in open(sys.argv[2], encoding="utf-8"):
            w, b = line.rstrip("\n").split("\t", 1)
            entries.append((w, b))
        n, nb = write(entries, sys.argv[3], sys.argv[4])
        print(f"{n} entradas en {nb} bloques → {sys.argv[3]}")
    elif cmd == "dump":
        with open(sys.argv[3], "w", encoding="utf-8") as out:
            for w, b in Reader(sys.argv[2]):
                out.write(f"{w}\t{b}\n")
    elif cmd == "find":
        r = Reader(sys.argv[2])
        for w in sys.argv[3:]:
            for hw, b in r.find(w)[:1] or [(None, None)]:
                print(f"== {w} → {hw}\n{b}\n")


if __name__ == "__main__":
    main()
