---
titulo: "Tipos de NSA del modo FTM"
resumen: "EN-DC, NE-DC, NGEN-DC y los demás"
grupo: "En tu móvil"
orden: 100
icono: device_hub
titulo_en: "NSA types in Field Test Mode"
resumen_en: "EN-DC, NE-DC, NGEN-DC and the rest"
grupo_en: "On your phone"
---

Los tipos que te pueden salir en el modo FTM del iPhone:

| Tipo | Core | Principal | Secundaria | Nombre |
| --- | --- | --- | --- | --- |
| NSA 1 | 4G (EPC) | LTE | — | LTE |
| NSA 2 | 5G (5GC) | NR | — | NR puro |
| NSA 3 | 4G (EPC) | LTE | NR | EN-DC |
| NSA 4 | 5G (5GC) | NR | eLTE | NE-DC |
| NSA 5 | 5G (5GC) | eLTE | — | eLTE |
| NSA 7 | 5G (5GC) | eLTE | NR | NGEN-DC |


## ¿Que significan todas esas siglas?

### Siglas básicas

- NR: Significa **N**ew **R**adio y es el nombre técnico del 5G.
- eLTE: Evolved LTE. Es la release 14 de LTE (4G), orientada a permitir a una estación base a conectar a 4G y 5G simultáneamente (NSA).
- EPC: Evolved Packet Core. El core de red de LTE.
- 5GC: El core de 5G.

### EN-DC/NE-DC...

La introducción del **5G NSA** en los emplazamientos de las diferentes operadoras significaba cambiar el paradigma existente hasta ahora, donde el cliente solo usaba una generación a la vez.

El NSA permite usar 2 generaciones de tecnología móvil al mismo tiempo, 4G y 5G.

Además esto permite realizar intersite, es decir, la banda LTE es de una antena A y la banda NR es de una antena B. Así una antena LTE emitiendo B3 puede sumar una N78 de otro emplazamiento.

Esas siglas se inventaron para reflejar los diferentes tipos de conectividad dual en NR (5G). 

Se utilizan para indicar quien es el principal y secundario en una agregación de bandas NSA:

- EN-DC: Indica que la tecnología principal es LTE y la secundaria es NR. El core que manda en este caso es el core LTE (EPC).
- NE-DC: Indica que la tecnología principal es NR y la secundaria es LTE. El core que manda, es el 5GC.
- NGEN-DC: El core principal es 5G, pero la tecnología principal es LTE y la secundaria es NR.
- NR-DC: El intersite del 5G. Tanto la tecnología principal como la secundaria son NR.

## Tipos habituales en España

### NSA 1 (EPC, LTE puro)

Si una antena es exclusivamente 4G pero tiene icono ULI, verá tipo 1.

### NSA 2

El móvil está conectado a 5G SA. Se puede ver en O2, Movistar y Orange (a fecha de hoy, solo en la marca Orange) en un iPhone 14 o superior.

### NSA 3

Cuando el móvil está conectado a una antena 5G pero no está agregando las bandas 5G y solo está en LTE (icono ULI).

### NSA 7

Cuando el móvil está conectado a una antena 5G y está agregando las bandas 5G.