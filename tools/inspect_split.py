from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')

# Let's check Interact 0 vs Other 0 (happy/sparkle)
# In inspect_sheet, Blob 31 was: box=(79, 482, 182, 743)
# Let's save a vertical strip of Blob 31 with marked cut line at y=612
crop31 = img.crop((75, 475, 185, 745)).convert('RGBA')
# Let's see pixels around y=610..614
print("Blob 31 pixels between y=609 and 615:")
for y in range(609, 616):
    row = [(x, img.getpixel((x, y))[3]) for x in range(75, 185) if img.getpixel((x, y))[3] > 20]
    print(f"y={y}: count={len(row)}, x_range={min([r[0] for r in row]) if row else None}..{max([r[0] for r in row]) if row else None}")

# Now let's check Blob 46 (spatula vs dizzy):
# Blob 46 was: box=(396, 612, 576, 741)
print("\nBlob 46 pixels between x=488 and 496:")
for x in range(488, 496):
    col = [(y, img.getpixel((x, y))[3]) for y in range(610, 745) if img.getpixel((x, y))[3] > 20]
    print(f"x={x}: count={len(col)}, y_range={min([c[0] for c in col]) if col else None}..{max([c[0] for c in col]) if col else None}")
