"""
tools/regions_data.py
Search regions and animation groups for asset slicing.
"""

def get_regions_and_groups():
    sprite_search_regions = {
        # Chef Idle (4 frames)
        'chef_idle_0': (85, 40, 180, 192),
        'chef_idle_1': (190, 35, 285, 192),
        'chef_idle_2': (290, 35, 385, 192),
        'chef_idle_3': (390, 35, 480, 192),

        # Chef Walk (4 frames)
        'chef_walk_0': (88, 198, 180, 338),
        'chef_walk_1': (192, 194, 280, 338),
        'chef_walk_2': (288, 192, 385, 338),
        'chef_walk_3': (395, 190, 485, 338),

        # Chef Run (4 frames)
        'chef_run_0': (92, 345, 182, 470),
        'chef_run_1': (192, 338, 282, 470),
        'chef_run_2': (295, 340, 388, 470),
        'chef_run_3': (398, 338, 492, 470),

        # Chef Interact (4 frames: neutral, pointing with "!", grabbing, holding burger)
        'chef_interact_neutral': (75, 478, 185, 611),
        'chef_interact_pointing': (188, 475, 288, 611),
        'chef_interact_grabbing': (294, 478, 380, 611),
        'chef_interact_holding_burger': (388, 470, 520, 611),

        # Chef Other (5 frames: happy/sparkle, blush, carrying burger, spatula, dizzy)
        'chef_other_happy': (75, 612, 188, 744),
        'chef_other_blush': (192, 615, 280, 744),
        'chef_other_carry': (282, 612, 380, 744),
        'chef_other_spatula': (390, 610, 492, 744),
        'chef_other_dizzy': (493, 610, 580, 744),

        # Customers (8 characters)
        'customer_0': (530, 55, 628, 202),   # red cap boy
        'customer_1': (628, 52, 726, 202),   # brown-hair girl
        'customer_2': (730, 42, 820, 202),   # glasses boy
        'customer_3': (830, 50, 925, 202),   # gray-hair grandma
        'customer_4': (532, 215, 624, 376),  # dark-skinned boy
        'customer_5': (624, 222, 728, 376),  # blonde girl sunglasses
        'customer_6': (736, 222, 826, 376),  # blue cap boy backpack
        'customer_7': (828, 226, 924, 376),  # dark-hair yellow dress

        # Restaurant Exterior
        'restaurant_exterior': (930, 14, 1525, 365),

        # Interior Tileset & Furniture
        'restaurant_interior': (740, 412, 1242, 742),
        'furniture_sofa_red': (1268, 402, 1392, 472),
        'furniture_booth_orange': (1400, 405, 1522, 460),
        'furniture_chair_red_1': (1278, 488, 1332, 555),
        'furniture_chair_red_2': (1345, 486, 1404, 548),
        'furniture_table_round_large': (1426, 474, 1522, 542),
        'furniture_table_round_1': (1272, 562, 1344, 618),
        'furniture_table_round_2': (1350, 548, 1428, 610),
        'furniture_table_wood': (1435, 545, 1520, 610),
        'furniture_plant': (1276, 636, 1330, 718),
        'furniture_stove_kitchen': (1330, 614, 1476, 748),
        'furniture_framed_burger': (1465, 614, 1525, 678),
        'furniture_prep_cart': (1478, 684, 1526, 748),

        # 3 Backgrounds
        'bg_city': (10, 780, 350, 1000),
        'bg_park': (352, 780, 630, 1000),
        'bg_town': (635, 778, 970, 1000),

        # Food items
        'food_burger': (975, 800, 1068, 885),
        'food_fries': (1070, 792, 1136, 874),
        'food_soda': (1140, 780, 1192, 868),
        'food_milkshake': (1198, 776, 1258, 872),
        'food_lettuce': (980, 884, 1056, 940),
        'food_tomato': (1055, 882, 1122, 937),
        'food_cheese': (1122, 876, 1198, 937),
        'food_patty': (1196, 875, 1264, 930),
        'food_bun_top': (988, 938, 1078, 998),
        'food_bun_middle': (1080, 936, 1170, 997),
        'food_bun_bottom': (1172, 935, 1264, 996),

        # UI items
        'ui_coin': (1305, 782, 1354, 832),
        'ui_star': (1356, 780, 1410, 832),
        'ui_heart': (1414, 780, 1476, 836),
        'ui_clock': (1478, 780, 1528, 834),
        'ui_check': (1303, 842, 1356, 889),
        'ui_x': (1360, 843, 1408, 890),
        'ui_pause': (1418, 842, 1470, 892),
        'ui_play': (1478, 842, 1528, 891),
        'ui_order_bubble': (1303, 894, 1408, 967),
        'ui_speech_bubble': (1412, 895, 1528, 965),
        'ui_progress_bar': (1302, 963, 1454, 999),
    }

    animation_groups = {
        'chef_idle': ['chef_idle_0', 'chef_idle_1', 'chef_idle_2', 'chef_idle_3'],
        'chef_walk': ['chef_walk_0', 'chef_walk_1', 'chef_walk_2', 'chef_walk_3'],
        'chef_run': ['chef_run_0', 'chef_run_1', 'chef_run_2', 'chef_run_3'],
        'chef_interact': ['chef_interact_neutral', 'chef_interact_pointing', 'chef_interact_grabbing', 'chef_interact_holding_burger'],
        'chef_other': ['chef_other_happy', 'chef_other_blush', 'chef_other_carry', 'chef_other_spatula', 'chef_other_dizzy'],
        'customers_row1': ['customer_0', 'customer_1', 'customer_2', 'customer_3'],
        'customers_row2': ['customer_4', 'customer_5', 'customer_6', 'customer_7'],
    }

    return sprite_search_regions, animation_groups
