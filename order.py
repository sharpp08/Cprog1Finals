"""
order.py
An Order is a sequence of ingredient names a customer wants, e.g.
["bun_bottom", "patty", "cheese", "lettuce", "tomato", "bun_top"].
"""

import random

# ingredients that can appear in orders, by level (levels add more)
INGREDIENT_TIERS = [
    ["bun_bottom", "patty", "bun_top"],                              # level 1
    ["bun_bottom", "patty", "cheese", "bun_top"],                    # level 2
    ["bun_bottom", "patty", "cheese", "lettuce", "bun_top"],         # level 3
    ["bun_bottom", "patty", "cheese", "lettuce", "tomato", "bun_top"],# level 4+
]

INGREDIENT_SPRITE = {
    "bun_bottom": "food_bun_bottom",
    "bun_middle": "food_bun_middle",
    "bun_top": "food_bun_top",
    "patty": "food_patty",
    "cheese": "food_cheese",
    "lettuce": "food_lettuce",
    "tomato": "food_tomato",
}
INGREDIENT_NAMES = list(INGREDIENT_SPRITE.keys())


INGREDIENT_KEY = {  # number-key shortcuts
    "1": "bun_bottom", "2": "patty", "3": "cheese",
    "4": "lettuce", "5": "tomato", "6": "bun_top",
}


class Order:
    def __init__(self, level, max_ingredients):
        tier = min(INGREDIENT_TIERS, key=lambda t: abs(INGREDIENT_TIERS.index(t) - (level - 1)))
        tier = INGREDIENT_TIERS[min(level - 1, len(INGREDIENT_TIERS) - 1)]
        # always start with bottom bun, end with top bun, fill middle randomly
        n = random.randint(3, max(3, max_ingredients))
        middle_pool = tier[1:-1]
        middle = [random.choice(middle_pool) for _ in range(n - 2)]
        self.ingredients = [tier[0]] + middle + [tier[-1]]

    def score_against(self, built):
        """
        Compare built stack (list, bottom-up) with this order.
        correct:   all match            -> 1.0
        close:     <= 1 mistake, same length -> 0.5
        wrong:     otherwise            -> 0.0
        """
        if built == self.ingredients:
            return "correct"
        if (len(built) == len(self.ingredients) and
                sum(1 for a, b in zip(built, self.ingredients) if a != b) <= 1):
            return "close"
        return "wrong"
