---
name: expbook
description: "经验册与实验对比工具。凡是执行会失败的命令、调试报错、对比两个方案优劣、或需要沉淀这次踩的坑时使用。提供命令包装自动捕获错误、跨领域检索相似历史、按可编辑契约做A/B判定、批量导入既有错题、导出训练数据。"
---

# expbook · 双面经验册

> **当前生效的是版本 A（宽触发）**。A/B/C 三版本全文都在下面「三版本切换」一节。
> 想换直接跑 `python3 setdesc.py B`，改的只是这一行描述，**已记录的错题、对比、教材数据全都不受影响**。
> 还没决定好用哪个，先看同目录 `INSTALL.md` 的选择说明。

一个包住命令执行的 CLI 经验册。它**不训练模型、不做决策**，只做三件事：
自动记录失败与成功、跨域检索同结构历史、按固定契约做两两比较（只比不选）。
所有子命令支持 `--json`（写在全局位置或子命令后面都认），便于小模型当扩展命令解析。

## 一、三版本切换（description 决定触发率）

`description` 是技能唯一被模型看见的一行，写得好不好直接决定它会不会被想起。
三个版本对应的**能力完全相同**，区别只在触发倾向：宽窄、误触发率、上下文占用。

### 版本 A：宽触发（当前生效，日常推荐）

```yaml
---
name: expbook
description: "经验册与实验对比工具。凡是执行会失败的命令、调试报错、对比两个方案优劣、或需要沉淀这次踩的坑时使用。提供命令包装自动捕获错误、跨领域检索相似历史、按可编辑契约做A/B判定、批量导入既有错题、导出训练数据。"
---
```

把失败、报错、对比、踩坑这些高频词都埋进去了，调试场景下几乎必然被想起。
代价是简单问题上也可能多跳一次。但**误触发成本很低**（多跑一次检索），
**漏触发成本很高**（坑白踩了），所以默认用它。

### 版本 B：精准触发（嫌吵，或你已习惯手动调用）

```yaml
---
name: expbook
description: "结构化实验记录系统。用于三件事：(1) 用 run 包装命令以自动记录失败并检索同结构历史经验；(2) 用 compare 依据契约准则对两个方案做只比不选的判定；(3) 用 export 导出QA或偏好对数据。不用于普通的一次性命令执行。"
---
```

明确划边界，最后一句「不用于普通的一次性命令执行」能有效压制误触发。
适合你已经形成 `python expbook.py ...` 的手动习惯，只希望模型在真正需要时才介入。

### 版本 C：场景驱动（跨客户端 / 追求命中最稳）

```yaml
---
name: expbook
description: "当你遇到以下情况时使用本技能：命令执行失败想看有没有类似历史；同一个错误在不同项目里反复出现；需要在两个修复方案之间做选择但不确定依据；想把一批历史报错批量入库；想导出微调数据。关键词：报错、失败、根因、对比方案、经验沉淀、错题本、契约判定。"
---
```

用「当你遇到以下情况」列举句式，对模型最好理解，命中率最高，也最容易被不同厂商
的解析器正确识别。代价是文本偏长，占一点上下文。

### 怎么换

```bash
cd expbook
python3 setdesc.py --list          # 三版本全文 + 当前生效哪个
python3 setdesc.py B               # 切到 B（写盘前自动备份 SKILL.md.bak）
python3 setdesc.py A --dry-run     # 只预览结果，不落盘
python3 setdesc.py --verify        # 体检：frontmatter 能否被解析、name 与目录名是否一致
```

手改也行：只替换 frontmatter 里 `description:` 那一行，`name` 千万别动。

## 二、依赖与开关

零依赖即可运行（自动退回词面相似度）；装上语义模型则启用 384 维向量，跨域召回显著变强。

```bash
pip install sentence-transformers        # 可选，强烈建议
export EXPBOOK_DB=~/.expbook.db          # 库位置
export EXPBOOK_MODEL=all-MiniLM-L6-v2    # 换 embedding 模型
export EXPBOOK_JUDGE="ollama run qwen2.5:0.5b"   # 评审命令（可选）
export EXPBOOK_JUDGE_TIMEOUT=120
export EXPBOOK_MIN_SCORE=0.55          # 跨域命中门槛（不设则语义模式0.55/词面模式0.16）
```

## 三、命令一览

| 命令 | 作用 | 关键参数 |
|---|---|---|
| `run` | 包住命令、抓报错、自动入册 | `--feature`（必填）、`--step`、`--note`、`--record-success` |
| `match` | 跨域检索历史（错/成/教材一起捞） | `--feature`、文本 |
| `compare` | 按契约判 A/B 谁更好，不打分 | `--feature`、`--judge` |
| `contract` | 查看/增删改/导入比较准则 | `show`/`add`/`del`/`set`/`reset`/`import` |
| `verify` | 按验证协议跑 claim，只许三态：已验证/失败/未验证 | `--feature`、`--claim`、`--assert`、`--reps`、`--show` |
| `verify-code` | 代码成品闸：静态禁令 + 语法 + 运行 + 断言 + 红态，fail-closed | `--file`、`--assert`、`--reps`、`--mutate "旧=>新"`、`-- <运行命令>` |
| `frag` | 片段库：登记带签名/自检的单一函数 | `show`/`add`/`del`/`reset`/`import` |
| `compose` | 组策略箱：需求 → 类型链组合 → verify-code | `--need`、`--goal`、`--input`、`--assert`、`--json` |
| `protocol` | 查看/增删改/导入验证协议（五道闸） | `show`/`add`/`del`/`set`/`reset`/`import` |
| `codepolicy` | 查看/导入代码禁令（默认 7 条） | `show`/`reset`/`import` |
| `book` | 登记教材（结构骨架，参与检索） | `add --path --content --tags` / `show` |
| `import` | 批量灌入既有错题 | `path`、`--feature`/`--auto-feature`/`--dry-run` |
| `stats` | 按功能统计 + 跨域连通度 | `--json` |
| `drive` | 报告结构缺口（不指定目标） | `--json` |
| `export` | 导出训练数据 | `qa`（三段式）/ `pair`（对比对） |
| `doctor` | 自检：库、语义开关、条目数 | `--json` |

## 四、快速上手

```bash
# 1 登记教材骨架（路径式组织，不要平铺切块）
python expbook.py book add --path "ELF/程序头/对齐" \
  --content "p_align 必须为 2 的幂；filesz 与 memsz 差额来自对齐填充" --tags ELF,对齐

# 2 跑测试，失败自动入册，成功可选入册
python expbook.py run --feature ELF对齐 --step compare_filesz \
  --note "对齐填充未计入 filesz" --record-success -- pytest tests/

# 3 排查前先问册子（跨域命中会标 <->）
python expbook.py match --feature 网络超时 "filesz mismatch: 8 bytes differ"

# 4 两条候选路径二选一，只比不选
python expbook.py compare --feature ELF对齐 \
  "把 filesz 加上对齐填充后再比较，根因是 p_align" "把阈值放宽到 16 字节绕过检查"

# 5 批量导入既有错题（每行一条，或 msg|||note，或 JSONL）
python expbook.py import errors.txt --auto-feature
```

## 五、契约：整套比较的唯一人为输入

`contract show` 看当前准则；`add`/`del`/`set`/`import` 随便改，条数内容都不校验
（`import` 会跳过与现有完全相同的行，重复灌同一份文件不会堆出冗余判据）。
`compare` 每次运行**实时读取当前契约**，改完立即生效。带 `--judge` 时自动交换 A/B 跑两次，
不一致判平局，用来吃掉位置偏差；judge 接口约定：从 stdin 收提示词，往 stdout 回 `A`/`B`/`tie`。

## 五之二、验证协议：先验证，再下结论

`contract` 管“哪个方案更好”，`protocol` 管“这句话到底成不成立”。两者都实时读取、可编辑。

```bash
python expbook.py protocol show
python expbook.py protocol import protocol.example.txt

# 断言写法：contains:文本 / regex:模式 / eq:0 / ne:1 / empty / nonempty
python expbook.py verify --feature 行数统计 --claim "统计结果为3行" \
  --assert "contains:3" -- python3 -c "print(3)"

# 关键结论要求可复算：跑 3 次，每次都过才算已验证
python expbook.py verify --feature 行数统计 --claim "输出稳定" --reps 3 \
  --assert "regex:^[0-9]+$" -- python3 -c "print(7)"

python expbook.py verify --show          # 最近 50 条验证记录
```

裁决只有三种，**没有第四种**：

| 裁决 | 条件 | 退出码 |
|---|---|---|
| `verified` 已验证 | G1–G4 全过（`--reps>1` 时 G5 也须过） | 0 |
| `failed` 失败 | 退出码不符、断言不匹配、重复跑不一致 | 1 |
| `unverified` 未验证 | 无命令、无断言、无证据 | 1 |

硬约束：**纯文字声明无法通过**。没有命令就是未验证，不会因为“说得像”而被记成已验证。
失败与未验证都不会被改写成结论，也不会写进成功路径。

`G5 拒绝降级` 的含义：模型可以失败，但不能把失败说成“应该可以”。这条闸专门堵幻觉。

## 五之三、代码成品闸：verify-code

模型产出的代码，**必须先过 verify-code，过不了不许当成品输出**。

```bash
# 默认用当前解释器运行该文件
python expbook.py verify-code --feature 代码/统计 --claim "求二维表总和" \
  --file good.py --assert "contains:total 10"

# 指定运行命令（带参数、指定解释器）
python expbook.py verify-code --feature 代码/统计 --claim "入口可跑" \
  --file app.py --reps 2 --assert "contains:200" -- python3 app.py --port 0
```

六道闸：

| 闸 | 判定 | 不过则 |
|---|---|---|
| G1 | 文件存在且为 `.py` | 未验证 |
| G2 | AST 语法编译通过 | 失败，且**不执行** |
| G3 | 未命中禁令（`codepolicy`） | 失败，且**不执行** |
| G4 | 运行退出码等于期望值 | 失败 |
| G5 | 至少一条断言且全过 | 未验证（无断言）/ 失败（断言不符） |
| G6 | 有输出证据 | 未验证 |
| G7 | 红态：变异后必须失败 | 变异后仍通过 = 假绿，整体失败 |

红态（负例对照）：

```bash
python expbook.py verify-code --feature 代码/统计 --claim "断言覆盖真实行为" \
  --file calc.py --assert "contains:10" --mutate "x == 1=>x == 2"
# 变异后失败 -> 红态成立；变异后仍通过 -> 假绿，判失败
```

只有绿态（跑通）不能证明闸有效：拆掉保护还照样通过，说明断言没覆盖那段行为。


默认禁令（可 `codepolicy import` 扩充）：

```
eval / exec / compile / __import__ / os.system / os.popen / shutil.rmtree / shell=True
```

**fail-closed**：G2 或 G3 未过时，绝不执行代码。这是故意设计——命中禁令还去跑一遍，
等于把“验证”变成“试探”。

裁决与 `verify` 一致，且失败自动进错题册（`record` 为 `error`），
成功进成功路径，后续 `search` 能直接命中。

## 五之四、组策略箱：frag + compose

`verify-code` 是闸，`frag`/`compose` 才是“从片段拼出程序”的那层。

**片段必须满足**（`frag add` 会校验）：

- 恰好一个函数；
- 声明 `--fin` 输入类型、`--fout` 输出类型（如 `str`、`list[str]`、`dict`）；
- 声明 `--need` 关键词，决定需求怎么命中它；
- 起点片段必须有 `--source`（一条 Python 表达式，如 `Path(sys.argv[1]).read_text()`）；
- 建议给 `--probe` 自检表达式，自检失败（`probed=2`）的片段默认不参与组合。

**组合规则**（`compose`）：

1. 只选 `feature` 匹配、且自检未失败的片段；
2. 按 `fin -> fout` 做**类型链**搜索，每步还要求需求词面命中（分数 > 0）；
3. 拼不出完整链就**拒绝**，输出“可用类型链”，不猜、不补；
4. 拼出来后必须过 `verify-code` 六道闸；
5. 只有裁决为 `已验证` 才打印代码，并把成品落到 `compose_out/`；否则一行代码都不给。

```bash
# 登记（或 frag import frags.example.json）
python expbook.py frag add --feature 代码/表格 --name 统计行列数 \
  --need "统计 行数 列数" --fin "list[list[str]]" --fout dict \
  --code count_rows.py --probe "[['a','b']]"

# 组合 + 验证
python expbook.py compose --feature 代码/表格 --need "统计表格行数并输出 json" \
  --goal str --input sample.csv --assert 'regex:"rows":\s*3'
```

没有 `--assert` 时 `compose` 直接拒绝（退出码 2）：组合结果没有断言就只能是“未验证”，
按协议不得当成品输出。

**边界**：函数体来自片段库，**编排**（import 合并、main 调用链）是新生成的；
所以它能组合出库里没有的调用顺序，但组合不出库里没有的算法。

### 联想的接法（compose 第二层）

直接按 `feature + need` 拼不出链时，`compose` 会走一层联想（`--no-assoc` 可关）：

1. **跨域**：放开 `feature` 限制，全库按 `need` 找；
2. 命中后仍要过类型链和 `verify-code`，输出逐条标出“联想引入：某某（跨域：某域）”，
   并写入 `assoc` 表留痕。

```bash
# 日志域只有一段“统计日志行与告警”，起点的读文件片段在表格域
python expbook.py compose --feature 代码/日志 --need "分析日志行数并输出 json" \
  --goal str --input log.txt --assert 'contains:"signals": 2'
# 片段链：split_lines -> count_log_lines -> emit_json
# 联想引入：读文本并按行拆分（跨域：代码/表格）
```

关掉联想（`--no-assoc`）时，同一需求会被拒绝并提示“没有可作起点的片段”，
这就是联想开关的真实差别。

验收：`python test_expbook.py` 跑整套 32 项（契约、验证协议、代码闸、片段库、
组合与联想、记账），全过退出码 0；可用 `--keep` 保留临时库排查。


## 六、三个指标怎么读

- **跨域命中**（stats 末列）：某功能标识被其他域命中的次数。上升 = 联想通路在建立。
- **孤立域**（stats 单列）：从没跟别的域发生过结构对应 = 死档案。
- **错误悬空**（drive）：有错题但零成功记录的域 = 最该补可迁移解法的地方。`drive` 只报缺口，不下指令。

## 七、边界（务必知悉）

- 没装语义模型时是词面相似度，跨域召回明显变弱。
- `compare` 不带 `--judge` 是启发式粗筛，别当结论；接 judge 才是真判断。
- `export pair` 若用于偏好训练：平局已自动跳过；仍需警惕噪声标注与过度压制被拒样本。
- `export qa` 的「正确路径」是占位，需人工/强模型补完再用。
- 教材条目参与检索，不等于已注入模型权重，只是检索侧结构骨架。
