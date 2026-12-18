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
# Mob names shown in death messages and the game UI (resource pack lang override)
MOB_NAMES = {
    "entity.minecraft.enderman": "Negardo",
    "entity.minecraft.cow": "Maria",
    "entity.minecraft.zombie": "Eva-siva",
    "entity.minecraft.skeleton": "Salva-nabos",
}
# Name tags shown above mobs (datapack). Only applied near players so hostile mobs can still despawn.
NAMETAGS = {"cow": "Maria", "zombie": "Eva-siva", "skeleton": "Salva-nabos"}
LANGS = ["es_es", "es_mx", "es_ar", "es_cl", "es_ec", "es_uy", "es_ve", "en_us", "en_gb"]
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
           str(out)]  # mono (needed for positional audio), full length
    subprocess.run(cmd, check=True)
    data = out.read_bytes()
    out.unlink()
    return data


def datapack_files(total: int) -> dict:
    fn = f"data/{NS}/function/"
    hearts = json.dumps(["\u2764" * i for i in range(21)], ensure_ascii=False)
    return {
        "pack.mcmeta": json.dumps(DATA_META, indent=2, ensure_ascii=False),
        "data/minecraft/tags/function/load.json": json.dumps({"values": [f"{NS}:load"]}),
        "data/minecraft/tags/function/tick.json": json.dumps({"values": [f"{NS}:tick"]}),
        fn + "load.mcfunction": "\n".join([
            '# Death log: shown in the Tab list',
            'scoreboard objectives add muertes deathCount {"text":"\u2620 Muertes","color":"red"}',
            'scoreboard objectives modify muertes displayname {"text":"\u2620 Muertes","color":"red"}',
            '# Sidebar (right, middle): total attempts = Fahare resets',
            "scoreboard objectives add memes_tmp dummy",
            'scoreboard objectives add memes_info dummy',
            'scoreboard objectives modify memes_info displayname [{"text":"\u2620 ","color":"dark_red"},{"text":"MODO EXTREMO","color":"red","bold":true},{"text":" \u2620","color":"dark_red"}]',
            "scoreboard objectives modify memes_info numberformat blank",
            "scoreboard objectives setdisplay sidebar memes_info",
            "scoreboard players set .l5 memes_info 5",
            "scoreboard players set .l4 memes_info 4",
            "scoreboard players set .l3 memes_info 3",
            "scoreboard players set .l2 memes_info 2",
            "scoreboard players set .l1 memes_info 1",
            'scoreboard players display name .l5 memes_info " "',
            'scoreboard players display name .l4 memes_info {"text":"Intentos totales","color":"gray"}',
            'scoreboard players display name .l2 memes_info "  "',
            'scoreboard players display name .l1 memes_info {"text":"\u2726 Si uno muere, todos de nuevo","color":"dark_gray","italic":true}',
            # Seed with Fahare's current reset id the first time
            "execute unless score #intentos memes_tmp matches 0.. run scoreboard players set #intentos memes_tmp 27",
            f"function {NS}:intentos_show",
            "scoreboard objectives setdisplay list muertes",
            '# Hearts above the name',
            'scoreboard objectives add memes_vida health ""',
            "scoreboard objectives setdisplay below_name memes_vida",
            "scoreboard objectives add memes_h dummy",
            "scoreboard objectives add memes_hl dummy",
            "scoreboard objectives add memes_murio deathCount",
            "scoreboard objectives add memes_tmp dummy",
            "scoreboard players set #2 memes_tmp 2",
            "scoreboard players set #1000 memes_tmp 1000",
            "scoreboard objectives add memes_tabk dummy",
            "scoreboard objectives add memes_tabl dummy",
            "scoreboard objectives add memes_w dummy",
            "scoreboard objectives add memes_r dummy",
            "scoreboard players reset * memes_tabl",
            f"data modify storage {NS}:cfg total set value {total}",
            f"data modify storage {NS}:cfg hearts set value {hearts}",
            "",
        ]),
        fn + "tick.mcfunction": "\n".join([
            f"execute as @a[scores={{memes_murio=1..}}] run function {NS}:on_death",
            f"execute if score #pending memes_tmp matches 1 run function {NS}:pending",
            f"execute as @a run function {NS}:hearts",
            f"execute as @a run function {NS}:tab",
            f"function {NS}:intentos",
            "scoreboard players add #t memes_tmp 1",
            f"execute if score #t memes_tmp matches 20.. run function {NS}:labels",
            f"execute if score #t memes_tmp matches 20.. run function {NS}:names",
            "",
        ]),
        # Pick the sound now, play it once nobody is in Fahare's limbo (the world change cuts sounds)
        fn + "on_death.mcfunction": "\n".join([
            "scoreboard players reset @s memes_murio",
            f"execute if data storage {NS}:cfg {{total:0}} run return 0",
            f"function {NS}:roll with storage {NS}:cfg",
            "scoreboard players set #pending memes_tmp 1",
            "scoreboard players set #wait memes_tmp 40",
            "scoreboard players set #timeout memes_tmp 2400",
            "",
        ]),
        fn + "pending.mcfunction": "\n".join([
            "scoreboard players remove #timeout memes_tmp 1",
            "execute if score #timeout memes_tmp matches ..0 run return run scoreboard players set #pending memes_tmp 0",
            'execute if entity @a[nbt={Dimension:"fahare:limbo"}] run return run scoreboard players set #wait memes_tmp 40',
            "scoreboard players remove #wait memes_tmp 1",
            "execute if score #wait memes_tmp matches 1.. run return 0",
            "scoreboard players set #pending memes_tmp 0",
            f"function {NS}:play with storage {NS}:tmp",
            "",
        ]),
        fn + "roll.mcfunction":
            f"$execute store result storage {NS}:tmp n int 1 run random value 1..$(total)\n",
        fn + "play.mcfunction":
            f"$execute as @a at @s run playsound {NS}:muerte$(n) master @s ~ ~ ~ 1 1\n",
        # Hearts = ceil(health / 2), max 20; only refresh when it changes
        fn + "hearts.mcfunction": "\n".join([
            "scoreboard players operation @s memes_h = @s memes_vida",
            "scoreboard players add @s memes_h 1",
            "scoreboard players operation @s memes_h /= #2 memes_tmp",
            "execute if score @s memes_h matches 21.. run scoreboard players set @s memes_h 20",
            "execute if score @s memes_h = @s memes_hl run return 0",
            "scoreboard players operation @s memes_hl = @s memes_h",
            f"execute store result storage {NS}:tmp h int 1 run scoreboard players get @s memes_h",
            f"function {NS}:hearts_pick with storage {NS}:tmp",
            f"function {NS}:hearts_show with storage {NS}:tmp",
            "",
        ]),
        # Tab list row: "❤ 18 │ ☠ 3", refreshed only when health or deaths change
        fn + "tab.mcfunction": "\n".join([
            "scoreboard players add @s muertes 0",
            "scoreboard players operation @s memes_tabk = @s memes_vida",
            "scoreboard players operation @s memes_tabk *= #1000 memes_tmp",
            "scoreboard players operation @s memes_tabk += @s muertes",
            "execute if score @s memes_tabk = @s memes_tabl run return 0",
            "scoreboard players operation @s memes_tabl = @s memes_tabk",
            f'data modify storage {NS}:tmp c set value "green"',
            f'execute if score @s memes_vida matches ..14 run data modify storage {NS}:tmp c set value "yellow"',
            f'execute if score @s memes_vida matches ..6 run data modify storage {NS}:tmp c set value "red"',
            # Health in hearts: 1 heart = 2 HP, half heart shown as ",5"
            "scoreboard players operation @s memes_w = @s memes_vida",
            "scoreboard players operation @s memes_w /= #2 memes_tmp",
            "scoreboard players operation @s memes_r = @s memes_vida",
            "scoreboard players operation @s memes_r %= #2 memes_tmp",
            f"execute store result storage {NS}:tmp w int 1 run scoreboard players get @s memes_w",
            f'data modify storage {NS}:tmp f set value ""',
            f'execute if score @s memes_r matches 1 run data modify storage {NS}:tmp f set value ",5"',
            f"execute store result storage {NS}:tmp d int 1 run scoreboard players get @s muertes",
            f"function {NS}:tab_show with storage {NS}:tmp",
            "",
        ]),
        fn + "tab_show.mcfunction": (
            '$scoreboard players display numberformat @s muertes fixed ['
            '{"text":"\u2764 ","color":"red"},{"text":"$(w)$(f)","color":"$(c)","bold":true},'
            '{"text":"  \u2502  ","color":"dark_gray"},'
            '{"text":"\u2620 ","color":"gray"},{"text":"$(d)","color":"white","bold":true}]\n'
        ),
        # Legacy CustomName names (always visible, also through walls). Kept for lines added by hand.
        fn + "names.mcfunction": "\n".join([
            "scoreboard players set #t memes_tmp 0",
            f"execute as @e[tag=memes_n] at @s unless entity @a[distance=..64] run function {NS}:unname",
            "",
        ]),
        fn + "unname.mcfunction": "\n".join([
            "data remove entity @s CustomName",
            "data modify entity @s CustomNameVisible set value 0b",
            "tag @s remove memes_n",
            "",
        ]),
        # Name labels: a text_display riding the mob. Unlike CustomName it is hidden behind blocks.
        fn + "labels.mcfunction": "\n".join(
            ["# Migrate mobs named by the old always-visible version",
             "execute as @e[tag=memes_n] unless entity @s[type=enderman] run function memes:unname",
             "# Drop labels whose mob is gone and re-label mobs that lost theirs",
             "tag @e[type=text_display,tag=memes_label] remove memes_ok",
             "tag @e[tag=memes_lb] remove memes_ok",
             "execute as @e[tag=memes_lb] on passengers if entity @s[type=text_display,tag=memes_label] run tag @s add memes_ok",
             "execute as @e[tag=memes_lb] on passengers if entity @s[type=text_display,tag=memes_label] on vehicle run tag @s add memes_ok",
             "kill @e[type=text_display,tag=memes_label,tag=!memes_ok]",
             f"execute as @e[tag=memes_lb,tag=!memes_ok] run function {NS}:unlabel"]
            + [f"execute as @e[type={mob},tag=!memes_lb] unless data entity @s CustomName at @s "
               f'if entity @a[distance=..48] run function {NS}:label {{name:"{name}"}}'
               for mob, name in NAMETAGS.items()]
            + [f"execute as @e[tag=memes_lb] at @s unless entity @a[distance=..64] run function {NS}:unlabel", ""]
        ),
        fn + "label.mcfunction": "\n".join([
            '$summon text_display ~ ~ ~ {Tags:["memes_label","memes_new"],text:"$(name)",billboard:"center",'
            'see_through:0b,shadow:1b,transformation:{translation:[0f,0.3f,0f],left_rotation:[0f,0f,0f,1f],'
            'right_rotation:[0f,0f,0f,1f],scale:[1f,1f,1f]}}',
            "ride @e[type=text_display,tag=memes_new,limit=1] mount @s",
            "tag @e[type=text_display,tag=memes_new] remove memes_new",
            "tag @s add memes_lb",
            "",
        ]),
        fn + "unlabel.mcfunction": "\n".join([
            "execute on passengers run kill @s[type=text_display,tag=memes_label]",
            "tag @s remove memes_lb",
            "",
        ]),
        # +1 each time players are sent to Fahare's limbo (one reset)
        fn + "intentos.mcfunction": "\n".join([
            'execute store result score #inlimbo memes_tmp if entity @a[nbt={Dimension:"fahare:limbo"},limit=1]',
            "execute if score #inlimbo memes_tmp matches 1 unless score #waslimbo memes_tmp matches 1 run "
            f"function {NS}:intentos_add",
            "scoreboard players operation #waslimbo memes_tmp = #inlimbo memes_tmp",
            "",
        ]),
        fn + "intentos_add.mcfunction": "\n".join([
            "scoreboard players add #intentos memes_tmp 1",
            f"function {NS}:intentos_show",
            "",
        ]),
        fn + "intentos_show.mcfunction": "\n".join([
            f"execute store result storage {NS}:tmp i int 1 run scoreboard players get #intentos memes_tmp",
            f"function {NS}:intentos_set with storage {NS}:tmp",
            "",
        ]),
        fn + "intentos_set.mcfunction":
            '$scoreboard players display name .l3 memes_info [{"text":"  \u00bb ","color":"dark_gray"},'
            '{"text":"$(i)","color":"gold","bold":true}]\n',
        fn + "hearts_pick.mcfunction":
            f"$data modify storage {NS}:tmp s set from storage {NS}:cfg hearts[$(h)]\n",
        fn + "hearts_show.mcfunction":
            '$scoreboard players display numberformat @s memes_vida fixed {"text":"$(s)","color":"red"}\n',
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
    for lang in LANGS:
        res[f"assets/minecraft/lang/{lang}.json"] = json.dumps(MOB_NAMES, indent=2, ensure_ascii=False)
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
