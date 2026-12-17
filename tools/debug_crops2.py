from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')

# Let's inspect blob 31 in detail:
# x: 79..182, y: 482..743
# Let's see the alpha sum across each row y from 480 to 745 for x in [75, 185]
for y in range(480, 745):
    row_alpha = [img.getpixel((x, y))[3] for x in range(75, 185)]
    non_zero = sum(1 for a in row_alpha if a > 20)
    if non_zero < 5:
        print(f"Row y={y}: non_zero pixels={non_zero}")

# Blob 46: x: 396..576, y: 612..741
# Let's check vertical columns between 470 and 520
print("--- Blob 46 columns ---")
for x in range(470, 520):
    col_alpha = [img.getpixel((x, y))[3] for y in range(610, 745)]
    non_zero = sum(1 for a in col_alpha if a > 20)
    if non_zero < 5:
        print(f"Col x={x}: non_zero pixels={non_zero}")

# Restaurant label pill vs building:
print("--- Restaurant Label ---")
# Blob 8: (949, 13, 1132, 44)
# Blob 7: (935, 16, 1519, 360)
# Is the label touching the building?
for y in range(10, 60):
    row = [img.getpixel((x, y))[3] for x in range(940, 1140)]
    # check where label is
