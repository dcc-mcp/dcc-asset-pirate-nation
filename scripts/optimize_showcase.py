import sys
from pathlib import Path

from PIL import Image


source, target = map(Path, sys.argv[1:3])
target.parent.mkdir(parents=True, exist_ok=True)
with Image.open(source) as image:
    image.convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS).save(target, "WEBP", quality=82, method=6)
