"""用神不上卦时的找法：现爻 → 变爻 → 日月 → 伏神，取到即止（规则清单 YS-04 至 YS-07）。"""
from liuyao.analysis import wangshuai
from liuyao.calendar import GAN, ZHI, FourPillars, GanZhi
from liuyao.reading import build_reading


def _gz(s: str) -> GanZhi:
    return GanZhi(GAN.index(s[0]), ZHI.index(s[1]))


def _fp(month: str, day: str, kong: tuple[str, str] = ("戌", "亥")) -> FourPillars:
    """构造测试用四柱（年/时取占位，只用到月/日/旬空）。"""
    return FourPillars(
        year=_gz("丙午"), month=_gz(month), day=_gz(day), hour=_gz("甲子"),
        xunkong=(ZHI.index(kong[0]), ZHI.index(kong[1])),
    )


def _caiyun(bits: str, moving: dict[int, str], fp: FourPillars) -> dict:
    return build_reading(category="财运", text="", bits=bits, moving=moving, four_pillars=fp)


def _has_fushen(r: dict) -> bool:
    return any(y["伏神"] is not None for y in r["primary"]["lines"])


def test_dun_to_tongren_takes_changed_line():
    """《卜筮正宗》遁之同人：初爻变出己卯妻财。乾宫无现爻妻财，变爻见用神，不必再查伏神。"""
    r = _caiyun("001111", {1: "老阴"}, _fp("丙子", "甲子"))
    ys = r["yongShen"]
    assert ys["来源"] == "变爻"
    assert (ys["positions"], ys["chosen"], ys["两现"], ys["伏藏"]) == ([], None, False, False)
    assert ys["候选"] == [{
        "变爻位": 1, "支": "卯", "wuXing": "木", "wangShuai": wangshuai("木", "水"),
        "得令": True, "得日": True, "月破": False, "旬空": False, "日冲": False,
    }]
    assert not _has_fushen(r)
    yong = r["assessment"]["用神"]
    assert (yong["liuQin"], yong["position"], yong["来源"], yong["变爻位"]) == ("妻财", None, "变爻", 1)
    assert "伏藏" not in yong and "relations" not in yong
    assert yong["wangShuai"] == ys["候选"][0]["wangShuai"]


def test_changed_line_wins_over_month():
    """变爻在日月之前（YS-04，负责人 2026-12-05 定）：月建寅木也是妻财，仍取变爻。"""
    r = _caiyun("001111", {1: "老阴"}, _fp("丙寅", "甲子"))
    assert r["yongShen"]["来源"] == "变爻"


def test_two_changed_lines_are_listed_not_chosen():
    """地山谦（兑宫）初、上爻动变山火贲，变出己卯、丙寅两处妻财：都列出，标两现，不取一。"""
    r = _caiyun("001000", {1: "老阴", 6: "老阴"}, _fp("丙子", "甲子"))
    ys = r["yongShen"]
    assert ys["来源"] == "变爻"
    assert [(c["变爻位"], c["支"]) for c in ys["候选"]] == [(1, "卯"), (6, "寅")]
    assert (ys["chosen"], ys["两现"], ys["伏藏"]) == (None, True, False)
    assert "用神" not in r["assessment"]
    assert {"原神", "忌神", "仇神"} <= set(r["assessment"])
    assert not _has_fushen(r)


def test_month_branch_as_yongshen():
    """现爻、变爻都没有妻财，月建寅木按乾宫配出妻财：以日月为用神（YS-06）。"""
    r = _caiyun("001111", {}, _fp("丙寅", "甲子"))
    ys = r["yongShen"]
    assert ys["来源"] == "日月"
    assert ys["候选"] == [{
        "日月": "月建", "支": "寅", "wuXing": "木", "wangShuai": "旺",
        "得令": True, "得日": True, "月破": False, "旬空": False, "日冲": False,
    }]
    assert (ys["chosen"], ys["两现"], ys["伏藏"]) == (None, False, False)
    assert r["assessment"]["用神"]["日月"] == "月建"
    assert not _has_fushen(r)


def test_month_and_day_both_listed_month_first():
    """月建寅、日辰卯都配出妻财：先月建、后日辰，标两现，不给用神一项。"""
    r = _caiyun("001111", {}, _fp("丙寅", "丁卯"))
    ys = r["yongShen"]
    assert [(c["日月"], c["支"]) for c in ys["候选"]] == [("月建", "寅"), ("日辰", "卯")]
    assert ys["两现"] is True
    assert "用神" not in r["assessment"]


def test_fushen_only_when_nothing_else():
    """现爻、变爻、日月都没有妻财，才取伏神（YS-07）。"""
    r = _caiyun("001111", {}, _fp("丙子", "甲子"))
    ys = r["yongShen"]
    assert (ys["来源"], ys["伏藏"], ys["候选"]) == ("伏神", True, [])
    assert _has_fushen(r)
    assert r["assessment"]["用神"]["伏藏"] is True


def test_visible_and_ying_sources_are_xianyao():
    """用神在现爻、或以应爻为纲时，来源记为现爻，候选为空。"""
    fp = _fp("丙子", "甲子")
    for category in ("财运", "方案占"):
        ys = build_reading(category=category, text="", bits="111111", moving={},
                           four_pillars=fp)["yongShen"]
        assert (ys["来源"], ys["候选"]) == ("现爻", [])
        assert ys["chosen"] is not None


def test_moving_without_hit_falls_to_day():
    """有动爻但没变出妻财，只有日辰卯木配出妻财：转取日月，候选只有日辰一处。"""
    r = _caiyun("001111", {2: "老阴"}, _fp("丙子", "丁卯"))
    ys = r["yongShen"]
    assert ys["来源"] == "日月"
    assert [(c["日月"], c["支"]) for c in ys["候选"]] == [("日辰", "卯")]
    assert r["assessment"]["用神"]["日月"] == "日辰"


def test_same_branch_month_and_day_listed_twice():
    """月建、日辰同为寅：原文月、日各自成立，照列两处并标两现。"""
    r = _caiyun("001111", {}, _fp("丙寅", "丙寅"))
    ys = r["yongShen"]
    assert [(c["日月"], c["支"]) for c in ys["候选"]] == [("月建", "寅"), ("日辰", "寅")]
    assert ys["两现"] is True
