from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')
for y in range(10, 60):
    for x in range(1130, 1250):
        if img.getpixel((x, y))[3] > 30:
            print(f"y={y}: building starts at x={x}")
            break
