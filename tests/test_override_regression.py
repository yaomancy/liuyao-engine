"""向后兼容回归测试（task 1.2）。

对 14 个既有类别键，验证 override=None（显式）与不传 override（默认）时：
1. build_reading 输出的 yongShen.liuQin 与改前映射完全一致
2. 两种调用方式结果逐字节相等
"""
import json

import pytest

from liuyao.analysis import CATEGORY_TO_YONGSHEN, YING_AS_YONGSHEN
from liuyao.calendar import GAN, ZHI, FourPillars, GanZhi
from liuyao.reading import build_reading


def _gz(s: str) -> GanZhi:
    return GanZhi(GAN.index(s[0]), ZHI.index(s[1]))


def _fp() -> FourPillars:
    """固定四柱，确保回归测试结果确定性。"""
    return FourPillars(
        year=_gz("丙午"), month=_gz("丙子"), day=_gz("甲子"), hour=_gz("甲子"),
        xunkong=(ZHI.index("戌"), ZHI.index("亥")),
    )


# 乾为天：六亲全上卦，各路径均有现爻，不走伏神，结果最稳定
_BITS = "111111"
_MOVING: dict[int, str] = {}

# 14 个旧键期望的用神六亲（来自改前 CATEGORY_TO_YONGSHEN 与 YING_AS_YONGSHEN）
_EXPECTED_LIUQIN: dict[str, str] = {
    "事业": "官鬼",
    "姻缘": "官鬼",
    "财运": "妻财",
    "健康": "官鬼",
    "出行": "父母",
    "失物": "妻财",
    "考试": "官鬼",
    "求子": "子孙",
    "官非": "官鬼",
    "搬迁": "父母",
    "合作": "妻财",
    "寻物": "妻财",
    # 应爻为纲的两类：liuQin 随卦盘应爻六亲，但下面单独验证应爻为纲标记
    "方案占": None,
    "谋望": None,
}

# 确认 CATEGORY_TO_YONGSHEN 与 YING_AS_YONGSHEN 覆盖了全部 14 键
def test_all_old_keys_covered():
    """回归测试本身覆盖且仅覆盖既有 14 个类别键。"""
    old_keys = set(CATEGORY_TO_YONGSHEN) | set(YING_AS_YONGSHEN)
    assert old_keys == set(_EXPECTED_LIUQIN)


@pytest.mark.parametrize("category", list(CATEGORY_TO_YONGSHEN))
def test_liuqin_mapping_unchanged(category):
    """12 个六亲类：override=None 时 yongShen.liuQin 与改前映射一致。"""
    fp = _fp()
    r = build_reading(category=category, text="", bits=_BITS,
                      moving=_MOVING, four_pillars=fp, override=None)
    assert r["yongShen"]["liuQin"] == _EXPECTED_LIUQIN[category], \
        f"{category} 期望 {_EXPECTED_LIUQIN[category]}，实际 {r['yongShen']['liuQin']}"


@pytest.mark.parametrize("category", list(YING_AS_YONGSHEN))
def test_ying_as_yongshen_unchanged(category):
    """方案占/谋望：override=None 时应爻为纲=True，来源=现爻，chosen 不为 None。"""
    fp = _fp()
    r = build_reading(category=category, text="", bits=_BITS,
                      moving=_MOVING, four_pillars=fp, override=None)
    ys = r["yongShen"]
    assert ys["应爻为纲"] is True
    assert ys["来源"] == "现爻"
    assert ys["chosen"] is not None


@pytest.mark.parametrize("category", list(CATEGORY_TO_YONGSHEN) + list(YING_AS_YONGSHEN))
def test_explicit_none_equals_default(category):
    """override=None 显式传入与不传 override 时 JSON 输出逐字节相等。"""
    fp = _fp()
    kwargs = {
        "category": category,
        "text": "",
        "bits": _BITS,
        "moving": _MOVING,
        "four_pillars": fp,
    }
    r_default = build_reading(**kwargs)
    r_explicit = build_reading(**kwargs, override=None)
    assert json.dumps(r_default, ensure_ascii=False, sort_keys=True) == \
           json.dumps(r_explicit, ensure_ascii=False, sort_keys=True), \
        f"{category}: 显式 override=None 与默认调用结果不一致"
