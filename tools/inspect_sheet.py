from PIL import Image

img = Image.open('d:/Cprog1Finals/Cprog1Finals/assets/spritesheet.png')
w, h = img.size
alpha = img.split()[-1]

# We can find connected components or slice regions.
# Let's write a small script that finds connected blobs.
visited = bytearray(w * h)
alpha_data = alpha.tobytes()

blobs = []
# Threshold for non-transparent
for y in range(h):
    row_offset = y * w
    for x in range(w):
        idx = row_offset + x
        if visited[idx] or alpha_data[idx] < 30:
            continue
        # BFS to find component
        queue = [(x, y)]
        visited[idx] = 1
        min_x, max_x = x, x
        min_y, max_y = y, y
        pixel_count = 0
        
        head = 0
        while head < len(queue):
            cx, cy = queue[head]
            head += 1
            pixel_count += 1
            if cx < min_x: min_x = cx
            if cx > max_x: max_x = cx
            if cy < min_y: min_y = cy
            if cy > max_y: max_y = cy
            
            # Check 4 neighbors
            for nx, ny in ((cx+1, cy), (cx-1, cy), (cx, cy+1), (cx, cy-1)):
                if 0 <= nx < w and 0 <= ny < h:
                    nidx = ny * w + nx
                    if not visited[nidx] and alpha_data[nidx] >= 30:
                        visited[nidx] = 1
                        queue.append((nx, ny))
        
        # Only keep blobs with more than 30 pixels (ignore noise)
        if pixel_count > 30:
            blobs.append({
                'box': (min_x, min_y, max_x, max_y),
                'w': max_x - min_x + 1,
                'h': max_y - min_y + 1,
                'pixels': pixel_count
            })

print(f"Total blobs found: {len(blobs)}")
blobs.sort(key=lambda b: (b['box'][1] // 50, b['box'][0]))
for i, b in enumerate(blobs):
    print(f"Blob {i:2d}: box=({b['box'][0]}, {b['box'][1]}, {b['box'][2]}, {b['box'][3]}), size={b['w']}x{b['h']}, pixels={b['pixels']}")



