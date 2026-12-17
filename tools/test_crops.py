from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')

# Let's crop:
# 1) What is at (945, 10, 1135, 50)?
img.crop((945, 10, 1135, 50)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_label_rest.png')

# 2) What is at (740, 380, 1245, 740)?
img.crop((740, 380, 1245, 740)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_interior.png')

# 3) Let's check the chef interact 0 vs happy/sparkle:
img.crop((75, 470, 185, 615)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_interact_0.png')
img.crop((75, 608, 185, 745)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_other_happy.png')

# 4) Let's check spatula vs dizzy:
img.crop((390, 610, 492, 745)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_other_spatula.png')
img.crop((492, 610, 580, 745)).save('d:/Cprog1Finals/Cprog1Finals/tools/test_other_dizzy.png')

print("Saved test crops")
