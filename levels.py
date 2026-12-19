"""
levels.py
Per-level configuration for levels 1-60 in Burger-Assembly Master.
Generates balanced difficulty ramps, goals, star thresholds, and ingredient tiers.
"""

def level_config(n):
    n = max(1, min(60, n))
    is_boss = (n % 10 == 0)

    # Goal rotation: 0 = serve N customers, 1 = reach X score, 2 = serve N VIPs, 3 = combo of N
    goal_types = ["serve_customers", "score", "vip", "combo"]
    gt = goal_types[(n - 1) % len(goal_types)]

    if gt == "serve_customers":
        val = 6 + int(n * 0.35)
        if is_boss:
            val += 6
        goal_desc = f"Serve {val} Customers"
    elif gt == "score":
        val = 400 + n * 180
        if is_boss:
            val += 1500
        goal_desc = f"Reach {val} Score"
    elif gt == "vip":
        val = 2 + int(n * 0.12)
        if is_boss:
            val += 3
        goal_desc = f"Serve {val} VIPs"
    else: # combo
        val = 3 + min(7, n // 8)
        if is_boss:
            val = min(10, val + 2)
        goal_desc = f"Reach Combo x{val}"

    # Max customers active at once (grows from 1 to 3 by level ~20)
    max_customers = 1 if n <= 3 else (2 if n <= 12 else 3)
    if is_boss:
        max_customers = 3

    # Spawn interval (seconds between customers)
    spawn_interval = max(2.5, 6.0 - 0.05 * n)
    if is_boss:
        spawn_interval = max(2.2, spawn_interval - 0.5)

    # Patience multiplier (shrinks gradually, never below ~50%)
    patience_multiplier = max(0.5, 1.4 - 0.012 * n)
    if is_boss:
        patience_multiplier = max(0.45, patience_multiplier - 0.1)

    # Max ingredients in burger (grows from 3 to max capacity 6)
    max_ingredients = 4 if n <= 5 else (5 if n <= 15 else 6)

    # Ingredient tier (unlocks ingredients progressively)
    # Tier 0: bun_bottom, patty, cheese, bun_top
    # Tier 1: adds lettuce
    # Tier 2: adds tomato
    ingredient_tier = 0 if n < 6 else (1 if n < 15 else 2)

    # VIP chance (grows after level 10)
    vip_chance = 0.0 if n <= 10 else min(0.35, 0.05 + 0.005 * (n - 10))
    if is_boss:
        vip_chance = 0.4
    if gt == "vip":
        # "Serve N VIPs" levels need VIPs to actually show up (base chance is 0 before level 11)
        vip_chance = max(vip_chance, 0.5)

    # Hearts
    hearts = 3

    return {
        "level": n,
        "is_boss": is_boss,
        "goal_type": gt,
        "goal_value": val,
        "goal_desc": goal_desc,
        "max_customers": max_customers,
        "spawn_interval": spawn_interval,
        "patience_multiplier": patience_multiplier,
        "max_ingredients": max_ingredients,
        "ingredient_tier": ingredient_tier,
        "vip_chance": vip_chance,
        "hearts": hearts,
    }
def get_level_config(n):
    return level_config(n)

REGIONS = [
    {
        "id": 1,
        "name": "Beginner Kitchen",
        "levels": range(1, 11),
        "bg": "bg_town",
        "color": (90, 180, 110),
        "desc": "Cozy kitchen, warm colors, and beginner orders."
    },
    {
        "id": 2,
        "name": "Busy Burger Shop",
        "levels": range(11, 21),
        "bg": "bg_park",
        "color": (80, 150, 210),
        "desc": "Busy restaurant counters and faster customers."
    },
    {
        "id": 3,
        "name": "Advanced Kitchen",
        "levels": range(21, 31),
        "bg": "bg_city",
        "color": (160, 100, 220),
        "desc": "Professional kitchen environment with complex burgers."
    },
    {
        "id": 4,
        "name": "Rush Hour",
        "levels": range(31, 41),
        "bg": "bg_town",
        "color": (230, 140, 70),
        "desc": "Crowded restaurant and high-speed challenges."
    },
    {
        "id": 5,
        "name": "Master Chef",
        "levels": range(41, 51),
        "bg": "bg_park",
        "color": (220, 80, 90),
        "desc": "Premium restaurant with strict timing requirements."
    },
    {
        "id": 6,
        "name": "Burger Champion",
        "levels": range(51, 61),
        "bg": "bg_city",
        "color": (255, 215, 0),
        "desc": "Championship arena! The ultimate burger test."
    },
]

def get_region_for_level(lvl):
    for r in REGIONS:
        if lvl in r["levels"]:
            return r
    return REGIONS[0]

