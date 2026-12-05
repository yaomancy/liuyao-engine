"""用神两现：按持世、临月日、月破、旬空往下比，都分不出时都列出（规则清单 YS-08 至 YS-10）。

四柱都取真实日期（东八区正午）排出的干支，注明于各测试。
"""
from liuyao.calendar import four_pillars_from_ganzhi
from liuyao.reading import build_reading

# 泽天夬（坤宫土）：妻财为初爻子水、四爻亥水，世在五爻
_GUAI = "111110"


def _reading(bits: str, category: str, pillars: tuple[str, str, str, str], moving=None) -> dict:
    year, month, day, hour = pillars
    fp = four_pillars_from_ganzhi(year=year, month=month, day=day, hour=hour)
    return build_reading(category=category, text="", bits=bits, moving=moving or {}, four_pillars=fp)


def test_chi_shi_first():
    """2024-04-05 辰月己亥日，乾为天问出行：父母三爻辰（临月建、旬空）、上爻戌持世，先取持世。"""
    ys = _reading("111111", "出行", ("甲辰", "戊辰", "己亥", "庚午"))["yongShen"]
    assert (ys["chosen"], ys["两现"], ys["候选"]) == (6, True, [])


def test_lin_yue_ri():
    """2024-11-26 亥月甲午日：四爻亥水临月建，初爻不临，取四爻。"""
    assert _reading(_GUAI, "财运", ("甲辰", "乙亥", "甲午", "庚午"))["yongShen"]["chosen"] == 4


def test_yue_po_before_xun_kong():
    """2024-07-03 午月戊辰日：初爻子水月破，四爻亥水旬空（戌亥）；月破在旬空之前，取初爻。"""
    assert _reading(_GUAI, "财运", ("甲辰", "庚午", "戊辰", "戊午"))["yongShen"]["chosen"] == 1


def test_xun_kong():
    """2025-02-28 寅月戊辰日：两爻都不临月日、不月破，四爻亥水旬空，取四爻。"""
    assert _reading(_GUAI, "财运", ("乙巳", "戊寅", "戊辰", "戊午"))["yongShen"]["chosen"] == 4


def test_both_lin_then_xun_kong():
    """2028-12-05 亥月甲子日：初爻临日辰、四爻临月建，临月日分不出；再比，四爻亥水旬空，取四爻。"""
    assert _reading(_GUAI, "财运", ("戊申", "癸亥", "甲子", "庚午"))["yongShen"]["chosen"] == 4


def test_undecided_lists_both():
    """2026-12-04 亥月壬子日：两爻都临月日，都不月破、不旬空（寅卯）。分不出：都列出，不给用神一项。"""
    r = _reading(_GUAI, "财运", ("丙午", "己亥", "壬子", "丙午"))
    ys = r["yongShen"]
    assert (ys["来源"], ys["chosen"], ys["两现"], ys["positions"]) == ("现爻", None, True, [1, 4])
    assert [(c["爻位"], c["支"], c["wuXing"]) for c in ys["候选"]] == [(1, "子", "水"), (4, "亥", "水")]
    assert "用神" not in r["assessment"]
    assert {"原神", "忌神", "仇神"} <= set(r["assessment"])


def test_moving_no_longer_wins():
    """2029-03-05 寅月甲午日，初爻发动：两爻都不持世、不临月日、不月破、不旬空（辰巳）。
    古法「舍静用动」不保留，分不出，都列出。"""
    r = _reading(_GUAI, "财运", ("己酉", "丙寅", "甲午", "庚午"), moving={1: "老阳"})
    ys = r["yongShen"]
    assert (ys["chosen"], [c["爻位"] for c in ys["候选"]]) == (None, [1, 4])
    assert "用神" not in r["assessment"]


def test_classic_heng_to_daguo_takes_chi_shi_over_moving():
    """《增删卜易·进神退神章》：申月癸卯日占乡试，恒变大过（2024-08-07 的干支）。官鬼两现：
    五爻申金发动且临月建、三爻酉金持世；原书断「酉金官星持世旺相」，取持世，不取动爻。"""
    r = _reading("011100", "考试", ("甲辰", "壬申", "癸卯", "戊午"), moving={5: "老阴"})
    assert (r["primary"]["name"], r["changed"]["name"]) == ("雷风恒", "泽风大过")
    assert r["yongShen"]["chosen"] == 3
