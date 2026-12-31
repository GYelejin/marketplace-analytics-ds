from collections.abc import Callable
from dataclasses import dataclass
from functools import wraps
from typing import Concatenate

from reporting import ReportRow


def require_non_negative_int[T, **P](
    func: Callable[Concatenate[T, int, P], None],
) -> Callable[Concatenate[T, int, P], None]:
    """Validate that the assigned counter value is a non-negative int (excluding bool)."""

    @wraps(func)
    def wrapper(self: T, value: int, *args: P.args, **kwargs: P.kwargs) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{func.__name__} must be an integer")
        if value < 0:
            raise ValueError(f"{func.__name__} must be non-negative")
        func(self, value, *args, **kwargs)

    return wrapper


@dataclass(frozen=True)
class Product:
    id: int
    title: str
    category: str


@dataclass(eq=False)
class Event:
    event_id: int
    product_id: int
    event_type: str

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Event):
            return NotImplemented
        return self.event_id == other.event_id

    def __hash__(self) -> int:
        return hash(self.event_id)


@dataclass
class ProductStats:
    product: Product
    _views: int = 0
    _favorites: int = 0
    _orders: int = 0

    @property
    def views(self) -> int:
        return self._views

    @views.setter
    @require_non_negative_int
    def views(self, value: int) -> None:
        self._views = value

    @property
    def favorites(self) -> int:
        return self._favorites

    @favorites.setter
    @require_non_negative_int
    def favorites(self, value: int) -> None:
        self._favorites = value

    @property
    def orders(self) -> int:
        return self._orders

    @orders.setter
    @require_non_negative_int
    def orders(self, value: int) -> None:
        self._orders = value

    @property
    def favorite_rate(self) -> float:
        if self._views == 0:
            return 0.0
        return self._favorites / self._views

    @property
    def order_rate(self) -> float:
        if self._views == 0:
            return 0.0
        return self._orders / self._views

    def has_min_views(self, min_views: int) -> bool:
        return self._views >= min_views

    def to_row(self) -> ReportRow:
        return {
            "product_id": self.product.id,
            "title": self.product.title,
            "category": self.product.category,
            "views": self._views,
            "favorites": self._favorites,
            "orders": self._orders,
            "favorite_rate": round(self.favorite_rate, 4),
            "order_rate": round(self.order_rate, 4),
        }

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, ProductStats):
            return NotImplemented
        if self.order_rate != other.order_rate:
            return self.order_rate > other.order_rate
        return self.product.id < other.product.id

    def __repr__(self) -> str:
        return (
            f"ProductStats(id={self.product.id}, views={self._views}, "
            f"favorites={self._favorites}, orders={self._orders}, "
            f"order_rate={self.order_rate:.4f})"
        )


def parse_positive_int(raw: object) -> int | None:
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw if raw > 0 else None
    if isinstance(raw, str):
        stripped = raw.strip()
        if not stripped:
            return None
        try:
            value = int(stripped)
        except ValueError:
            return None
        return value if value > 0 else None
    return None
