from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')
# Check the pill region around (810, 380, 990, 420)
pill_box = [1536, 1024, 0, 0]
for y in range(380, 415):
    for x in range(810, 990):
        p = img.getpixel((x, y))
        # Label pill color is around RGB(30, 25, 36)
        if p[3] > 100 and p[0] < 50 and p[1] < 50 and p[2] < 50:
            pill_box[0] = min(pill_box[0], x)
            pill_box[1] = min(pill_box[1], y)
            pill_box[2] = max(pill_box[2], x)
            pill_box[3] = max(pill_box[3], y)

print("Interior / Tileset pill box:", pill_box)
