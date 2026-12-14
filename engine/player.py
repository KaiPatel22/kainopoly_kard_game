from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# Number of properties required to complete a full set for each color.
SET_SIZES: dict[str, int] = {
    "brown": 2,
    "light_blue": 3,
    "pink": 3,
    "orange": 3,
    "red": 3,
    "yellow": 3,
    "green": 3,
    "dark_blue": 2,
    "railroad": 4,
    "utility": 2,
}


def _serialize_card(card: Any) -> Any:
    if hasattr(card, "to_dict"):
        return card.to_dict()
    return card


@dataclass
class PropertySet:
    color: str
    cards: list[Any] = field(default_factory=list)
    house: Any | None = None
    hotel: Any | None = None

    @property
    def required_size(self) -> int:
        return SET_SIZES[self.color]

    @property
    def is_complete(self) -> bool:
        return len(self.cards) >= self.required_size

    @property
    def is_empty(self) -> bool:
        return not self.cards and self.house is None and self.hotel is None

    def all_cards(self) -> list[Any]:
        result = list(self.cards)
        if self.house is not None:
            result.append(self.house)
        if self.hotel is not None:
            result.append(self.hotel)
        return result

    def total_value(self) -> int:
        return sum(getattr(card, "value", 0) for card in self.all_cards())

    def to_dict(self) -> dict[str, Any]:
        return {
            "color": self.color,
            "cards": [_serialize_card(c) for c in self.cards],
            "house": _serialize_card(self.house) if self.house is not None else None,
            "hotel": _serialize_card(self.hotel) if self.hotel is not None else None,
            "is_complete": self.is_complete,
        }


class Player:
    MAX_CARDS_IN_HAND = 7
    SETS_TO_WIN = 3

    def __init__(self, player_id: str, name: str) -> None:
        self.id: str = player_id
        self.name: str = name
        self.connected: bool = True

        self.hand: list[Any] = []
        self.bank: list[Any] = []
        self.property_sets: list[PropertySet] = []

    # --- Hand helpers ---

    def add_to_hand(self, card: Any) -> None:
        self.hand.append(card)

    def get_card_in_hand(self, card_id: str) -> Any | None:
        for card in self.hand:
            if getattr(card, "id", None) == card_id:
                return card
        return None

    def remove_from_hand(self, card_id: str) -> Any:
        for i, card in enumerate(self.hand):
            if getattr(card, "id", None) == card_id:
                return self.hand.pop(i)
        raise ValueError(f"Card {card_id!r} not found in {self.name}'s hand.")

    def needs_to_discard(self) -> bool:
        return len(self.hand) > self.MAX_CARDS_IN_HAND

    # --- Bank helpers ---

    def add_to_bank(self, card: Any) -> None:
        self.bank.append(card)

    def remove_from_bank(self, card_id: str) -> Any:
        for i, card in enumerate(self.bank):
            if getattr(card, "id", None) == card_id:
                return self.bank.pop(i)
        raise ValueError(f"Card {card_id!r} not found in {self.name}'s bank.")

    def bank_total(self) -> int:
        return sum(getattr(card, "value", 0) for card in self.bank)

    # --- Property helpers ---

    def add_property(self, card: Any, color: str) -> PropertySet:
        if color not in SET_SIZES:
            raise ValueError(f"Unknown property color: {color!r}")

        # Place into an existing incomplete set of this color if available.
        for prop_set in self.property_sets:
            if prop_set.color == color and not prop_set.is_complete:
                prop_set.cards.append(card)
                return prop_set

        new_set = PropertySet(color=color, cards=[card])
        self.property_sets.append(new_set)
        return new_set

    def remove_property_card(self, card_id: str) -> Any:
        for prop_set in self.property_sets:
            for i, card in enumerate(prop_set.cards):
                if getattr(card, "id", None) == card_id:
                    removed = prop_set.cards.pop(i)
                    self._cleanup_empty_sets()
                    return removed
            if prop_set.house is not None and getattr(prop_set.house, "id", None) == card_id:
                removed = prop_set.house
                prop_set.house = None
                self._cleanup_empty_sets()
                return removed
            if prop_set.hotel is not None and getattr(prop_set.hotel, "id", None) == card_id:
                removed = prop_set.hotel
                prop_set.hotel = None
                self._cleanup_empty_sets()
                return removed
        raise ValueError(f"Card {card_id!r} not found in {self.name}'s properties.")

    def add_property_set(self, prop_set: PropertySet) -> None:
        """Add an entire property set (e.g., via Deal Breaker)."""
        self.property_sets.append(prop_set)

    def remove_property_set(self, prop_set: PropertySet) -> PropertySet:
        """Remove an entire property set (e.g., via Deal Breaker)."""
        self.property_sets.remove(prop_set)
        return prop_set

    def _cleanup_empty_sets(self) -> None:
        self.property_sets = [s for s in self.property_sets if not s.is_empty]

    # --- Assets & win condition ---

    def complete_sets(self) -> list[PropertySet]:
        return [s for s in self.property_sets if s.is_complete]

    def complete_set_colors(self) -> set[str]:
        return {s.color for s in self.property_sets if s.is_complete}

    def has_won(self) -> bool:
        return len(self.complete_set_colors()) >= self.SETS_TO_WIN

    def total_assets_value(self) -> int:
        return self.bank_total() + sum(s.total_value() for s in self.property_sets)

    def has_any_assets(self) -> bool:
        return bool(self.bank) or any(not s.is_empty for s in self.property_sets)

    # --- Serialization ---

    def to_dict(self, include_hand: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "connected": self.connected,
            "hand_count": len(self.hand),
            "bank": [_serialize_card(c) for c in self.bank],
            "bank_total": self.bank_total(),
            "property_sets": [s.to_dict() for s in self.property_sets],
            "complete_set_count": len(self.complete_set_colors()),
        }
        if include_hand:
            data["hand"] = [_serialize_card(c) for c in self.hand]
        return data
