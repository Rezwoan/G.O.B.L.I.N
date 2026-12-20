import cv2

from modules import walls


class Frame:  # a device stand-in that only serves one saved frame
    def __init__(self, name):
        self.f = cv2.imread(f"tests/frames/{name}.jpg")

    def frame(self):
        return self.f


def near(p, xy, tol=60):
    return abs(p[0] - xy[0]) < tol and abs(p[1] - xy[1]) < tol


def test_normal_bar_has_more_and_pay_buttons():
    b = walls.bar_buttons(Frame("walls_bar_normal"))
    assert near(b["more"], (908, 763)) and near(b["gold"], (492, 954)) and near(b["elixir"], (703, 953))


def test_few_walls_bar_has_only_add1_and_gold_is_top_right():
    b = walls.bar_buttons(Frame("walls_bar_few"))
    assert "add10" not in b and near(b["add1"], (699, 766)) and near(b["gold"], (911, 765)) and near(b["elixir"], (597, 954))


def test_many_walls_bar_has_add10_and_add1():
    b = walls.bar_buttons(Frame("walls_bar_many"))
    assert near(b["add10"], (698, 767)) and near(b["add1"], (907, 766)) and near(b["gold"], (493, 954))
