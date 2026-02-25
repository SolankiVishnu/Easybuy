# Run this to generate no-image.png placeholder
# pip install Pillow
from PIL import Image, ImageDraw
img = Image.new('RGB', (400, 400), color='#f3f4f6')
draw = ImageDraw.Draw(img)
draw.rectangle([150, 150, 250, 250], fill='#d1d5db')
img.save('no-image.png')
print("Generated no-image.png")
