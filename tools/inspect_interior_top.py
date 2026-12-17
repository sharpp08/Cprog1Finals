from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')

# Let's inspect the area around the Interior pill:
# The interior rectangle has outer border:
# Let's see the bounding box of the interior:
# Blob 27: (743, 387, 1239, 739)
# The top border of the interior room:
# Where does the wood frame / wall start on the left and right of the pill?
print("Left of pill (x=780..820):")
for y in range(385, 415):
    print(f"y={y}:", [img.getpixel((x, y))[3] for x in range(780, 785)])

print("Right of pill (x=995..1005):")
for y in range(385, 415):
    print(f"y={y}:", [img.getpixel((x, y))[3] for x in range(1000, 1005)])
