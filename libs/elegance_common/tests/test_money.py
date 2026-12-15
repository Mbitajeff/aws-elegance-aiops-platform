import pytest

from elegance_common.money import format_kes, line_total


@pytest.mark.parametrize(
    "amount,text", [(0, "KSh 0"), (950, "KSh 950"), (4500, "KSh 4,500"), (1250000, "KSh 1,250,000"), (-300, "-KSh 300")]
)
def test_format_kes(amount, text):
    assert format_kes(amount) == text


@pytest.mark.parametrize("bad", [4500.0, "4500", True, None])
def test_format_rejects_non_int(bad):
    with pytest.raises(TypeError):
        format_kes(bad)


def test_line_total():
    assert line_total(4500, 3) == 13500
    with pytest.raises(ValueError):
        line_total(-1, 2)


def test_delivery_fee_threshold():
    from elegance_common.money import delivery_fee

    assert delivery_fee(0) == 0
    assert delivery_fee(9999) == 350
    assert delivery_fee(10000) == 0
