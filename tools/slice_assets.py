"""
tools/slice_assets.py
Slices assets/spritesheet.png into individual transparent PNGs under assets/sprites/,
generates assets/atlas.json, and prints a contact sheet preview (assets/preview.png).
"""

import os
import json
from PIL import Image, ImageDraw

def slice_assets():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(script_dir)
    assets_dir = os.path.join(root_dir, 'assets')
    sprites_dir = os.path.join(assets_dir, 'sprites')
    os.makedirs(sprites_dir, exist_ok=True)

    sheet_path = os.path.join(assets_dir, 'spritesheet.png')
    if not os.path.exists(sheet_path):
        raise FileNotFoundError(f"Spritesheet not found at {sheet_path}")

    sheet = Image.open(sheet_path).convert('RGBA')
    sheet_w, sheet_h = sheet.size

    # List of section label pills to erase so they never appear in any sprite:
    label_pills = [
        (10, 8, 175, 42),      # Character (Chef)
        (12, 100, 70, 135),    # Idle
        (12, 238, 72, 274),    # Walk
        (12, 365, 70, 401),    # Run
        (10, 494, 86, 528),    # Interact
        (10, 628, 72, 662),    # Other
        (525, 8, 645, 43),     # Customers
        (945, 10, 1135, 46),   # Restaurant / Place
        (825, 385, 995, 415),  # Interior / Tileset
        (6, 745, 275, 782),    # Environment / Backgrounds
        (972, 755, 1152, 790), # Food & UI Elements
    ]

    clean_sheet = sheet.copy()
    for lx0, ly0, lx1, ly1 in label_pills:
        for py in range(max(0, ly0), min(sheet_h, ly1 + 1)):
            for px in range(max(0, lx0), min(sheet_w, lx1 + 1)):
                clean_sheet.putpixel((px, py), (0, 0, 0, 0))

    def get_bbox_in_region(region, alpha_threshold=25):
        rx0, ry0, rx1, ry1 = region
        min_x, min_y = sheet_w, sheet_h
        max_x, max_y = -1, -1
        found = False
        for y in range(max(0, ry0), min(sheet_h, ry1)):
            for x in range(max(0, rx0), min(sheet_w, rx1)):
                if clean_sheet.getpixel((x, y))[3] > alpha_threshold:
                    found = True
                    if x < min_x: min_x = x
                    if x > max_x: max_x = x
                    if y < min_y: min_y = y
                    if y > max_y: max_y = y
        return (min_x, min_y, max_x, max_y) if found else None

    # Regions defined in regions_data.py
    import regions_data
    sprite_search_regions, animation_groups = regions_data.get_regions_and_groups()

    raw_bboxes = {}
    for name, region in sprite_search_regions.items():
        bbox = get_bbox_in_region(region)
        raw_bboxes[name] = region if bbox is None else bbox

    group_baselines = {}
    for group_name, members in animation_groups.items():
        group_baselines[group_name] = max(raw_bboxes[m][3] for m in members)

    atlas = {}
    extracted_images = {}
    padding = 2

    for name, bbox in raw_bboxes.items():
        min_x, min_y, max_x, max_y = bbox
        shared_baseline = None
        for gname, members in animation_groups.items():
            if name in members:
                shared_baseline = group_baselines[gname]
                break

        crop_left = max(0, min_x - padding)
        crop_top = max(0, min_y - padding)
        crop_right = min(sheet_w, max_x + padding + 1)
        crop_bottom = min(sheet_h, (shared_baseline if shared_baseline is not None else max_y) + padding + 1)

        sprite_img = clean_sheet.crop((crop_left, crop_top, crop_right, crop_bottom))
        extracted_images[name] = sprite_img

        sprite_filename = f"{name}.png"
        sprite_img.save(os.path.join(sprites_dir, sprite_filename), "PNG")

        atlas[name] = {
            'file': f"assets/sprites/{sprite_filename}",
            'source_rect': [crop_left, crop_top, crop_right - crop_left, crop_bottom - crop_top],
            'size': [sprite_img.width, sprite_img.height],
            'baseline': (shared_baseline - crop_top) if shared_baseline is not None else (sprite_img.height - padding)
        }

    with open(os.path.join(assets_dir, 'atlas.json'), 'w', encoding='utf-8') as f:
        json.dump(atlas, f, indent=2)
    print(f"Saved atlas.json with {len(atlas)} sprites.")

    from slice_regions import create_preview
    create_preview(extracted_images, os.path.join(assets_dir, 'preview.png'))

if __name__ == '__main__':
    slice_assets()
