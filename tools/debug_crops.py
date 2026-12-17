from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')

# Let's inspect blob 31 (around x: 70..190, y: 470..750)
# and blob 46 (around x: 390..580, y: 600..750)
crop31 = img.crop((70, 470, 190, 750))
crop31.save('d:/Cprog1Finals/Cprog1Finals/tools/debug_crop31.png')

crop46 = img.crop((380, 600, 585, 750))
crop46.save('d:/Cprog1Finals/Cprog1Finals/tools/debug_crop46.png')

# Let's also check Restaurant Place label vs building
crop_rest = img.crop((920, 0, 1150, 60))
crop_rest.save('d:/Cprog1Finals/Cprog1Finals/tools/debug_rest_label.png')

print("Saved debug crops")
