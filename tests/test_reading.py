"""组 4–6 测试：旺衰骨架 / 用神选取 / 卦象 JSON 契约组装。

旺衰按月令规则计算（修正了 06 契约示例中的占位错值）。
"""
from dataclasses import replace

import pytest

from liuyao.analysis import (
    CATEGORY_TO_YONGSHEN,
    _huitou,
    _resolve_liang_xian,
    force_entry,
    fushen_force,
    select_yongshen,
    wangshuai,
)
from liuyao.calendar import GAN, ZHI, FourPillars, GanZhi, four_pillars_from_ganzhi
from liuyao.hexagram import cast_chart
from liuyao.reading import build_reading


def _gz(s: str) -> GanZhi:
    return GanZhi(GAN.index(s[0]), ZHI.index(s[1]))


def _fp(month: str, day: str, kong: tuple[str, str]) -> FourPillars:
    """构造测试用四柱（年/时取占位，只用到月/日/旬空）。"""
    return FourPillars(
        year=_gz("丙午"), month=_gz(month), day=_gz(day), hour=_gz("甲子"),
        xunkong=(ZHI.index(kong[0]), ZHI.index(kong[1])),
    )


# ── 4.2 旺相休囚死（申月：金旺·水相·土休·火囚·木死）───────────
def test_wangshuai_in_shen_month():
    assert wangshuai("金", "金") == "旺"
    assert wangshuai("水", "金") == "相"
    assert wangshuai("土", "金") == "休"
    assert wangshuai("火", "金") == "囚"
    assert wangshuai("木", "金") == "死"


# ── 4.3 回头生克 ─────────────────────────────────────────
def test_huitou_kefan():
    """例2：辛酉(金) 动化 戊午(火)，火克金 → 回头克。"""
    assert _huitou("金", ZHI.index("酉"), "火", ZHI.index("午")) == "回头克"


@pytest.mark.parametrize(
    ("element", "before", "after"),
    [
        ("水", "亥", "子"), ("木", "寅", "卯"), ("火", "巳", "午"),
        ("金", "申", "酉"), ("土", "丑", "辰"), ("土", "辰", "未"),
        ("土", "未", "戌"),
    ],
)
def test_huitou_jin_tui_shen(element, before, after):
    assert _huitou(element, ZHI.index(before), element, ZHI.index(after)) == "化进"
    assert _huitou(element, ZHI.index(after), element, ZHI.index(before)) == "化退"


@pytest.mark.parametrize("element,branches", [
    ("水", "亥子"), ("木", "寅卯"), ("火", "巳午"), ("金", "申酉"), ("土", "丑辰未戌"),
])
def test_huitou_unlisted_same_element_is_neutral(element, branches):
    for i, before in enumerate(branches):
        for j, after in enumerate(branches):
            if abs(i - j) != 1:
                assert _huitou(element, ZHI.index(before), element, ZHI.index(after)) is None


def test_huitou_cross_element_relations_unchanged():
    assert _huitou("木", ZHI.index("寅"), "水", ZHI.index("亥")) == "回头生"
    assert _huitou("木", ZHI.index("寅"), "火", ZHI.index("巳")) is None


def test_huitou_classic_shihe_to_bi():
    # 《增删卜易·进神退神章》：卯月乙丑日占求婚，噬嗑之比，「財爻持世化進神」（四柱取 2030-03-31）。
    # 原书以妻财为用神，引擎的「姻缘」类取官鬼，这里用「财运」类取妻财。
    # 妻财两现（五爻未土持世、三爻辰土），取持世的五爻；未土动化戌土为进神。
    reading = build_reading(
        category="财运", text="古籍卦例", bits="100101",
        moving={1: "老阳", 4: "老阳", 5: "老阴", 6: "老阳"},
        four_pillars=four_pillars_from_ganzhi("庚戌", "己卯", "乙丑", "壬午"),
    )
    assert reading["primary"]["name"] == "火雷噬嗑"
    assert reading["changed"]["name"] == "水地比"
    assert reading["yongShen"]["chosen"] == 5
    assert reading["primary"]["lines"][4]["纳甲"]["支"] == "未"
    assert reading["changed"]["lines"][4]["纳甲"]["支"] == "戌"
    assert reading["assessment"]["用神"]["huiTou"] == "化进"


# ── 5.1 用神类别映射 ─────────────────────────────────────
def test_category_mapping():
    assert CATEGORY_TO_YONGSHEN["财运"] == "妻财"
    assert CATEGORY_TO_YONGSHEN["事业"] == "官鬼"


# ── 5.2 两现：依次按持世、临月日、月破、旬空往下比，动爻不参与 ──────
def test_liang_xian_ignores_moving():
    """天风姤 兄弟两现(三爻酉、五爻申)，子月甲子日：都不持世、不临月日、不空不破，分不出。
    动爻不参与比较（古法「舍静用动」不保留，规则清单 YS-10）。"""
    chart = cast_chart("011111", GAN.index("甲"))
    fp = _fp("丙子", "甲子", ("戌", "亥"))
    assert _resolve_liang_xian(chart, [3, 5], fp.month.zhi, fp.day.zhi, fp.xunkong) == [3, 5]


# ── 5.3 + 6：例1 乾为天 财运 完整组装 ──────────────────────
def test_build_reading_qian_caiyun():
    """申月庚寅日 问财运：用神妻财(寅,死,月破,得日)；原神子孙(相)；忌神兄弟(旺,日冲)。"""
    fp = _fp("丙申", "庚寅", ("午", "未"))
    r = build_reading(category="财运", text="近期投资", bits="111111",
                      moving={}, four_pillars=fp)

    assert r["palace"] == {"gua": "乾", "wuXing": "金", "type": "本宫"}
    assert r["yongShen"]["liuQin"] == "妻财"
    assert r["yongShen"]["chosen"] == 2
    assert r["yongShen"]["伏藏"] is False

    yong = r["assessment"]["用神"]
    assert yong["wangShuai"] == "死" and yong["月破"] is True and yong["得日"] is True
    # 申月、用神妻财木：月建为木之绝，无入墓（日辰寅不是墓库）
    assert yong["relations"] == {"绝": True, "长生态": {"月": "绝"}}
    assert r["assessment"]["原神"]["liuQin"] == "子孙"
    assert r["assessment"]["原神"]["wangShuai"] == "相"
    assert r["assessment"]["忌神"]["liuQin"] == "兄弟"
    assert r["assessment"]["忌神"]["wangShuai"] == "旺"
    assert r["assessment"]["忌神"]["日冲"] is True

    # 四爻壬午旬空、二爻甲寅月破
    line4 = r["primary"]["lines"][3]
    assert line4["flags"]["旬空"] is True
    assert r["primary"]["lines"][1]["flags"]["月破"] is True


# ── 仇神 + 暗动 ──────────────────
def test_choushen_in_assessment():
    """申月庚寅日 财运：用神妻财(木)→忌神兄弟(金)→仇神=生金者=父母(土)。"""
    fp = _fp("丙申", "庚寅", ("午", "未"))
    r = build_reading(category="财运", text="x", bits="111111",
                      moving={}, four_pillars=fp)
    assert r["assessment"]["仇神"]["liuQin"] == "父母"


def test_andong_jingyao_richong():
    """忌神兄弟申金 被日辰寅冲且为静爻 → 暗动；用神妻财不冲 → 非暗动。"""
    fp = _fp("丙申", "庚寅", ("午", "未"))
    r = build_reading(category="财运", text="x", bits="111111",
                      moving={}, four_pillars=fp)
    ji = r["assessment"]["忌神"]
    assert ji["日冲"] is True and ji["发动"] is False and ji["暗动"] is True
    assert r["assessment"]["用神"]["暗动"] is False


def test_andong_excludes_fadong():
    """规则：发动之爻不算暗动（andong = 日冲 且 非发动）。"""
    chart = cast_chart("111111", GAN.index("庚"))   # 乾为天
    # 五爻兄弟申，日辰寅(冲申)；令其发动 → 应为发动而非暗动
    e = force_entry(chart, 5, "兄弟", month_branch=8, day_zhi=2,
                    xunkong=(6, 7), moving={5}, bian_chart=None)
    assert e.richong is True and e.fadong is True and e.andong is False


# ── 5.3 + 6：例2 天风姤 三爻动 → 伏藏 + 变卦 ────────────────
def test_build_reading_gou_fushen_bian():
    """子月甲子日 问财运：天风姤缺妻财→伏藏(伏神甲寅)；三爻动→变天水讼。"""
    fp = _fp("丙子", "甲子", ("戌", "亥"))
    r = build_reading(category="财运", text="求财", bits="011111",
                      moving={3: "老阳"}, four_pillars=fp)

    assert r["yongShen"]["伏藏"] is True
    assert r["yongShen"]["positions"] == []
    assert r["changed"]["name"] == "天水讼"
    # 三爻动标记
    assert r["primary"]["lines"][2]["moving"] == "老阳"
    # 伏神挂在飞神二爻（辛亥）下
    line2 = r["primary"]["lines"][1]
    assert line2["伏神"] is not None and line2["伏神"]["najia"] == "甲寅"
    # 用神伏藏：position 为 None（不在可见卦面），不是把 None 当爻位去算。
    assert r["assessment"]["用神"]["position"] is None
    assert r["assessment"]["用神"]["伏藏"] is True


def _ying_line(chart):
    return next(y for y in chart.yaos if y.shiying == "应")


def _without_ying(chart):
    """去掉应爻标记，保留其余装卦结果，用来覆盖缺应爻的失败路径。"""
    return replace(
        chart,
        yaos=tuple(
            replace(y, shiying=None) if y.shiying == "应" else y for y in chart.yaos
        ),
    )


@pytest.mark.parametrize("category", ["方案占", "谋望"])
def test_ying_as_yongshen_uses_ying_line(category):
    """方案占/谋望以应爻为用神之纲：取应爻六亲与爻位，不伏藏。"""
    fp = _fp("丙申", "庚寅", ("午", "未"))
    chart = cast_chart("111111", fp.day.gan)
    ying = _ying_line(chart)
    ys = select_yongshen(
        chart, category, fp.month.zhi, fp.day.zhi, fp.xunkong, set(), fp.day.gan, None,
    )
    assert ys == {
        "liuqin": ying.liuqin,
        "positions": [ying.position],
        "chosen": ying.position,
        "两现": False,
        "伏藏": False,
        "应爻为纲": True,
        "来源": "现爻",
        "候选": [],
    }

    reading = build_reading(
        category=category, text="此方案可否", bits="111111",
        moving={}, four_pillars=fp,
    )
    assert reading["yongShen"]["chosen"] == ying.position
    assert reading["yongShen"]["应爻为纲"] is True
    assert reading["assessment"]["用神"]["position"] == ying.position
    assert reading["assessment"]["用神"]["liuQin"] == ying.liuqin


@pytest.mark.parametrize("category", ["方案占", "谋望"])
def test_ying_as_yongshen_missing_ying_raises(category, monkeypatch):
    """卦盘没有应爻时明确报错，而不是对 None 做减法（TypeError）。"""
    fp = _fp("丙申", "庚寅", ("午", "未"))
    broken = _without_ying(cast_chart("111111", fp.day.gan))
    with pytest.raises(ValueError, match="缺少应爻"):
        select_yongshen(
            broken, category, fp.month.zhi, fp.day.zhi, fp.xunkong, set(), fp.day.gan, None,
        )

    monkeypatch.setattr("liuyao.reading.cast_chart", lambda bits, day_gan: broken)
    with pytest.raises(ValueError, match="缺少应爻"):
        build_reading(
            category=category, text="缺应", bits="111111",
            moving={}, four_pillars=fp,
        )


def test_fushen_force_hidden_position_is_none():
    """伏藏用神不在可见卦面：position=None 被接受，且不计发动/回头/暗动。"""
    # 申月(8)金令，伏神寅木 → 死。
    entry = fushen_force(
        "木", "寅", "妻财", None, month_branch=8, day_zhi=2, xunkong=(6, 7),
    )
    assert entry.position is None
    assert entry.liuqin == "妻财"
    assert entry.wangshuai == "死"
    assert entry.fadong is False
    assert entry.huitou is None
    assert entry.andong is False


def test_changed_line_liuqin_follows_primary_palace():
    """《卜筮正宗》遁之同人：「卦初爻丙辰父母，即變出己卯妻財」。乾宫属金，金克木为妻财。"""
    fp = _fp("丙子", "甲子", ("戌", "亥"))
    r = build_reading(category="财运", text="", bits="001111", moving={1: "老阴"}, four_pillars=fp)
    assert (r["primary"]["name"], r["changed"]["name"]) == ("天山遁", "天火同人")
    assert r["primary"]["lines"][0]["liuQin"] == "父母"
    changed = r["changed"]["lines"][0]
    assert (changed["纳甲"], changed["liuQin"]) == ({"干": "己", "支": "卯"}, "妻财")


def test_changed_line_liuqin_gou_to_song():
    """姤之讼：三爻酉金动，变出午火。乾宫属金，火克金为官鬼（按讼卦离宫会误成兄弟）。"""
    fp = _fp("丙子", "甲子", ("戌", "亥"))
    r = build_reading(category="财运", text="", bits="011111", moving={3: "老阳"}, four_pillars=fp)
    changed = r["changed"]["lines"][2]
    assert (changed["纳甲"]["支"], changed["liuQin"]) == ("午", "官鬼")
