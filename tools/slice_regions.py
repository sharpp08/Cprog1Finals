"""
tools/slice_regions.py
Contact sheet preview generator for sliced sprites.
"""
from PIL import Image, ImageDraw
import regions_data

def create_preview(images_dict, output_path):
    _, _ = regions_data.get_regions_and_groups()
    categories = [
        ("Chef Idle & Walk", ['chef_idle_0', 'chef_idle_1', 'chef_idle_2', 'chef_idle_3', 'chef_walk_0', 'chef_walk_1', 'chef_walk_2', 'chef_walk_3']),
        ("Chef Run & Interact", ['chef_run_0', 'chef_run_1', 'chef_run_2', 'chef_run_3', 'chef_interact_neutral', 'chef_interact_pointing', 'chef_interact_grabbing', 'chef_interact_holding_burger']),
        ("Chef Other", ['chef_other_happy', 'chef_other_blush', 'chef_other_carry', 'chef_other_spatula', 'chef_other_dizzy']),
        ("Customers", ['customer_0', 'customer_1', 'customer_2', 'customer_3', 'customer_4', 'customer_5', 'customer_6', 'customer_7']),
        ("Food & UI", ['food_burger', 'food_fries', 'food_soda', 'food_milkshake', 'food_lettuce', 'food_tomato', 'food_cheese', 'food_patty', 'food_bun_top', 'food_bun_middle', 'food_bun_bottom', 'ui_coin', 'ui_star', 'ui_heart', 'ui_clock', 'ui_check', 'ui_x', 'ui_pause', 'ui_play', 'ui_order_bubble', 'ui_speech_bubble', 'ui_progress_bar']),
        ("Furniture", ['furniture_sofa_red', 'furniture_booth_orange', 'furniture_chair_red_1', 'furniture_chair_red_2', 'furniture_table_round_large', 'furniture_table_round_1', 'furniture_table_round_2', 'furniture_table_wood', 'furniture_plant', 'furniture_stove_kitchen', 'furniture_framed_burger', 'furniture_prep_cart']),
        ("Backgrounds & Restaurant", ['bg_city', 'bg_park', 'bg_town', 'restaurant_exterior', 'restaurant_interior'])
    ]

    preview_w = 1600
    preview_h = 2400
    preview = Image.new('RGBA', (preview_w, preview_h), (35, 39, 45, 255))
    draw = ImageDraw.Draw(preview)

    tile_size = 16
    for ty in range(0, preview_h, tile_size):
        for tx in range(0, preview_w, tile_size):
            if (tx // tile_size + ty // tile_size) % 2 == 0:
                draw.rectangle([tx, ty, tx + tile_size - 1, ty + tile_size - 1], fill=(45, 49, 56, 255))

    curr_y = 20
    for cat_title, sprite_names in categories:
        draw.text((20, curr_y), cat_title, fill=(255, 220, 100, 255))
        curr_y += 30

        curr_x = 20
        row_max_h = 0
        for sname in sprite_names:
            if sname not in images_dict:
                continue
            img = images_dict[sname]

            disp_img = img
            if img.width > 350 or img.height > 250:
                scale = min(350.0 / img.width, 250.0 / img.height)
                new_w = max(1, int(img.width * scale))
                new_h = max(1, int(img.height * scale))
                disp_img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

            if curr_x + disp_img.width > preview_w - 20:
                curr_x = 20
                curr_y += row_max_h + 30
                row_max_h = 0

            draw.rectangle([curr_x - 1, curr_y - 1, curr_x + disp_img.width, curr_y + disp_img.height], outline=(70, 80, 95, 255))
            preview.paste(disp_img, (curr_x, curr_y), disp_img)
            draw.text((curr_x, curr_y + disp_img.height + 4), sname, fill=(200, 200, 200, 255))

            row_max_h = max(row_max_h, disp_img.height + 20)
            curr_x += disp_img.width + 20

        curr_y += row_max_h + 35

    preview = preview.crop((0, 0, preview_w, curr_y + 40))
    preview.save(output_path, "PNG")
    print(f"Saved preview contact sheet to {output_path}")
