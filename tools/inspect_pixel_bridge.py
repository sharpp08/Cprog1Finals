from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')
print("Interact 0 / Other 0 boundary pixels (y=610..614, x=118..132):")
for y in range(610, 614):
    for x in range(118, 132):
        p = img.getpixel((x, y))
        print(f"({x}, {y}): RGBA={p}")

print("\nOther 3 / Other 4 boundary pixels (x=491..494, y=638..648):")
for y in range(638, 648):
    for x in range(491, 494):
        p = img.getpixel((x, y))
        print(f"({x}, {y}): RGBA={p}")
