#!/usr/bin/env python3
"""Comprueba la wiki y las frecuencias y prepara en `_site/` lo que leen la app y la web.

    python3 herramientas/publicar.py

Si algo está mal, dice el fichero y la línea, y no se publica nada. Lo que genera:
  wiki/indice.json      grupos y artículos, en orden (sale de la cabecera de cada .md)
  wiki/es/<id>.md       el artículo sin cabecera, con las imágenes como `wiki/img/<nombre>.webp`
  wiki/img/             las imágenes en WebP y la miniatura de cada artículo (su primera imagen)
  frecuencias.md/.json  las frecuencias, tal cual y ya leídas
"""
import json
import os
import re
import shutil
import sys
import unicodedata
from pathlib import Path

import yaml
from PIL import Image, ImageOps

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "_site"
ICONOS = {"cell_tower", "share", "category", "signal_cellular_alt", "handshake", "map", "5g", "tune", "mobile",
          "device_hub", "menu_book"}
CAMPOS = {"titulo", "resumen", "grupo", "orden", "icono", "titulo_en", "resumen_en", "grupo_en"}
OPERADORES = {"movistar": "7", "vodafone": "1", "orange": "3", "digi": "22"}
LADO_MAX = 1600
IMAGEN = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
errores = []


def error(fichero, linea, texto):
    ruta = fichero.relative_to(RAIZ)
    errores.append(f"{ruta}, línea {linea}: {texto}")
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::error file={ruta},line={linea}::{texto}")


def celdas(linea):
    return [c.strip() for c in linea.strip().strip("|").split("|")]


# --- Wiki ---

def leer_articulo(fichero):
    """(cabecera, cuerpo, línea en la que empieza el cuerpo), o None si la cabecera no se puede leer."""
    texto = fichero.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    partes = re.match(r"---\n(.*?)\n---[ \t]*\n", texto, re.S)
    if not partes:
        error(fichero, 1, "falta la cabecera entre dos líneas ---")
        return None
    try:
        cab = yaml.safe_load(partes[1])
    except yaml.YAMLError as e:
        marca = getattr(e, "problem_mark", None)
        error(fichero, marca.line + 2 if marca else 1, "la cabecera está mal escrita. Pon los textos entre comillas")
        return None
    if not isinstance(cab, dict):
        error(fichero, 1, "la cabecera está vacía o mal escrita")
        return None
    for campo in ("titulo", "resumen", "grupo"):
        if not isinstance(cab.get(campo), str) or not cab[campo].strip():
            error(fichero, 1, f"falta «{campo}» en la cabecera")
    if type(cab.get("orden")) is not int:
        error(fichero, 1, "falta «orden» en la cabecera, o no es un número")
    for campo in cab.keys() - CAMPOS:
        error(fichero, 1, f"«{campo}» no existe. Los campos son: {', '.join(sorted(CAMPOS))}")
    if str(cab.get("icono", "menu_book")) not in ICONOS:
        error(fichero, 1, f"el icono «{cab['icono']}» no existe. Valen: {', '.join(sorted(ICONOS))}")
    return cab, texto[partes.end():], texto[:partes.end()].count("\n") + 1


def comprobar_cuerpo(fichero, cuerpo, primera):
    if not cuerpo.strip():
        error(fichero, primera, "el artículo está vacío")
    en_codigo, columnas = False, None
    for n, linea in enumerate(cuerpo.split("\n"), primera):
        if linea.lstrip().startswith("```"):
            en_codigo = not en_codigo
            continue
        if en_codigo:
            continue
        if linea.startswith("|"):
            ancho = len(celdas(linea))
            if columnas is None:
                columnas = ancho
            elif ancho != columnas:
                error(fichero, n, f"esta fila de la tabla tiene {ancho} columnas y la primera, {columnas}")
        else:
            columnas = None
        limpia = re.sub(r"`[^`]*`", "", linea)
        if re.search(r"</?[a-zA-Z][^>]*>", re.sub(r"<https?://[^>]*>", "", limpia)):
            error(fichero, n, "no se puede usar HTML, solo Markdown")
        if re.match(r"# ", limpia):
            error(fichero, n, "el título va en la cabecera. Para un apartado, usa ##")
        if limpia.count("![") != len(IMAGEN.findall(limpia)):
            error(fichero, n, "imagen mal escrita. Así: ![Qué se ve](img/foto.jpg)")
        for descripcion, ruta in IMAGEN.findall(limpia):
            if not re.fullmatch(r"img/[a-z0-9-]+\.(webp|png|jpg|jpeg)", ruta):
                error(fichero, n, f"«{ruta}»: la imagen tiene que estar en wiki/img, en jpg, png o webp, y con el "
                                  "nombre en minúsculas y con guiones, sin espacios ni tildes")
            elif not (RAIZ / "wiki" / ruta).is_file():
                error(fichero, n, f"no existe la imagen wiki/{ruta}")
            if not descripcion.strip():
                error(fichero, n, "falta describir la imagen entre los corchetes")
    if en_codigo:
        error(fichero, primera, "hay un bloque de código (```) sin cerrar")


def leer_wiki():
    articulos, ordenes, ingles = [], {}, {}
    for fichero in sorted((RAIZ / "wiki").glob("*.md")):
        if not re.fullmatch(r"[a-z0-9-]+", fichero.stem):
            error(fichero, 1, "el nombre del fichero va en minúsculas y con guiones, sin espacios ni tildes")
        leido = leer_articulo(fichero)
        if not leido:
            continue
        cab, cuerpo, primera = leido
        comprobar_cuerpo(fichero, cuerpo, primera)
        orden = cab.get("orden")
        if type(orden) is int:
            if orden in ordenes:
                error(fichero, 1, f"el orden {orden} ya lo tiene {ordenes[orden]}")
            ordenes[orden] = fichero.name
        if cab.get("grupo_en"):
            ingles[cab.get("grupo")] = cab["grupo_en"]
        articulos.append((orden, fichero.stem, cab, cuerpo.strip() + "\n"))
    if not articulos:
        error(RAIZ / "wiki", 1, "no hay ningún artículo")
    return articulos, ingles


def comprobar_imagenes():
    por_nombre = {}
    for img in sorted((RAIZ / "wiki" / "img").iterdir()):
        if img.name.startswith("."):
            continue
        try:
            with Image.open(img) as im:
                im.load()
        except Exception:
            error(img, 1, "no es una imagen que se pueda abrir")
        if img.stem in por_nombre:
            error(img, 1, f"se llama igual que {por_nombre[img.stem]}. Cambia uno de los dos nombres")
        por_nombre[img.stem] = img.name


def escribir_wiki(articulos, ingles):
    (SALIDA / "wiki/es").mkdir(parents=True)
    (SALIDA / "wiki/img").mkdir()
    grupos = {}
    for _, id_, cab, cuerpo in sorted(articulos, key=lambda a: a[0]):
        entrada = {
            "id": id_,
            "titulo": {"es": cab["titulo"], "en": cab.get("titulo_en") or cab["titulo"]},
            "resumen": {"es": cab["resumen"], "en": cab.get("resumen_en") or cab["resumen"]},
            "idiomas": ["es"],
            "icono": str(cab.get("icono", "menu_book")),
        }
        usadas = [Path(r) for _, r in IMAGEN.findall(cuerpo)]
        for ruta in usadas:
            with Image.open(RAIZ / "wiki" / ruta) as im:
                im = ImageOps.exif_transpose(im)
                im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
                grande = im.copy()
                grande.thumbnail((LADO_MAX, LADO_MAX))
                grande.save(SALIDA / f"wiki/img/{ruta.stem}.webp", quality=82, method=6)
                if ruta == usadas[0]:
                    mini = f"wiki/img/{id_}-mini.webp"
                    ImageOps.fit(im, (112, 112)).save(SALIDA / mini, quality=80, method=6)
                    entrada["miniatura"] = mini
        cuerpo = IMAGEN.sub(lambda m: f"![{m[1]}](wiki/img/{Path(m[2]).stem}.webp)", cuerpo)
        (SALIDA / f"wiki/es/{id_}.md").write_text(cuerpo, encoding="utf-8")
        nombre = cab["grupo"]
        grupo = grupos.setdefault(nombre, {"titulo": {"es": nombre, "en": ingles.get(nombre, nombre)}, "articulos": []})
        grupo["articulos"].append(entrada)
    escribir_json("wiki/indice.json", {"grupos": list(grupos.values())})


def escribir_json(ruta, datos):
    (SALIDA / ruta).write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# --- Frecuencias (las mismas reglas que el lector de la web) ---

def plano(texto):
    sin = unicodedata.normalize("NFD", texto)
    return "".join(c for c in sin if not unicodedata.combining(c)).lower().strip()


def rango(texto):
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*[–—-]\s*(\d+(?:[.,]\d+)?)", texto.strip())
    if not m:
        return None
    a, b = (float(x.replace(",", ".")) for x in m.groups())
    return [a, b] if a < b else None


def leer_frecuencias():
    fichero = RAIZ / "frecuencias.md"
    texto = fichero.read_text(encoding="utf-8-sig")
    texto = re.sub(r"<!--.*?(?:-->|\Z)", lambda m: re.sub(r"[^\n]", "", m[0]), texto, flags=re.S)
    actualizado, bandas, actual = None, [], None
    for n, linea in enumerate(texto.splitlines(), 1):
        linea = linea.strip()
        if linea.startswith("## "):
            actual = {"titulo": linea[3:].strip(), "linea": n, "props": {}, "cabecera": None, "filas": []}
            bandas.append(actual)
        elif actual is None:
            if m := re.match(r"actualizado\s*:\s*(.*)$", linea, re.I):
                if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", m[1].strip()):
                    actualizado = m[1].strip()
                else:
                    error(fichero, n, "«Actualizado» va como año y mes: 2026-12")
                    actualizado = ""
        elif linea.startswith("|"):
            c = celdas(linea)
            if all(re.fullmatch(r":?-+:?", x) for x in c):
                continue
            if actual["cabecera"] is None:
                actual["cabecera"] = [plano(x) for x in c]
            elif len(c) != len(actual["cabecera"]):
                error(fichero, n, "esta fila no tiene las mismas columnas que la cabecera de la tabla")
            else:
                actual["filas"].append((n, dict(zip(actual["cabecera"], c))))
        elif m := re.match(r"[-*]\s+([^:]+?)\s*:\s*(.*)$", linea):
            actual["props"][plano(m[1])] = (m[2].strip(), n)
    if actualizado is None:
        error(fichero, 1, "falta la línea «Actualizado: AAAA-MM» antes de la primera banda")
    if not bandas:
        error(fichero, 1, "no hay ninguna banda")
    leidas, vistos = [], set()
    for b in bandas:
        id_ = re.sub(r"[^a-z0-9]", "", plano(b["titulo"]))
        if not id_ or id_ in vistos:
            error(fichero, b["linea"], f"el título «{b['titulo']}» está vacío o repetido")
        vistos.add(id_)
        leidas.append(leer_banda(fichero, b, id_))
    return {"actualizado": actualizado, "bandas": leidas}


def leer_banda(fichero, b, id_):
    def mal(n, texto):
        error(fichero, n, f"banda {b['titulo']}: {texto}")

    def prop(nombre):
        valor, n = b["props"].get(plano(nombre), ("", b["linea"]))
        if not valor:
            mal(n, f"falta «{nombre}»")
        return valor, n

    frecuencia = prop("Frecuencia")[0]
    valor, n = prop("Dúplex")
    duplex = plano(valor)
    if duplex not in ("fdd", "tdd"):
        if valor:
            mal(n, "«Dúplex» tiene que ser FDD o TDD")
        return None
    # columna de la tabla -> propiedad con el rango entero de la banda
    sentidos = {"subida": "Subida", "bajada": "Bajada"} if duplex == "fdd" else {"frecuencias": "Banda"}
    limites = {}
    for col, nombre in sentidos.items():
        valor, n = prop(nombre)
        limites[col] = rango(valor)
        if valor and not limites[col]:
            mal(n, f"«{valor}» no es un rango. Así: 703–733, de menor a mayor")
    faltan = [c for c in ("titular", *sentidos) if c not in (b["cabecera"] or [])]
    if faltan:
        mal(b["linea"], f"a la tabla le faltan estas columnas: {', '.join(faltan)}")
        return None
    bloques, ultimo = [], dict.fromkeys(sentidos, 0.0)
    for n, fila in b["filas"]:
        titular = fila["titular"]
        if not titular:
            mal(n, "falta el titular")
        bloque = {"titular": titular, "operador": OPERADORES.get(plano(titular)), "plmn": fila.get("plmn") or None}
        for col in sentidos:
            r = rango(fila[col])
            if not r:
                mal(n, f"«{fila[col]}» no es un rango. Así: 703–713, de menor a mayor")
                continue
            if limites[col] and (r[0] < limites[col][0] or r[1] > limites[col][1]):
                mal(n, f"{fila[col]} se sale de la banda")
            if r[0] < ultimo[col]:
                mal(n, f"{fila[col]} pisa la fila anterior o va antes que ella")
            ultimo[col] = max(ultimo[col], r[1])
            bloque[col] = r
        if duplex == "fdd" and "subida" in bloque and "bajada" in bloque:
            anchos = [round(bloque[c][1] - bloque[c][0], 1) for c in sentidos]
            if anchos[0] != anchos[1]:
                mal(n, f"{titular} tiene {anchos[0]:g} MHz de subida y {anchos[1]:g} de bajada")
        bloques.append(bloque)
    extra = {c: b["props"][c][0] for c in ("hueco", "nota", "note") if b["props"].get(c, ("",))[0]}
    return {"id": id_, "titulo": b["titulo"], "frecuencia": frecuencia, "duplex": duplex, **limites, **extra,
            "bloques": bloques}


def main():
    articulos, ingles = leer_wiki()
    comprobar_imagenes()
    frecuencias = leer_frecuencias()
    if errores:
        print("No se publica. Hay que arreglar:\n", file=sys.stderr)
        print("\n".join(f"  - {e}" for e in errores), file=sys.stderr)
        return 1
    shutil.rmtree(SALIDA, ignore_errors=True)
    SALIDA.mkdir()
    escribir_wiki(articulos, ingles)
    shutil.copy(RAIZ / "frecuencias.md", SALIDA)
    escribir_json("frecuencias.json", frecuencias)
    print(f"Todo bien: {len(articulos)} artículos y {len(frecuencias['bandas'])} bandas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
