#!/usr/bin/env python3
"""Comprueba la wiki y las frecuencias y prepara en `_site/` lo que leen la app y la web.

    python3 herramientas/publicar.py

Si algo está mal, dice el fichero y la línea, y no se publica nada. Lo que genera:
  wiki/indice.json      grupos y artículos, en orden (sale de la cabecera de cada .md)
  wiki/es/<id>.md       el artículo sin cabecera, con las imágenes como `wiki/img/<nombre>.webp`
  wiki/img/             las imágenes en WebP y la miniatura de cada artículo (su primera imagen)
  frecuencias.md/.json  las frecuencias, tal cual y ya leídas
  app/v1.json           todo lo anterior en un fichero, con los artículos ya leídos: lo que descarga la app

La app se salta los campos y los tipos de bloque que no conoce, así que se pueden añadir. Un cambio que rompa lo que
ya hay va en `app/v2.json`, y `v1.json` se sigue publicando para las versiones instaladas.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import yaml
from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode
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
    for campo in ("resumen", "resumen_en"):
        if str(cab.get(campo) or "").rstrip().endswith("."):
            error(fichero, 1, f"«{campo}» va sin punto final, como los demás de la lista")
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


class NoAdmitido(Exception):
    def __init__(self, nodo, texto):
        super().__init__(texto)
        self.nodo = nodo


def leer_bloques(fichero, cuerpo, primera):
    """El artículo como lista de bloques para la app; lo que no se admite es un error con su línea."""
    raiz = SyntaxTreeNode(MarkdownIt("commonmark").enable("table").parse(cuerpo))
    salida = bloques = []
    for nodo in raiz.children:
        try:
            if nodo.type == "hr":
                if bloques is not salida:
                    raise NoAdmitido(nodo, "solo puede haber una línea ---, la de los créditos")
                bloques = []
                salida.append({"tipo": "creditos", "bloques": bloques})
            else:
                bloques.append(leer_bloque(nodo))
        except NoAdmitido as e:
            # Lo de dentro de una frase no tiene línea propia: se da la del bloque que lo contiene.
            con_linea = e.nodo
            while con_linea.map is None and con_linea.parent is not None and not con_linea.parent.is_root:
                con_linea = con_linea.parent
            error(fichero, primera + (con_linea.map or nodo.map)[0], str(e))
    return salida


def leer_bloque(nodo):
    tipo = nodo.type
    if tipo == "paragraph":
        dentro = nodo.children[0].children
        if len(dentro) == 1 and dentro[0].type == "image":
            return {"tipo": "imagen", "nombre": Path(dentro[0].attrs["src"]).stem, "descripcion": dentro[0].content}
        return {"tipo": "parrafo", "texto": leer_texto(nodo)}
    if tipo == "heading":
        nivel = int(nodo.tag[1])
        if nivel not in (2, 3):
            raise NoAdmitido(nodo, "los apartados van con ## o ###")
        return {"tipo": "titulo", "nivel": nivel, "texto": leer_texto(nodo)}
    if tipo in ("bullet_list", "ordered_list"):
        return {
            "tipo": "lista",
            "ordenada": tipo == "ordered_list",
            "inicio": int(nodo.attrs.get("start", 1)),
            "elementos": [[leer_bloque(b) for b in elemento.children] for elemento in nodo.children],
        }
    if tipo == "table":
        filas = [[leer_texto(celda) for celda in fila.children] for parte in nodo.children for fila in parte.children]
        return {"tipo": "tabla", "cabecera": filas[0], "filas": filas[1:]}
    if tipo in ("fence", "code_block"):
        return {"tipo": "codigo", "contenido": nodo.content.rstrip("\n")}
    if tipo == "blockquote":
        return {"tipo": "nota", "bloques": [leer_bloque(b) for b in nodo.children]}
    raise NoAdmitido(nodo, "esto no se puede usar en un artículo")


def leer_texto(nodo):
    """Los tramos de un texto: `t` y, si toca, `negrita`, `cursiva`, `codigo` y `url`."""
    tramos = []

    def poner(texto, formato):
        if not texto:
            return
        if tramos and {k: v for k, v in tramos[-1].items() if k != "t"} == formato:
            tramos[-1]["t"] += texto
        else:
            tramos.append({"t": texto, **formato})

    def recorrer(hijos, formato):
        for hijo in hijos:
            if hijo.type == "text":
                poner(hijo.content, formato)
            elif hijo.type == "softbreak":
                poner(" ", formato)
            elif hijo.type == "hardbreak":
                poner("\n", formato)
            elif hijo.type == "code_inline":
                poner(hijo.content, {**formato, "codigo": True})
            elif hijo.type == "strong":
                recorrer(hijo.children, {**formato, "negrita": True})
            elif hijo.type == "em":
                recorrer(hijo.children, {**formato, "cursiva": True})
            elif hijo.type == "link":
                if not hijo.attrs["href"].startswith("https://"):
                    raise NoAdmitido(hijo, f"el enlace «{hijo.attrs['href']}» tiene que empezar por https://")
                recorrer(hijo.children, {**formato, "url": hijo.attrs["href"]})
            elif hijo.type == "image":
                raise NoAdmitido(hijo, "la imagen va sola, en su propia línea y con una línea en blanco antes y después")
            else:
                raise NoAdmitido(hijo, "esto no se puede usar en un artículo")

    for linea in nodo.children:
        recorrer(linea.children, {})
    return tramos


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
        bloques = leer_bloques(fichero, cuerpo, primera)
        articulos.append((orden, fichero.stem, cab, cuerpo.strip() + "\n", bloques))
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


def guardar_imagen(im, nombre, calidad, imagenes):
    """Guarda [im] en WebP y apunta en [imagenes] su medida y su hash, para que la app sepa si ha cambiado."""
    destino = SALIDA / f"wiki/img/{nombre}.webp"
    im.save(destino, quality=calidad, method=6)
    imagenes[nombre] = {"hash": hashlib.sha256(destino.read_bytes()).hexdigest()[:8], "ancho": im.width, "alto": im.height}


def escribir_wiki(articulos, ingles):
    """Escribe la wiki y devuelve sus grupos y sus imágenes, como van en `app/v1.json`."""
    (SALIDA / "wiki/es").mkdir(parents=True)
    (SALIDA / "wiki/img").mkdir()
    grupos, de_la_app, imagenes = {}, {}, {}
    for _, id_, cab, cuerpo, bloques in sorted(articulos, key=lambda a: a[0]):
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
                # Fondo blanco si es transparente: una leyenda en negro no se leería con el tema oscuro.
                im = im.convert("RGBA")
                im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")
                grande = im.copy()
                grande.thumbnail((LADO_MAX, LADO_MAX))
                guardar_imagen(grande, ruta.stem, 82, imagenes)
                if ruta == usadas[0]:
                    guardar_imagen(ImageOps.fit(im, (112, 112)), f"{id_}-mini", 80, imagenes)
                    entrada["miniatura"] = f"wiki/img/{id_}-mini.webp"
        cuerpo = IMAGEN.sub(lambda m: f"![{m[1]}](wiki/img/{Path(m[2]).stem}.webp)", cuerpo)
        (SALIDA / f"wiki/es/{id_}.md").write_text(cuerpo, encoding="utf-8")
        nombre = cab["grupo"]
        grupo = grupos.setdefault(nombre, {"titulo": {"es": nombre, "en": ingles.get(nombre, nombre)}, "articulos": []})
        grupo["articulos"].append(entrada)
        de_la_app.setdefault(nombre, {"grupo": nombre, "articulos": []})["articulos"].append({
            "id": id_,
            "titulo": cab["titulo"],
            "resumen": cab["resumen"],
            "icono": entrada["icono"],
            "miniatura": f"{id_}-mini" if usadas else None,
            "bloques": bloques,
        })
    escribir_json("wiki/indice.json", {"grupos": list(grupos.values())})
    return list(de_la_app.values()), imagenes


def fecha_del_contenido():
    """La del último commit, en UTC: publicar otra vez lo mismo da el mismo fichero."""
    cruda = subprocess.run(["git", "log", "-1", "--format=%cI"], cwd=RAIZ, capture_output=True, text=True, check=True)
    fecha = datetime.fromisoformat(cruda.stdout.strip()).astimezone(timezone.utc)
    return fecha.strftime("%Y-%m-%dT%H:%M:%SZ")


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
    wiki, imagenes = escribir_wiki(articulos, ingles)
    shutil.copy(RAIZ / "frecuencias.md", SALIDA)
    escribir_json("frecuencias.json", frecuencias)
    (SALIDA / "app").mkdir()
    escribir_json("app/v1.json", {"fecha": fecha_del_contenido(), "wiki": wiki, "imagenes": imagenes,
                                  "frecuencias": frecuencias})
    print(f"Todo bien: {len(articulos)} artículos y {len(frecuencias['bandas'])} bandas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
