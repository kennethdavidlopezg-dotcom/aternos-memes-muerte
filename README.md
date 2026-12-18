# Muertes con memes para Aternos (Paper 26.4.1)

## 1. Meter los audios
1. Copia tus memes (.mp3, .wav, .ogg…) en la carpeta `audios`.
2. Ejecuta `python build.py` (necesitas ffmpeg: `winget install ffmpeg`).
   Se cortan a 8 s y se pasan a mono .ogg.
3. Salen `MuertesMeme-datapack.zip`, `MuertesMeme-resourcepack.zip` y el SHA-1.

## 2. Resource pack (los sonidos)
1. Sube `MuertesMeme-resourcepack.zip` a un sitio con **enlace de descarga directa**
   (p. ej. un release de GitHub o https://mc-packs.net).
2. En Aternos → Opciones (server.properties):
   - `resource-pack` = el enlace directo
   - `resource-pack-sha1` = el SHA-1 que imprime el script
   - `require-resource-pack` = true (opcional, obliga a aceptarlo)
3. Cada vez que cambies los audios: vuelve a ejecutar el script, sube el zip nuevo y actualiza el SHA-1.

## 3. Datapack (registro + elegir sonido aleatorio)
1. Aternos → Archivos → `world/datapacks/` → sube `MuertesMeme-datapack.zip`.
2. Reinicia el server o ejecuta `/reload`.
3. Arriba a la derecha (barra lateral) sale "☠ Registro de muertes" con las muertes de cada uno.

Comandos útiles:
- Quitar la barra: `/scoreboard objectives setdisplay sidebar`
- Reiniciar el contador: `/scoreboard players reset * muertes`
