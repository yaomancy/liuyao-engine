# 卦象 JSON 契约（HexagramReading）

> 引擎输出的**唯一接口契约**（供下游渲染与回归测试使用）。
> 原则：引擎只输出**事实标记**，不含吉凶结论；下游只能在这些事实上综合（事实锁定）。

---

## 一、枚举值（约定固定取值）

| 枚举 | 取值 |
|---|---|
| `yinYang` 阴阳 | `"yang"` 阳 ｜ `"yin"` 阴 |
| `moving` 动爻类型 | `null` 静 ｜ `"老阳"`(重·阳变阴) ｜ `"老阴"`(交·阴变阳) |
| `wuXing` 五行 | `"金"` ｜ `"木"` ｜ `"水"` ｜ `"火"` ｜ `"土"` |
| `liuQin` 六亲 | `"父母"` ｜ `"兄弟"` ｜ `"子孙"` ｜ `"妻财"` ｜ `"官鬼"` |
| `liuShen` 六神 | `"青龙"` ｜ `"朱雀"` ｜ `"勾陈"` ｜ `"螣蛇"` ｜ `"白虎"` ｜ `"玄武"` |
| `gua` 八卦 | `"乾"` ｜ `"坎"` ｜ `"艮"` ｜ `"震"` ｜ `"巽"` ｜ `"离"` ｜ `"坤"` ｜ `"兑"` |
| `palaceType` 卦型 | `"本宫"` ｜ `"一世"` ｜ `"二世"` ｜ `"三世"` ｜ `"四世"` ｜ `"五世"` ｜ `"游魂"` ｜ `"归魂"` |
| `shiYing` 世应 | `null` ｜ `"世"` ｜ `"应"` |
| `wangShuai` 旺衰档 | `"旺"` ｜ `"相"` ｜ `"休"` ｜ `"囚"` ｜ `"死"` |
| `feiFu` 飞伏生克 | `"飞来生伏"` ｜ `"飞来克伏"` ｜ `"伏来生飞"` ｜ `"伏来克飞"` ｜ `"飞伏比和"` |
| `huiTou` 回头生克 | `null` ｜ `"回头生"` ｜ `"回头克"` ｜ `"化进"` ｜ `"化退"` ｜ `"化空"` |
| `category` 问题类别 | `"事业"` ｜ `"姻缘"` ｜ `"财运"` ｜ `"健康"` ｜ `"出行"` ｜ `"失物"`（可扩展） |

爻位 `position`：整数 `1..6`，自下而上（1=初爻，6=上爻）。

---

## 二、结构定义

```jsonc
HexagramReading {
  "question": {
    "category": category,        // 立问类别（决定用神六亲）
    "text": string               // 所测之事原文
  },

  "castTime": {
    "localTime": string,         // ISO8601，用户设备本地时间
    "ganZhi": {                  // 四柱干支（子时23:00换日、月建按节气）
      "年": string, "月": string, "日": string, "时": string
    },
    "月建": string,              // 月支（旺衰所凭）
    "日辰": string,              // 日干支（旺衰/旬空所凭）
    "旬空": [string, string]     // 当旬两个空亡地支
  },

  "palace": {
    "gua": gua,                  // 所属卦宫
    "wuXing": wuXing,            // 宫五行（六亲之"我"）
    "type": palaceType           // 本宫/一世…/游魂/归魂
  },

  "primary": {                   // 本卦
    "上卦": gua, "下卦": gua,
    "name": string,             // 卦名，如 "乾为天"
    "lines": [Line, Line, Line, Line, Line, Line]   // 索引0=初爻 … 索引5=上爻
  },

  "changed": Hexagram | null,    // 变卦；无动爻时为 null。结构同 primary（lines 重新装卦，六亲照本卦之宫）

  "yongShen": {
    "liuQin": liuQin,            // 用神六亲（由 category 映射）
    "positions": [int],         // 用神所在爻位（可能多个）
    "chosen": int | null,       // 最终选定的用神爻位；现爻两现分不出、或来源不是现爻时为 null
    "两现": boolean,            // 现爻多处，或变爻、日月候选多处
    "伏藏": boolean,             // 仅来源为伏神时为 true，见对应 Line.伏神
    "应爻为纲": boolean,
    "来源": "现爻" | "变爻" | "日月" | "伏神",
    "候选": [Candidate]          // 来源为变爻或日月、或现爻两现分不出时逐处列出，否则 []
  },

  "assessment": {               // 力量评估骨架——全为事实标记，无吉凶结论
    "用神": ForceEntry,
    "原神": ForceEntry,         // 生用神之六亲
    "忌神": ForceEntry          // 克用神之六亲
  }
}

Line {
  "position": int,             // 1..6
  "yinYang": yinYang,
  "moving": moving,            // null / 老阳 / 老阴
  "纳甲": { "干": string, "支": string },
  "wuXing": wuXing,            // 该爻地支五行
  "liuQin": liuQin,
  "liuShen": liuShen,
  "shiYing": shiYing,          // 世/应/null
  "伏神": {                    // 仅当该爻下伏神时存在
    "干": string, "支": string,
    "liuQin": liuQin, "wuXing": wuXing,
    "feiFu": feiFu             // 飞伏生克
  } | null,
  "flags": {
    "旬空": boolean,
    "月破": boolean,
    "日冲": boolean
  }
}

Candidate {                    // 用神多处之一：见于变爻、日月，或现爻两现分不出
  "爻位"?: int,                // 现爻两现分不出：并列的本卦爻位
  "变爻位"?: int,              // 来源为变爻：变出用神的动爻爻位
  "日月"?: "月建" | "日辰",     // 来源为日月
  "支": string, "wuXing": wuXing,
  "wangShuai": wangShuai, "得令": boolean, "得日": boolean,
  "月破": boolean, "旬空": boolean, "日冲": boolean
}

ForceEntry {
  "liuQin": liuQin,
  "position": int | null,      // 所评估之爻；用神伏藏或见于变爻、日月时为 null
  "wangShuai": wangShuai,      // 在月建下的旺相休囚死
  "得令": boolean,             // 得月建之气
  "得日": boolean,             // 得日辰生扶
  "被日冲": boolean,
  "旬空": boolean,
  "月破": boolean,
  "发动": boolean,
  "huiTou": huiTou,            // 发动时的化进/化退/回头生克/化空
  "来源"?: "变爻" | "日月",     // 仅 assessment.用神：用神见于变爻或日月且只有一处时
  "变爻位"?: int, "日月"?: "月建" | "日辰"   // 同上，随来源二选一
}
```

---

## 三、实例（以「例 1 乾为天」填充，节选）

> 起卦：申月 庚寅日，问财运，静卦。用神＝妻财（财运）。

```jsonc
{
  "question": { "category": "财运", "text": "近期投资能否获利" },
  "castTime": {
    "localTime": "2026-08-12T10:30:00+08:00",
    "ganZhi": { "年": "丙午", "月": "丙申", "日": "庚寅", "时": "辛巳" },
    "月建": "申", "日辰": "庚寅", "旬空": ["午", "未"]
  },
  "palace": { "gua": "乾", "wuXing": "金", "type": "本宫" },
  "primary": {
    "上卦": "乾", "下卦": "乾", "name": "乾为天",
    "lines": [
      { "position": 1, "yinYang": "yang", "moving": null,
        "纳甲": {"干":"甲","支":"子"}, "wuXing":"水", "liuQin":"子孙",
        "liuShen":"白虎", "shiYing":"世", "伏神": null,
        "flags": {"旬空": false, "月破": false, "日冲": false} },
      { "position": 2, "yinYang": "yang", "moving": null,
        "纳甲": {"干":"甲","支":"寅"}, "wuXing":"木", "liuQin":"妻财",
        "liuShen":"玄武", "shiYing": null, "伏神": null,
        "flags": {"旬空": false, "月破": true, "日冲": false} },
      { "position": 3, "yinYang": "yang", "moving": null,
        "纳甲": {"干":"甲","支":"辰"}, "wuXing":"土", "liuQin":"父母",
        "liuShen":"青龙", "shiYing":"应", "伏神": null,
        "flags": {"旬空": false, "月破": false, "日冲": false} },
      { "position": 4, "yinYang": "yang", "moving": null,
        "纳甲": {"干":"壬","支":"午"}, "wuXing":"火", "liuQin":"官鬼",
        "liuShen":"朱雀", "shiYing": null, "伏神": null,
        "flags": {"旬空": true, "月破": false, "日冲": false} },
      { "position": 5, "yinYang": "yang", "moving": null,
        "纳甲": {"干":"壬","支":"申"}, "wuXing":"金", "liuQin":"兄弟",
        "liuShen":"勾陈", "shiYing": null, "伏神": null,
        "flags": {"旬空": false, "月破": false, "日冲": false} },
      { "position": 6, "yinYang": "yang", "moving": null,
        "纳甲": {"干":"壬","支":"戌"}, "wuXing":"土", "liuQin":"父母",
        "liuShen":"螣蛇", "shiYing": null, "伏神": null,
        "flags": {"旬空": false, "月破": false, "日冲": false} }
    ]
  },
  "changed": null,
  "yongShen": { "liuQin": "妻财", "positions": [2], "chosen": 2, "两现": false, "伏藏": false,
                "应爻为纲": false, "来源": "现爻", "候选": [] },
  "assessment": {
    "用神": { "liuQin":"妻财", "position":2, "wangShuai":"死",
              "得令":false, "得日":true, "被日冲":false,
              "旬空":false, "月破":true, "发动":false, "huiTou": null },
    "原神": { "liuQin":"子孙", "position":1, "wangShuai":"相",
              "得令":true, "得日":false, "被日冲":false,
              "旬空":false, "月破":false, "发动":false, "huiTou": null },
    "忌神": { "liuQin":"兄弟", "position":5, "wangShuai":"旺",
              "得令":true, "得日":false, "被日冲":true,
              "旬空":false, "月破":false, "发动":false, "huiTou": null }
  }
}
```

> 注：以上 assessment 旺衰已由引擎按"月令旺相休囚死"算出并经测试核验：申(金)月 → 用神妻财木**死**、原神子孙水**相**、忌神兄弟金**旺**；用神逢月破(申冲寅)、得日(日辰寅木同我)；忌神被日冲(日辰寅冲申)。（初版示例曾误标为"囚/死"，已修正。）引擎只给到这一层事实，是否"不利"由解读层综合判断。
>
> 同例用神妻财为木、月建为申：申是木之**绝**，日辰寅不是墓库。故 `assessment.用神.relations` 为 `{"绝": true, "长生态": {"月": "绝"}}`，无 `入墓`。上例节选未展开该纯增字段，形状见第五节。

---

## 四、设计要点回顾

- **assessment 也结构化**：把旺衰/空破/回头生克做成枚举字段，AI 只能在既定事实上推理，无法"重新理解"卦理（事实锁定的技术保证）。
- **原神/忌神随用神而定**：原神＝生用神之六亲、忌神＝克用神之六亲，引擎据用神五行自动定位。
- **变卦 lines 重新装卦**：变卦是一个完整的卦，其纳甲按变卦本身重排；六亲仍以本卦之宫的五行为「我」（《增删卜易·动变章》「變出之爻安六親者仍照正卦而推」，《卜筮正宗》遁之同人例「即變出己卯妻財」）。`changed` 不带宫字段：顶层 `palace` 是本卦之宫，下游不要按变卦所属之宫重算六亲。动爻的"回头生克"记录在本卦该爻的 assessment.huiTou。
- **前端可纯渲染**：primary.lines + changed 即可画出完整卦盘，无需任何额外计算。

---

## 五、断法关系（纯增事实）

引擎在上面的主体之外附加三处**事实标记**（五行·地支·纳甲查表，不含吉凶）。键缺省即该事实不成立；`随鬼入墓` 与 `绝` 只在成立时出现，值恒为 `true`。

Python 侧用 `TypedDict` 固定这些键，运行时仍是普通 `dict`：

| 结构 | 类型 |
|---|---|
| 顶层 `卦象关系` | `liuyao.relations.GuaLayerRelations` |
| `primary.lines[].relations` | `liuyao.relations.LineRelation` |
| `assessment.用神.relations` | `liuyao.relations.YongRelations` |

变卦 `changed.lines[].relations` 恒为 `{}`。用神伏藏、或一条生旺墓绝事实都没有时，不挂 `relations`。

### 卦象关系

| 键 | 取值 |
|---|---|
| `反吟` / `伏吟` | `"无"`｜`"内卦"`｜`"外卦"`｜`"内卦+外卦"`（先内后外） |
| `六合` | boolean。初四 / 二五 / 三六 三组地支皆六合 |
| `三合` | `[{ "五行": wuXing, "成局": "全"｜"半", "含动": boolean }]`。全＝三支齐，半＝中神加一支 |

### 逐爻 relations

| 键 | 取值 |
|---|---|
| `伏吟` / `反吟` / `动合` | `true`（只看动爻；成立才出现） |
| `合` | `["日合"]`、`["月合"]` 或 `["日合", "月合"]`（先日后月） |

### 用神 relations

| 键 | 取值 |
|---|---|
| `入墓` | `{ "type": string }`。`type` 由「日」「动」「化」按此顺序去重拼接：`"日"` `"动"` `"化"` `"日动"` `"日化"` `"动化"` `"日动化"` |
| `随鬼入墓` | `true`。动墓或化墓的那一爻六亲为官鬼 |
| `绝` | `true`。用神绝于日辰或月建 |
| `长生态` | `{ "日"?: "长生"｜"帝旺"｜"墓"｜"绝", "月"?: 同上 }`。只保留落到四要点上的一侧 |

十二长生锁定【水土同宫·长生在申】。`日`＝日墓，`动`＝某动爻地支为用神墓库，`化`＝用神动而变爻地支为墓库。


## 用神不上卦时的找法

用神六亲不在本卦现爻时，依次找变爻、日月、伏神，取到即止。依《卜筮正宗·用神不上卦诀》「正卦如無變又無，就將首卦六親攻」与《增删卜易》「若用神不現，卽以日月為用神」「飛爻變爻俱無用神者，始尋伏神」；变爻与日月的先后由产品负责人定为变爻在前。

- 变爻：动爻变出的地支，六亲照本卦之宫配，等于用神六亲。候选按爻位升序。
- 日月：月建或日辰的地支，按本卦之宫配出的六亲等于用神六亲。候选先月建、后日辰。
- 候选的顺序不表示优先。多于一处时 `两现` 为 true，`chosen` 为 null，引擎不取一。
- 来源为变爻或日月时，`伏藏` 为 false，各爻 `伏神` 为 null，`positions` 为 `[]`。
- `assessment`：只有一处候选时，`用神` 为该处的事实，`position` 为 null，另带 `来源` 与 `变爻位` 或 `日月`；多处时不给 `用神`。`原神`、`忌神`、`仇神` 照常给出。用神不挂 `relations`。

0.2.0 起 `伏藏` 只表示来源为伏神。旧版在用神不在现爻时一律为 true。

## 用神两现、多现

用神六亲在本卦现爻出现两处以上时，按持世、临月建日辰、月破、旬空四条依次往下比。依《增删卜易·两现章》野鹤「舍其不空，而用旬空，舍其不破，而用月破」与《卜筮正宗·第十七问》「舍其閒爻而用持世，舍其無權而用月日，舍其不破而用月破，舍用不空而用旬空」；先后照第十七问原序，古法舍休囚用旺相、舍静用动、舍被伤用不伤三条不用，均由产品负责人定。

- 持世：该爻为世爻。临月日：该爻地支与月建或日辰相同。月破：该爻地支为月建所冲。旬空：该爻地支落在日柱旬空。
- 某条只命中一处就取它；命中多处，只在这几处里比下一条；一处都没命中，跳过这条。
- 四条比完仍剩多处时：`chosen` 为 null，`两现` 为 true，`候选` 按爻位升序列出剩下的几处（带 `爻位`），不给 `assessment.用神`；`原神`、`忌神`、`仇神` 照常给出。
- 动爻不参与比较。

0.3.0 起现爻两现时 `chosen` 可能为 null。旧版按动、空破、临世应、得月日生扶、近世爻排序，总能取出一处。
