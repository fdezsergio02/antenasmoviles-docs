---
titulo: "¿Qué significan RSRP, RSRQ y SINR?"
resumen: "Qué mide cada uno y qué valores son buenos"
grupo: "Conceptos"
orden: 40
icono: signal_cellular_alt
titulo_en: "What do RSRP, RSRQ and SINR mean?"
resumen_en: "What each one measures and which values are good"
grupo_en: "Concepts"
---

Son los tres indicadores que dicen cómo de buena es la señal en 4G y 5G:

| Indicador | Qué mide | Bueno | Malo |
| --- | --- | --- | --- |
| RSRP | Potencia | Cerca de −45 dBm | Menos de −120 dBm |
| RSRQ | Calidad | Cerca de 0 dB | Menos de −17 dB |
| SINR | Señal frente a interferencia | Más de 20 dB | Menos de 0 dB |

## RSRP (Reference Signal Received Power)

La potencia con la que llega la señal de la antena. Es el principal indicador de intensidad en LTE y 5G.

Se mide en dBm y va de −45 (excelente) a −140 (muy pobre).

El valor mínimo para cursar una llamada vía VoLTE (y VoNR) es -129. Por debajo de este valor, en la mayoría de casos la llamada activa se corta o si es nueva, no se cursa.

No obstante, se suele considerar una señal suficiente si este valor supera -110.

## RSRQ (Reference Signal Received Quality)

La calidad de la señal, teniendo en cuenta la potencia, la interferencia y el ruido.

Se mide en dB y va de 0 (perfecta) a −20 (muy pobre).

Un valor por debajo de -17 indica una señal pobre o muy interferida.

### RSRQ en antenas activas (N78)

Si se está midiendo la banda N78, veremos algo anómalo. El rsrq suele mantener valores entre -9 y -11, en lugar de usar toda la escala.

Esto sucede por el uso de paneles activos MU-MIMO con docenas de haces, que causan que el teléfono sea recibido con una calidad bastante estable aunque el RSRP varíe.

Solo veremos valores pobres de RSRQ en situaciones de cobertura muy pobre (RSRP inferior a -117 o varias N78 interfiriéndose entre si).

## SINR (Signal to Interference plus Noise Ratio)

Cuánto destaca la señal sobre la interferencia y el ruido. Cuanto mayor, mejor.

Se mide en dB. En algunas antenas se han visto más de +40 dB.

Si bien es relativo dependiendo del dispositivo, la escala suele ir de -23dB a +40dB. Pero dependiendo del caso puede escapar de la escala.

## Y el TA (Timing Advance)

No mide la señal, sino la distancia aproximada entre el móvil y la antena. 

El TA está disponible en 2G, 4G y 5G, dependiendo de marca y modelo del móvil.

En 3G, por limitaciones de esta tecnología, no está disponible.

| Tecnología | Distancia de TA (m) |
| --- | --- |
| 2G | 554m |
| 4G | 78m [1] |
| 5G | 78m [1] |

[1] En 4G y 5G, algunos móviles Android reflejan el TA como 150 m.

---

Gracias a @kunagi77. Encuéntrale en el [grupo de Telegram](https://t.me/antenasmoviles).
