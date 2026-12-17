"""
burger.py
The burger the player is assembling: a stack of ingredient names (bottom-up).
"""

from order import INGREDIENT_KEY, INGREDIENT_NAMES


class Burger:
    """Mutable ingredient stack the player builds and serves."""

    def __init__(self, max_height=9):
        self.stack = []
        self.max_height = max_height

    @property
    def empty(self):
        return len(self.stack) == 0

    @property
    def full(self):
        return len(self.stack) >= self.max_height

    def add(self, ingredient):
        if not self.full and ingredient in INGREDIENT_NAMES:
            self.stack.append(ingredient)
            return True
        return False

    def add_from_key(self, key):
        ingredient = INGREDIENT_KEY.get(key)
        if ingredient:
            return self.add(ingredient)
        return False

    def undo(self):
        """Remove the top ingredient (Backspace shortcut)."""
        if self.stack:
            self.stack.pop()
            return True
        return False

    def clear(self):
        self.stack = []

    def serve_and_reset(self):
        served = list(self.stack)
        self.stack = []
        return served

    def list(self):
        return list(self.stack)

