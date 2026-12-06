"""状态与旺衰骨架 + 用神选取（design D1/D6；引擎只输出事实标记，不下吉凶结论）。

- 旬空/月破/日冲：按四柱给每爻打事实标记
- 旺相休囚死：用神/原神/忌神在月令下的状态
- 回头生克 / 化进退：动爻与其变爻的关系
- 用神选取：类别→六亲映射、两现优先级；不上卦时依次找变爻、日月、伏神
"""
from __future__ import annotations

from dataclasses import dataclass

from .calendar import ZHI
from .hexagram import (
    _KE,
    _SHENG,
    ZHI_WUXING,
    HexagramChart,
    _liuqin,
    find_fushen,
)


# ── 五行旺相休囚死（以月令为基准）──────────────────────────
def wangshuai(yao_wx: str, month_wx: str) -> str:
    if yao_wx == month_wx:
        return "旺"
    if _SHENG[month_wx] == yao_wx:
        return "相"  # 令生爻
    if _SHENG[yao_wx] == month_wx:
        return "休"  # 爻生令
    if _KE[yao_wx] == month_wx:
        return "囚"  # 爻克令
    return "死"      # 令克爻


def _chong(zhi_index: int) -> int:
    """地支相冲：相隔六位。"""
    return (zhi_index + 6) % 12


# ── 问题类别 → 用神六亲（MVP 简化映射，见 design D6）────────────
CATEGORY_TO_YONGSHEN = {
    # 既有 6 类
    "事业": "官鬼", "姻缘": "官鬼", "财运": "妻财",
    "健康": "官鬼", "出行": "父母", "失物": "妻财",
    # 扩展（依《卜筮正宗·用神章》取用，见 expand-question-types/design D1）
    "考试": "官鬼",   # 功名应试：官鬼为主用神（父母为文书/成绩之辅，交解读层综合）
    "求子": "子孙",   # 子孙即子嗣之用神
    "官非": "官鬼",   # 词讼官非：官鬼为官府/对头，看世应
    "搬迁": "父母",   # 宅舍田宅以父母爻为用神
    "合作": "妻财",   # 求利交易以妻财为用神（应为对方，交解读层）
    "寻物": "妻财",   # 同失物，财物为用神
}

# 应爻为纲的类别（无固定六亲映射）：方案占判既定方案、谋望求事——以应爻为用神之纲
# （应代表所谋之事/彼方），见 expand-question-types/design D2。
YING_AS_YONGSHEN = {"方案占", "谋望"}

# override_yongshen 合法值：六亲五种 + 世爻 + 应爻
_VALID_OVERRIDE: frozenset[str] = frozenset({"官鬼", "妻财", "子孙", "父母", "兄弟", "世爻", "应爻"})
_LIUQIN_OVERRIDE: frozenset[str] = frozenset({"官鬼", "妻财", "子孙", "父母", "兄弟"})


def is_known_category(category: str) -> bool:
    return category in CATEGORY_TO_YONGSHEN or category in YING_AS_YONGSHEN


@dataclass(frozen=True)
class YaoFlags:
    position: int
    xunkong: bool
    yuepo: bool
    richong: bool


def yao_flags(chart: HexagramChart, month_branch: int, day_zhi: int,
              xunkong: tuple[int, int]) -> list[YaoFlags]:
    """给每爻打 旬空/月破/日冲 事实标记。"""
    po = _chong(month_branch)   # 月破之支
    chong = _chong(day_zhi)     # 日冲之支
    out = []
    for y in chart.yaos:
        zi = ZHI.index(y.zhi)
        out.append(
            YaoFlags(
                position=y.position,
                xunkong=zi in xunkong,
                yuepo=zi == po,
                richong=zi == chong,
            )
        )
    return out


@dataclass(frozen=True)
class ForceEntry:
    liuqin: str
    position: int | None
    wangshuai: str
    de_ling: bool      # 得令（旺/相）
    de_ri: bool        # 得日辰生扶
    yuepo: bool
    xunkong: bool
    richong: bool
    fadong: bool       # 发动
    huitou: str | None  # 回头生/回头克/化进/化退/None
    andong: bool       # 暗动（静爻被日辰冲）


_ADVANCING_BRANCHES = frozenset({
    ("亥", "子"), ("寅", "卯"), ("巳", "午"), ("申", "酉"),
    ("丑", "辰"), ("辰", "未"), ("未", "戌"),
})  # 《增删卜易·进神退神章》；反向为退神。


def _huitou(ben_wx: str, ben_zhi: int, bian_wx: str, bian_zhi: int) -> str | None:
    """动爻与变爻的关系：同五行论化进/化退，异五行论回头生克。"""
    if ben_wx == bian_wx:
        before, after = ZHI[ben_zhi], ZHI[bian_zhi]
        if (before, after) in _ADVANCING_BRANCHES:
            return "化进"
        if (after, before) in _ADVANCING_BRANCHES:
            return "化退"
        return None
    if _SHENG[bian_wx] == ben_wx:
        return "回头生"
    if _KE[bian_wx] == ben_wx:
        return "回头克"
    return None


def force_entry(
    chart: HexagramChart,
    position: int | None,
    liuqin: str,
    month_branch: int,
    day_zhi: int,
    xunkong: tuple[int, int],
    moving: set[int],
    bian_chart: HexagramChart | None,
) -> ForceEntry:
    """对某六亲所在爻输出结构化力量评估（纯事实标记）。"""
    if position is None:
        return ForceEntry(liuqin, None, "—", False, False, False, False,
                          False, False, None, False)
    y = chart.yaos[position - 1]
    zi = ZHI.index(y.zhi)
    month_wx = _branch_wx(month_branch)
    day_wx = _branch_wx(day_zhi)
    ws = wangshuai(y.wuxing, month_wx)
    de_ri = day_wx == y.wuxing or _SHENG[day_wx] == y.wuxing

    huitou = None
    fadong = position in moving
    if fadong and bian_chart is not None:
        by = bian_chart.yaos[position - 1]
        huitou = _huitou(y.wuxing, zi, by.wuxing, ZHI.index(by.zhi))

    return ForceEntry(
        liuqin=liuqin,
        position=position,
        wangshuai=ws,
        de_ling=ws in ("旺", "相"),
        de_ri=de_ri,
        yuepo=zi == _chong(month_branch),
        xunkong=zi in xunkong,
        richong=zi == _chong(day_zhi),
        fadong=fadong,
        huitou=huitou,
        andong=(zi == _chong(day_zhi)) and not fadong,  # 暗动：日冲静爻
    )


def feifu(fei_wx: str, fu_wx: str) -> str:
    """飞伏生克（engine-feifu）：飞神五行 ⊗ 伏神五行 → 契约五枚举。纯五行关系，不含吉凶。"""
    if fei_wx == fu_wx:
        return "飞伏比和"
    if _SHENG[fei_wx] == fu_wx:
        return "飞来生伏"
    if _KE[fei_wx] == fu_wx:
        return "飞来克伏"
    if _SHENG[fu_wx] == fei_wx:
        return "伏来生飞"
    if _KE[fu_wx] == fei_wx:
        return "伏来克飞"
    return "飞伏比和"


def fushen_force(fu_wx: str, fu_zhi: str, liuqin: str, position: int | None,
                 month_branch: int, day_zhi: int,
                 xunkong: tuple[int, int]) -> ForceEntry:
    """伏神力量事实（engine-feifu）：旺衰按月令、得日/旬空/月破/日冲同既有算法。

    position 为飞神爻位。用神评估的 position 恒指「该六亲所在可见爻」；
    伏神不上卦面，故伏藏时传 None。不计发动/回头/暗动（恒为否）。
    """
    zi = ZHI.index(fu_zhi)
    month_wx = _branch_wx(month_branch)
    day_wx = _branch_wx(day_zhi)
    ws = wangshuai(fu_wx, month_wx)
    de_ri = day_wx == fu_wx or _SHENG[day_wx] == fu_wx
    return ForceEntry(
        liuqin=liuqin, position=position, wangshuai=ws,
        de_ling=ws in ("旺", "相"), de_ri=de_ri,
        yuepo=zi == _chong(month_branch), xunkong=zi in xunkong,
        richong=zi == _chong(day_zhi),
        fadong=False, huitou=None, andong=False,
    )


def _branch_wx(zhi_index: int) -> str:
    return ZHI_WUXING[ZHI[zhi_index]]


# ── 用神选取 ────────────────────────────────────────────
def select_yongshen(
    chart: HexagramChart,
    category: str,
    month_branch: int,
    day_zhi: int,
    xunkong: tuple[int, int],
    moving: set[int],
    day_gan: int,
    bian: HexagramChart | None,
    override: str | None = None,
) -> dict:
    """返回 {liuqin, positions, chosen, 两现, 伏藏, 来源, 候选, fushen?, 应爻为纲?}。

    来源为「现爻」「变爻」「日月」「伏神」之一。用神不在本卦现爻时，依次找变爻、
    日月、伏神，取到即止（规则清单 YS-04 至 YS-07）。来源为变爻或日月，或现爻两现
    分不出（YS-08 至 YS-10）时，候选逐处列出，不止一处标两现、不取一，chosen 为 None。
    bian 为变卦（无动爻时为 None）；候选每项为 {place, zhi, wx, force}，由组装层转成契约字段。

    override（override_yongshen）：产品侧直接指定用神——六亲名走全链路；
    "世爻"/"应爻" 取对应爻位。不传时按 category 走原映射，行为不变。
    """
    if override is not None and override not in _VALID_OVERRIDE:
        raise ValueError(f"无效的 override_yongshen: {override!r}")

    # 显式世/应爻：取对应爻位作用神，来源现爻；应爻为纲只留给方案占的隐式路径
    if override in ("世爻", "应爻"):
        want = "世" if override == "世爻" else "应"
        yp = next((y.position for y in chart.yaos if y.shiying == want), None)
        if yp is None:
            raise ValueError(f"卦盘缺少{want}爻，无法以{override}为用神: {category}")
        yao = chart.yaos[yp - 1]
        return {"liuqin": yao.liuqin, "positions": [yp], "chosen": yp,
                "两现": False, "伏藏": False, "应爻为纲": False,
                "来源": "现爻", "候选": []}

    liuqin = override if override in _LIUQIN_OVERRIDE else None
    if liuqin is None and category in YING_AS_YONGSHEN:
        # 方案占/谋望：以应爻为用神之纲（应代表所谋之事/彼方）。应爻恒上卦，无伏藏。
        # 应爻由装卦写入。找不到时明确失败，避免把 None 拿去减 1。
        yp = next((y.position for y in chart.yaos if y.shiying == "应"), None)
        if yp is None:
            raise ValueError(f"卦盘缺少应爻，无法以应爻为用神之纲: {category}")
        ying = chart.yaos[yp - 1]
        return {"liuqin": ying.liuqin, "positions": [yp], "chosen": yp,
                "两现": False, "伏藏": False, "应爻为纲": True,
                "来源": "现爻", "候选": []}

    if liuqin is None:
        liuqin = CATEGORY_TO_YONGSHEN[category]
    positions = chart.liuqin_positions(liuqin)

    if positions:
        remaining = _resolve_liang_xian(chart, positions, month_branch, day_zhi, xunkong)
        if len(remaining) == 1:
            chosen, candidates = remaining[0], []
        else:
            # 走到这里说明两现分不出：几处都列出，不取一（负责人 2026-12-05 决定）
            chosen = None
            candidates = [_candidate({"爻位": pos}, chart.yaos[pos - 1].zhi, liuqin,
                                     month_branch, day_zhi, xunkong) for pos in remaining]
        return {"liuqin": liuqin, "positions": positions, "chosen": chosen,
                "两现": len(positions) > 1, "伏藏": False,
                "来源": "现爻", "候选": candidates}

    # 走到这里说明用神不在本卦现爻：先看变爻，再看日月，都没有才取伏神
    source, hits = "变爻", _changed_line_hits(bian, moving, liuqin)
    if not hits:
        source, hits = "日月", _riyue_hits(chart, liuqin, month_branch, day_zhi)
    if hits:
        candidates = [_candidate(place, zhi, liuqin, month_branch, day_zhi, xunkong)
                      for place, zhi in hits]
        return {"liuqin": liuqin, "positions": [], "chosen": None,
                "两现": len(candidates) > 1, "伏藏": False,
                "来源": source, "候选": candidates}

    fu = find_fushen(chart, liuqin, day_gan)
    return {
        "liuqin": liuqin, "positions": [], "chosen": None,
        "两现": False, "伏藏": True, "来源": "伏神", "候选": [],
        "fushen": {"position": fu.position, "najia": fu.najia,
                   "wuxing": fu.wuxing, "zhi": fu.zhi} if fu else None,
    }


def _candidate(place: dict, zhi: str, liuqin: str, month_branch: int, day_zhi: int,
               xunkong: tuple[int, int]) -> dict:
    """一处用神候选（变爻、日月，或现爻两现分不出）：位置键、地支五行与力量事实。

    事实按地支直接算，算法同伏神；契约只取旺衰空破六项，不含动变。
    """
    wx = ZHI_WUXING[zhi]
    return {"place": place, "zhi": zhi, "wx": wx,
            "force": fushen_force(wx, zhi, liuqin, None, month_branch, day_zhi, xunkong)}


def _changed_line_hits(bian: HexagramChart | None, moving: set[int],
                       liuqin: str) -> list[tuple[dict, str]]:
    """动爻变出用神六亲的各处，按爻位升序。变卦六亲照本卦之宫配（cast_changed）。"""
    if bian is None:
        return []
    return [({"变爻位": pos}, bian.yaos[pos - 1].zhi)
            for pos in sorted(moving) if bian.yaos[pos - 1].liuqin == liuqin]


def _riyue_hits(chart: HexagramChart, liuqin: str, month_branch: int,
                day_zhi: int) -> list[tuple[dict, str]]:
    """月建、日辰地支按本卦之宫配出用神六亲的，先月建、后日辰（顺序不表示优先）。"""
    return [({"日月": name}, ZHI[zhi])
            for name, zhi in (("月建", month_branch), ("日辰", day_zhi))
            if _liuqin(_branch_wx(zhi), chart.palace_wuxing) == liuqin]


def _resolve_liang_xian(chart: HexagramChart, positions: list[int], month_branch: int,
                        day_zhi: int, xunkong: tuple[int, int]) -> list[int]:
    """两现、多现依次按持世、临月建日辰、月破、旬空往下比（规则清单 YS-08 至 YS-10）。

    返回剩下的爻位：只剩一处即取定；剩多处表示四条都分不出。
    """
    flags = {f.position: f for f in yao_flags(chart, month_branch, day_zhi, xunkong)}
    rules = (
        lambda pos: pos == chart.shi_pos,
        lambda pos: ZHI.index(chart.yaos[pos - 1].zhi) in (month_branch, day_zhi),
        lambda pos: flags[pos].yuepo,
        lambda pos: flags[pos].xunkong,
    )
    remaining = list(positions)
    for hit in rules:
        # 命中多处只在这几处里比下一条；一处都没命中就跳过这条
        remaining = [pos for pos in remaining if hit(pos)] or remaining
    return remaining
