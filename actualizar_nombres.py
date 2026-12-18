"""Rewrite the mob-name lang files inside the resource pack from nombres.json.

nombres.json maps the mob id (as in /summon: creeper, pig, cow...) to the name shown in game.
Usage: python actualizar_nombres.py
"""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACK = ROOT / "MuertesMeme-resourcepack.zip"
LANGS = ["es_es", "es_mx", "es_ar", "es_cl", "es_ec", "es_uy", "es_ve", "en_us", "en_gb"]

names = json.loads((ROOT / "nombres.json").read_text(encoding="utf-8"))
lang = json.dumps({f"entity.minecraft.{mob}": name for mob, name in names.items()},
                  indent=2, ensure_ascii=False)

with zipfile.ZipFile(PACK) as src:
    entries = [(i, src.read(i)) for i in src.infolist() if not i.filename.startswith("assets/minecraft/lang/")]

tmp = PACK.with_suffix(".tmp")
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
    for info, data in entries:
        out.writestr(info, data)
    for code in LANGS:
        out.writestr(f"assets/minecraft/lang/{code}.json", lang)
tmp.replace(PACK)
print(f"Nombres actualizados: {names}")
