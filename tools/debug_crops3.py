from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')

print("--- Blob 31 row profile around y=580..630 ---")
for y in range(580, 630):
    row_alpha = [img.getpixel((x, y))[3] for x in range(75, 185)]
    non_zero = sum(1 for a in row_alpha if a > 20)
    print(f"y={y}: non_zero={non_zero}")

print("--- Blob 46 col profile around x=470..510 ---")
for x in range(470, 510):
    col_alpha = [img.getpixel((x, y))[3] for y in range(610, 745)]
    non_zero = sum(1 for a in col_alpha if a > 20)
    print(f"x={x}: non_zero={non_zero}")
