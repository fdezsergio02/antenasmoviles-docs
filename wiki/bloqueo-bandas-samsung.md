---
titulo: "Bloqueo de bandas en Samsung"
resumen: "Abrir los ajustes ocultos de red con SystemUI Tuner, con ADB o Shizuku."
grupo: "En tu móvil"
orden: 80
icono: tune
titulo_en: "Band locking on Samsung"
resumen_en: "Open the hidden network settings with SystemUI Tuner, via ADB or Shizuku."
grupo_en: "On your phone"
---

## 1. Instala SystemUI Tuner

Descárgala de una fuente fiable, como Google Play o F-Droid. Permite cambiar opciones ocultas de Android.

## 2. Prepara el móvil y el ordenador

- Activa las **Opciones de desarrollador**: Ajustes › Acerca del teléfono, y pulsa varias veces **Número de compilación**.
- Activa la **Depuración USB**.
- Instala ADB en el ordenador.

## 3. Da permisos a SystemUI Tuner

**Con ADB:** conecta el móvil por USB, abre un terminal y ejecuta uno a uno:

```
adb shell pm grant com.zacharee1.systemuituner android.permission.WRITE_SECURE_SETTINGS
adb shell pm grant com.zacharee1.systemuituner android.permission.PACKAGE_USAGE_STATS
adb shell pm grant com.zacharee1.systemuituner android.permission.DUMP
```

**Con Shizuku:** abre Shizuku, comprueba que está en marcha, busca SystemUI Tuner en la lista y dale los permisos con un toque. Así no hace falta el ordenador.

## 4. Crea el acceso directo en la pantalla de bloqueo

1. Abre SystemUI Tuner y ve a **Pantalla de bloqueo**.
2. Elige establecer un acceso directo personalizado.
3. Paquete: `com.samsung.android.app.telephonyui` (o el de tu móvil).
4. Actividad: `hiddennetworksetting.MainActivity`.

## 5. Úsalo

Bloquea el móvil y pulsa el acceso directo nuevo: abre los ajustes ocultos de red.

> No hace falta root, pero sí ADB con un ordenador o la app Shizuku. Los nombres del paquete y de la actividad pueden cambiar según el fabricante o la versión de Android.

---

Gracias a @FdezSergio02. Encuéntrale en el [grupo de Telegram](https://t.me/antenasmoviles).
