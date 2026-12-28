# Guía de AntenasMoviles

La wiki y las frecuencias por operador de AntenasMoviles. Se editan aquí y se publican solas en unos minutos.

| Qué | Dónde |
| --- | --- |
| Artículos de la wiki | [`wiki/`](wiki) |
| Fotos y mapas | [`wiki/img/`](wiki/img) |
| Frecuencias por operador | [`frecuencias.md`](frecuencias.md) |

## Cambiar algo

1. Abre el fichero y pulsa el lápiz (**Edit this file**).
2. Haz el cambio. En **Preview** ves cómo queda.
3. Pulsa **Commit changes** y di en una frase qué has cambiado.

Mira luego la pestaña [Actions](../../actions). En verde, está publicado. En rojo, hay algo mal escrito: ábrelo y verás el fichero, la línea y qué le pasa. Mientras esté en rojo se sigue viendo la versión anterior, así que no se rompe nada.

## Añadir una foto

1. Entra en [`wiki/img/`](wiki/img) y pulsa **Add file → Upload files**. Vale en jpg, png o webp.
2. El nombre va en minúsculas y con guiones, sin espacios ni tildes: `torre-de-madrid.jpg`.
3. Ponla en el artículo describiendo lo que se ve:

   ```
   ![Torre con tres antenas en una azotea](img/torre-de-madrid.jpg)
   ```

No hace falta reducirla ni convertirla. La primera foto del artículo es también su miniatura en la lista. Sube solo fotos tuyas o con permiso de su autor.

## Añadir un artículo

En [`wiki/`](wiki), pulsa **Add file → Create new file** y ponle un nombre como `mi-articulo.md`. Empieza así:

```
---
titulo: "Título del artículo"
resumen: "Lo que hay dentro, en pocas palabras y sin punto final"
grupo: "Conceptos"
orden: 45
icono: cell_tower
---

Aquí empieza el texto.
```

- **grupo:** `Conceptos`, `Mapas`, `En tu móvil`, o uno nuevo.
- **orden:** su sitio en la lista, de menor a mayor. Van de 10 en 10 para poder meter uno en medio.
- **icono:** sale si el artículo no tiene fotos. Valen `cell_tower`, `share`, `category`, `signal_cellular_alt`, `handshake`, `map`, `5g`, `tune`, `mobile`, `device_hub` y `menu_book`.
- **titulo_en**, **resumen_en** y **grupo_en:** en inglés, para la web. Son opcionales.

No cambies el nombre del fichero de un artículo publicado: es también su dirección.

### Cómo se escribe

```
## Un apartado

Texto con **negrita** y un [enlace](https://antenasmoviles.es).

- Una lista

1. Unos pasos

> Una nota, que sale en un recuadro.

| Tabla | Con columnas |
| --- | --- |
| Una | fila |

---

Gracias a @usuario.
```

Se lee sobre todo en el móvil: frases cortas, tablas de pocas columnas y fotos sin letra pequeña. Si un mapa lleva colores, explica debajo qué es cada uno.

## Cambiar las frecuencias

En [`frecuencias.md`](frecuencias.md) hay una tabla por banda. Al cambiar algo, pon también el mes en `Actualizado`.

- Las frecuencias van en MHz y de menor a mayor: `703–713`. Los decimales, con punto o con coma.
- Los bloques no se pueden pisar ni salirse de la banda.
- En las bandas FDD, cada operador tiene lo mismo de subida que de bajada.
- `Movistar`, `Vodafone`, `Orange` y `Digi` salen con su logo. Cualquier otro nombre también vale.
- Lo que no es de nadie no se pone: sale como «Sin asignar».
- Si una banda necesita una aclaración, añade `- Nota: …` debajo de `Bajada` o de `Banda`.

---

<details>
<summary>Para quien programa</summary>

`python3 herramientas/publicar.py` (con `pyyaml`, `pillow` y `markdown-it-py`) comprueba todo y genera `_site/`, que se publica en <https://fdezsergio02.github.io/antenasmoviles-docs/>:

- `wiki/indice.json`, `wiki/es/<id>.md` y `wiki/img/*.webp`, con el mismo formato que usa la web
- `frecuencias.md` y `frecuencias.json`
- `app/v1.json`, todo en un fichero para la app de Android

</details>

Las frecuencias son datos de Kunagi7, con licencia MIT (el aviso está al final de su fichero). Los textos y las imágenes son de sus autores.
