from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent
image = Image.open(root / 'icono.ppm').convert('RGBA')
image.save(root / 'icono.ico', format='ICO', sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
