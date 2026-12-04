from decimal import Decimal

from common.numbers import round2, to_decimal


def test_round2_rounds_half_up():
    # банковское округление дало бы 2.34
    assert round2(Decimal("2.345")) == Decimal("2.35")


def test_float_noise_is_removed():
    assert round2(0.1 + 0.2) == Decimal("0.30")


def test_to_decimal_from_float_uses_string():
    assert to_decimal(0.1) == Decimal("0.1")


def test_to_decimal_keeps_decimal():
    value = Decimal("12.50")
    assert to_decimal(value) is value


def test_decimals_to_str_walks_nested_structures():
    from common.numbers import decimals_to_str
    source = {"a": Decimal("1.50"), "rows": [{"x": Decimal("2.00")}, None], "n": 3}
    assert decimals_to_str(source) == {"a": "1.50", "rows": [{"x": "2.00"}, None], "n": 3}


def test_decimals_to_str_has_no_exponent():
    from common.numbers import decimals_to_str
    assert decimals_to_str(Decimal("1E+2")) == "100"
