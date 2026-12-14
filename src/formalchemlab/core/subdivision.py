"""Adaptive midpoint subdivision with an exact finite partition check."""

from collections.abc import Callable, Iterable
from fractions import Fraction
from itertools import combinations
from math import prod

from .intervals import Interval, parse_rat

Box = dict[str, Interval]


def verify_box_cover(parent_box: Box, sub_boxes: Iterable[dict]) -> bool:
    """Accept boxes or cover records. Shared faces are allowed, interior overlap is not."""
    if not isinstance(parent_box, dict) or not all(
        isinstance(iv, Interval) for iv in parent_box.values()
    ):
        return False
    axes = [key for key, iv in parent_box.items() if iv.width() > 0]

    def volume(box):
        # Relative volume ignores fixed axes. A point has relative volume one.
        return prod((box[key].width() for key in axes), start=Fraction(1))

    boxes = []
    for item in sub_boxes:
        if not isinstance(item, dict):
            return False
        box = item["box"] if isinstance(item.get("box"), dict) else item
        if box.keys() != parent_box.keys() or any(
            not isinstance(iv, Interval) or not parent_box[key].contains(iv)
            for key, iv in box.items()
        ):
            return False
        if volume(box) == 0:
            return False
        boxes.append(box)

    # A finite union of closed sub-boxes is closed. Any missing point would
    # leave a relatively open gap of positive volume in the parent.
    if sum(map(volume, boxes)) != volume(parent_box):
        return False
    for left, right in combinations(boxes, 2):
        if all(left[k].lo < right[k].hi and right[k].lo < left[k].hi for k in axes):
            return False
    return True


def subdivide_enclosure(
    eval_fn: Callable[[Box], Interval],
    box: Box,
    max_boxes: int = 32,
    target_width: Fraction | None = None,
) -> tuple[Interval, list[dict]]:
    """Bisect the widest output until each leaf meets the width goal or budget."""
    if type(max_boxes) is not int or max_boxes < 1:
        raise ValueError("max_boxes must be a positive integer")
    if target_width is not None:
        target_width = parse_rat(target_width)
        if target_width < 0:
            raise ValueError("target_width must be nonnegative")

    def evaluate(sub_box):
        enclosure = eval_fn(sub_box)
        if not isinstance(enclosure, Interval):
            raise TypeError("eval_fn must return an Interval")
        return {"box": sub_box, "enclosure": enclosure}

    axes = sorted(key for key, iv in box.items() if iv.width() > 0)
    leaves = [evaluate(box.copy())]
    while axes and len(leaves) < max_boxes:
        index = max(range(len(leaves)), key=lambda i: leaves[i]["enclosure"].width())
        parent = leaves[index]["box"]
        width = leaves[index]["enclosure"].width()
        if width == 0 or (target_width is not None and width <= target_width):
            break

        def trial(key):
            iv = parent[key]
            mid = iv.midpoint()
            left = evaluate({**parent, key: Interval(iv.lo, mid)})
            right = evaluate({**parent, key: Interval(mid, iv.hi)})
            # Finite change in output width for a 50% change in input width.
            # Averaging both children accounts for repeated variable use.
            gain = width - (left["enclosure"].width() + right["enclosure"].width()) / 2
            return (gain, iv.width()), (left, right)

        _, children = max(map(trial, axes), key=lambda result: result[0])
        leaves[index:index + 1] = children

    if not verify_box_cover(box, leaves):
        raise ValueError("subdivision failed the exact partition check")
    hull = Interval(min(leaf["enclosure"].lo for leaf in leaves),
                    max(leaf["enclosure"].hi for leaf in leaves))
    return hull, leaves
