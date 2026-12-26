"""tests/cart_size_check.py catches an old cart on a page: python -m pytest -q tests/cart_size_test.py"""
import pytest
from cart_size_check import problems

CART = ([[759.7, 554.0, 867.7], [760, 560, 875]], 22.51, 23.0, 192.0)


@pytest.mark.parametrize("text", [
    "Size | 645 x 540 x 851 mm", "0.645 × 0.54 × 0.85 m", "17.0 kg empty", "| Weight, empty | 21.9 kg |", "The empty cart is 21.9 kg.", "limit 22.0 kg", "a limit of 22 kg",
    "| Drive wheels | 200 mm |", "Drive wheels: goBILDA, 200 mm", "200 mm driven wheels",
])
def test_an_old_number_is_found(text):
    assert len(problems(text, *CART)) == 1


@pytest.mark.parametrize("text", [
    "760 x 554 x 868 mm", "0.760 × 0.554 × 0.868 m", "760 x 560 x 875 mm limit", "22.5 kg empty, limit 23.0 kg", "The empty cart is 22.51 kg.", "limit 23.0 kg empty",
    "192 mm drive wheels", "Drive wheels | 192 mm goBILDA (200 mm pneumatic until 24 Dec)", 'It said "17.0 kg empty" before.',
    "a box of 400 x 300 x 220 mm", "5 kg of cargo",
])
def test_right_past_and_unrelated_numbers_pass(text):
    assert problems(text, *CART) == []


def test_the_line_of_the_number_is_given():
    assert problems("One.\n\nIt is\n17 kg empty.", *CART)[0][0] == 4
