"""Build the death-log datapack and the meme-sound resource pack.

Usage:  python build.py
Put your meme audios (.mp3, .wav, .ogg, .m4a...) in the "audios" folder first.
Requires ffmpeg on PATH. Outputs MuertesMeme-datapack.zip and MuertesMeme-resourcepack.zip.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUDIOS = ROOT / "audios"
NS = "memes"
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".opus", ".webm"}

# Range formats: valid for any version from 1.21.9 onwards (incl. 26.x) without
# having to know the exact pack_format number.
DATA_META = {"pack": {"description": "Registro de muertes + sonido meme", "min_format": 88, "max_format": 999}}
RES_META = {"pack": {"description": "Sonidos de muerte (memes)", "min_format": 65, "max_format": 999}}


def write_zip(path: Path, files: dict) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data if isinstance(data, bytes) else data.encode("utf-8"))


def to_ogg(src: Path) -> bytes:
    out = ROOT / "_tmp.ogg"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
           "-vn", "-ac", "1", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "4",
           "-t", "8", str(out)]  # mono (needed for positional audio), max 8 s
    subprocess.run(cmd, check=True)
    data = out.read_bytes()
    out.unlink()
    return data


def datapack_files(total: int) -> dict:
    fn = f"data/{NS}/function/"
    return {
        "pack.mcmeta": json.dumps(DATA_META, indent=2, ensure_ascii=False),
        "data/minecraft/tags/function/load.json": json.dumps({"values": [f"{NS}:load"]}),
        "data/minecraft/tags/function/tick.json": json.dumps({"values": [f"{NS}:tick"]}),
        fn + "load.mcfunction": "\n".join([
            'scoreboard objectives add muertes deathCount {"text":"☠ Registro de muertes","color":"red","bold":true}',
            "scoreboard objectives add memes_murio deathCount",
            "scoreboard objectives setdisplay sidebar muertes",
            f"data modify storage {NS}:cfg total set value {total}",
            "",
        ]),
        fn + "tick.mcfunction":
            "execute as @a[scores={memes_murio=1..}] run function memes:on_death\n",
        fn + "on_death.mcfunction": "\n".join([
            "scoreboard players reset @s memes_murio",
            f"execute if data storage {NS}:cfg {{total:0}} run return 0",
            f"function {NS}:roll with storage {NS}:cfg",
            f"function {NS}:play with storage {NS}:tmp",
            "",
        ]),
        fn + "roll.mcfunction":
            f"$execute store result storage {NS}:tmp n int 1 run random value 1..$(total)\n",
        fn + "play.mcfunction":
            f"$execute as @a at @s run playsound {NS}:muerte$(n) master @s ~ ~ ~ 1 1\n",
    }


def main() -> None:
    if shutil.which("ffmpeg") is None:
        sys.exit("ffmpeg no está en el PATH. Instálalo (winget install ffmpeg) y vuelve a ejecutar.")

    AUDIOS.mkdir(exist_ok=True)
    sources = sorted(p for p in AUDIOS.iterdir() if p.suffix.lower() in AUDIO_EXT)

    res = {"pack.mcmeta": json.dumps(RES_META, indent=2, ensure_ascii=False)}
    sounds = {}
    for i, src in enumerate(sources, 1):
        print(f"  muerte{i}  <-  {src.name}")
        res[f"assets/{NS}/sounds/muerte{i}.ogg"] = to_ogg(src)
        sounds[f"muerte{i}"] = {"sounds": [f"{NS}:muerte{i}"], "subtitle": src.stem}
    res[f"assets/{NS}/sounds.json"] = json.dumps(sounds, indent=2, ensure_ascii=False)

    dp = ROOT / "MuertesMeme-datapack.zip"
    rp = ROOT / "MuertesMeme-resourcepack.zip"
    write_zip(dp, datapack_files(len(sources)))
    write_zip(rp, res)

    sha1 = hashlib.sha1(rp.read_bytes()).hexdigest()
    print(f"\n{len(sources)} sonidos.")
    print(f"Datapack:      {dp.name}")
    print(f"Resource pack: {rp.name}")
    print(f"SHA-1 del resource pack: {sha1}")
    if not sources:
        print("\nAviso: la carpeta 'audios' está vacía; el registro funciona pero no sonará nada.")


if __name__ == "__main__":
    main()
