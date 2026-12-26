"""Publish the five Cycles plates for the web and package the camera originals."""

from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from PIL import Image

root = Path(__file__).resolve().parents[1]
out = root / "build"
with ZipFile(out / "tempo-stills.zip", "w", ZIP_STORED) as archive:
    for key in ("hero", "macro", "assembly", "detail", "portrait"):
        source = out / (key + ".jpg")
        with Image.open(source) as picture:
            assert picture.width >= 1920
            picture.save(root / "web/public" / (key + ".webp"), quality=92)
        archive.write(source, source.name)
