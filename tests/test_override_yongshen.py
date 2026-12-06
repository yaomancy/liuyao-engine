"""override_yongshen 入口测试（task 1.1）。

验证 select_yongshen / build_reading 的 override 参数：
- 六亲 override：走现有全链路，只替换目标六亲
- 世爻 override：用神取世爻爻位
- 应爻 override（显式传入）：用神取应爻爻位，应爻为纲=False
- 不传（None）：行为逐字节不变
- 无效值：抛 ValueError
"""
import pytest

from liuyao.analysis import select_yongshen
from liuyao.calendar import GAN, ZHI, FourPillars, GanZhi
from liuyao.hexagram import cast_chart
from liuyao.reading import build_reading


def _gz(s: str) -> GanZhi:
    return GanZhi(GAN.index(s[0]), ZHI.index(s[1]))


def _fp(month: str = "丙子", day: str = "甲子",
        kong: tuple[str, str] = ("戌", "亥")) -> FourPillars:
    """构造测试用四柱（年/时取占位，只用月/日/旬空）。"""
    return FourPillars(
        year=_gz("丙午"), month=_gz(month), day=_gz(day), hour=_gz("甲子"),
        xunkong=(ZHI.index(kong[0]), ZHI.index(kong[1])),
    )


# ── 辅助：从 FourPillars 拆出 select_yongshen 所需参数 ──────────────────
def _ys(bits: str, category: str, fp: FourPillars, override=None, moving=None) -> dict:
    if moving is None:
        moving = set()
    chart = cast_chart(bits, fp.day.gan)
    return select_yongshen(chart, category, fp.month.zhi, fp.day.zhi,
                           fp.xunkong, moving, fp.day.gan, None,
                           override=override)


# ── 1. 六亲 override：用神取法替换为指定六亲 ──────────────────────────────
def test_liuqin_override_replaces_mapping():
    """override='妻财' 时，用神为妻财；不管类别原本映射到何六亲。

    乾为天 111111：乾宫，妻财为木（乾金生），爻位在二/五。
    category='事业' 本应取官鬼，override 后应取妻财。
    """
    fp = _fp()
    result = _ys("111111", "事业", fp, override="妻财")
    assert result["liuqin"] == "妻财"


def test_liuqin_override_unknown_category_accepted():
    """override 有效时，category 不在 CATEGORY_TO_YONGSHEN 也不报错。

    '姻缘-男' 是产品侧新事类键，引擎不认识，但 override='妻财' 有效就能排盘。
    """
    fp = _fp()
    result = _ys("111111", "姻缘-男", fp, override="妻财")
    assert result["liuqin"] == "妻财"


def test_liuqin_override_xiong_di():
    """兄弟 override：兄弟在 VALID_OVERRIDE 内但不在 CATEGORY_TO_YONGSHEN。"""
    fp = _fp()
    result = _ys("111111", "事业", fp, override="兄弟")
    assert result["liuqin"] == "兄弟"


# ── 2. 世爻 override ──────────────────────────────────────────────────────
def test_shi_override_takes_shi_position():
    """override='世爻' 时，chosen 为世爻爻位，来源为现爻。"""
    fp = _fp()
    chart = cast_chart("111111", fp.day.gan)
    shi_pos = next(y.position for y in chart.yaos if y.shiying == "世")
    result = _ys("111111", "谋望", fp, override="世爻")
    assert result["chosen"] == shi_pos
    assert result["来源"] == "现爻"
    assert result["应爻为纲"] is False


def test_shi_override_via_build_reading():
    """build_reading 透传 override='世爻'：yongShen.chosen 为世爻位置。"""
    fp = _fp()
    chart = cast_chart("111111", fp.day.gan)
    shi_pos = next(y.position for y in chart.yaos if y.shiying == "世")
    r = build_reading(category="健康", text="", bits="111111",
                      moving={}, four_pillars=fp, override="世爻")
    assert r["yongShen"]["chosen"] == shi_pos
    assert r["yongShen"]["应爻为纲"] is False


# ── 3. 应爻 override（显式）：应爻为纲=False ─────────────────────────────
def test_ying_override_explicit_not_yingyao_gang():
    """override='应爻' 时，应爻为纲=False（与 category='方案占' 的隐式路径不同）。"""
    fp = _fp()
    chart = cast_chart("111111", fp.day.gan)
    ying_pos = next(y.position for y in chart.yaos if y.shiying == "应")
    result = _ys("111111", "事业", fp, override="应爻")
    assert result["chosen"] == ying_pos
    assert result["应爻为纲"] is False


def test_fanganhan_implicit_still_yingyao_gang():
    """override=None 时 category='方案占' 仍走旧路径，应爻为纲=True（向后兼容）。"""
    fp = _fp()
    result = _ys("111111", "方案占", fp, override=None)
    assert result["应爻为纲"] is True


# ── 4. 无效 override 抛 ValueError ─────────────────────────────────────
@pytest.mark.parametrize("bad", ["太岁", "日月", "六神", ""])
def test_invalid_override_raises(bad):
    fp = _fp()
    with pytest.raises(ValueError, match="无效的 override_yongshen"):
        _ys("111111", "事业", fp, override=bad)


def test_invalid_override_via_build_reading():
    fp = _fp()
    with pytest.raises(ValueError):
        build_reading(category="事业", text="", bits="111111",
                      moving={}, four_pillars=fp, override="六神")


# ── 5. override=None 时 select_yongshen 签名向后兼容 ──────────────────
def test_no_override_kwarg_still_works():
    """不传 override 参数时，接口不报错（默认值 None）。"""
    fp = _fp()
    chart = cast_chart("111111", fp.day.gan)
    # 旧式调用：只传位置参数
    result = select_yongshen(chart, "财运", fp.month.zhi, fp.day.zhi,
                             fp.xunkong, set(), fp.day.gan, None)
    assert result["liuqin"] == "妻财"
