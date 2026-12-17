from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')
# Check restaurant label box:
# Does it touch the restaurant building?
pill = img.crop((945, 10, 1135, 45))
# Check restaurant building top:
# Where is the top of the restaurant building?
building_tops = []
for x in range(930, 1530):
    for y in range(0, 360):
        # Exclude the label pill at x: 940..1140, y: 10..46
        if 945 <= x <= 1135 and 10 <= y <= 45:
            continue
        p = img.getpixel((x, y))
        if p[3] > 30:
            building_tops.append((x, y))
            break

print("Highest point of restaurant building outside label:", min(building_tops, key=lambda pt: pt[1]))
