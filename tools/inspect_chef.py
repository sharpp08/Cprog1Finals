from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')
w, h = img.size

# Let's inspect Chef Idle (blobs 1, 2, 3, 4)
# Blob 1: box=(87, 43, 174, 188)
# Blob 2: box=(195, 39, 281, 188)
# Blob 3: box=(293, 39, 378, 187)
# Blob 4: box=(392, 39, 476, 188)
idle_boxes = [(87, 43, 174, 188), (195, 39, 281, 188), (293, 39, 378, 187), (392, 39, 476, 188)]
print("Idle bottom Y:", [b[3] for b in idle_boxes])

# Walk:
# Blob 17: (91, 202, 174, 334)
# Blob 13: (195, 197, 274, 333)
# Blob 14: (292, 195, 377, 333)
# Blob 15: (399, 194, 481, 326)
walk_boxes = [(91, 202, 174, 334), (195, 197, 274, 333), (292, 195, 377, 333), (399, 194, 481, 326)]
print("Walk bottom Y:", [b[3] for b in walk_boxes])

# Run:
# Blob 22: (97, 349, 177, 466)
# Blob 23: (197, 341, 276, 466)
# Blob 24: (301, 344, 382, 466)
# Blob 25: (402, 341, 487, 467)
run_boxes = [(97, 349, 177, 466), (197, 341, 276, 466), (301, 344, 382, 466), (402, 341, 467, 467)]
print("Run bottom Y:", [b[3] for b in run_boxes])
