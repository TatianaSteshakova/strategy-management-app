"""Мелкие помощники для денежных и процентных расчётов.

Всё считаем через Decimal: с float на деньгах получаются копейки
вида 0.30000000000000004.
"""
from decimal import ROUND_HALF_UP, Decimal

ZERO = Decimal("0")
HUNDRED = Decimal("100")
_TWO_PLACES = Decimal("0.01")


def to_decimal(value):
    if isinstance(value, Decimal):
        return value
    if isinstance(value, float):
        # через строку, иначе тянется двоичная погрешность
        return Decimal(str(value))
    return Decimal(value)


def decimals_to_str(obj):
    """Рекурсивно превращает Decimal в строки вида "32.00".

    Поля моделей DRF и так отдаёт строками (так не теряется точность),
    а рассчитанные значения без этого ушли бы в JSON числами с плавающей
    точкой. Чтобы весь API был единообразным, приводим их к строкам.
    """
    if isinstance(obj, Decimal):
        return format(obj, "f")
    if isinstance(obj, dict):
        return {key: decimals_to_str(val) for key, val in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [decimals_to_str(val) for val in obj]
    return obj


def round2(value):
    """Округление до копеек: 2.345 -> 2.35 (а не банковское 2.34)."""
    return to_decimal(value).quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)
