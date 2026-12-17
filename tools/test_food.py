from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')
# Save the three bun images to inspect
img.crop((992, 941, 1074, 995)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_bun1.png')
img.crop((1083, 940, 1167, 994)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_bun2.png')
img.crop((1176, 938, 1261, 993)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_bun3.png')

# Also save ingredients
img.crop((984, 888, 1052, 937)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_lettuce.png')
img.crop((1059, 886, 1118, 934)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_tomato.png')
img.crop((1125, 880, 1195, 934)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_cheese.png')
img.crop((1200, 879, 1261, 926)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_patty.png')
print("Saved bun and ingredient tests")
