"""Read the mechanical preset names from supported KSPKG file indexes.
No archive content is executed or extracted.
"""
import re
import struct
import os
from pathlib import Path
from server_content import read_json, write_json, sha256

KEY = bytes.fromhex("c135117da921979f")
PRESET = re.compile(r"content\\cars\\([A-Za-z0-9_-]+)\\presets\\([A-Za-z0-9_-]+)\.mechanicalcarpreset$", re.I)

def package_presets(path):
    with open(path, "rb") as f:
        size = os.fstat(f.fileno()).st_size
        for table_size in (64 << 20, 32 << 20):
            if size <= table_size:
                continue
            f.seek(size - table_size)
            found = {}
            valid = False
            for _ in range(table_size // 256):
                raw = f.read(256)
                row = bytes(b ^ KEY[i % 8] for i, b in enumerate(raw))
                _, flags, length, path_hash, length_file, offset = struct.unpack_from("<IHHQqq", row, 224)
                if not path_hash:
                    break
                if not 0 < length <= 224 or offset < 0 or length_file < 0 or offset + length_file > size - table_size:
                    valid = False
                    break
                try:
                    name = row[:length].decode("ascii")
                except UnicodeError:
                    valid = False
                    break
                if not name.startswith("content\\"):
                    valid = False
                    break
                valid = True
                match = PRESET.fullmatch(name)
                if match and not (flags & 1):
                    car, preset = match.groups()
                    if preset in found and found[preset] != car:
                        raise ValueError("Duplicate mechanical preset in package: " + preset)
                    found[preset] = car
            if valid and found:
                return found
    raise ValueError("Unsupported package index or no car presets found")

def mods_folder():
    # Engine runs as the same Windows identity as the game server.
    return Path.home() / "Saved Games" / "ACE-Server" / "mods"

def register_installed_mod(package, server_folder, official_folder):
    package = Path(package)
    directory = mods_folder()
    if package.name != str(package) or package.suffix.lower() != ".kspkg":
        raise ValueError("Select an installed .kspkg filename")
    package = directory / package
    presets = package_presets(package)
    official_ids = {c["name"] for c in read_json(Path(official_folder) / "cars.json")["cars"]}
    catalog_path = Path(server_folder) / "cars.json"
    catalog = read_json(catalog_path)
    rows = {c["name"]: c for c in catalog["cars"]}
    for other in directory.glob("*.kspkg"):
        if other == package:
            continue
        try:
            overlap = set(package_presets(other)) & presets.keys()
        except ValueError:
            raise ValueError(f"Cannot verify preset conflicts in {other.name}")
        if overlap:
            raise ValueError("Conflicting mod preset(s): " + ", ".join(sorted(overlap)))
    digest = sha256(package)
    for preset, car in presets.items():
        if preset in official_ids:
            raise ValueError("Mod preset conflicts with official content: " + preset)
        existing = rows.get(preset, {})
        if existing.get("mod_package") not in (None, package.name):
            raise ValueError("Preset is already registered to another package: " + preset)
        rows[preset] = {**{"name": preset, "display_name": car + " - " + preset + " (Mod)",
                            "performance_indicator": 0, "property_1": 1, "property_2": 0, "property_3": 0},
                        **existing, "mod_package": package.name, "mod_sha256": digest}
    catalog["cars"] = sorted(rows.values(), key=lambda c: c["display_name"].casefold())
    write_json(catalog_path, catalog)
    return list(presets)
