from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')

# Search for the Interior / Tileset pill
# Let's inspect region (700, 360, 1050, 420)
crop = img.crop((700, 360, 1050, 420))
crop.save('d:/Cprog1Finals/Cprog1Finals/tools/test_interior_label.png')

# Also let's find the bounding box of the pill in that area
w, h = img.size
alpha = img.split()[-1]
for y in range(365, 410):
    for x in range(700, 1050):
        p = img.getpixel((x, y))
        # Label pills are very dark, around rgb (30..40, 30..40, 30..40)
        if p[3] > 100 and p[0] < 50 and p[1] < 50 and p[2] < 50:
            print(f"Dark pixel at ({x}, {y}): {p}")
            break
