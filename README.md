# expda：expbook skill 包

双面经验册（跨域联想 + 契约比较）的可安装技能包。
包住命令执行、自动记录成功与失败、跨域检索同结构历史、按可编辑契约做两两比较（只比不选）。

## 该看哪个文件

| 你现在的情况 | 看这个 |
|---|---|
| 准备装、还没决定用哪个 description 版本 | **`INSTALL.md`**（安装位置 + 三版本选择说明书） |
| 已经装好，想知道怎么用 | **`SKILL.md`**（命令一览、工作流、指标读法、边界） |
| 想换触发策略 | `python3 setdesc.py --list` 然后 `python3 setdesc.py A|B|C` |
| 想先弄自己的比较准则 | `contract.example.txt` → `contract import` |

## 包内容

```
expbook/
  expbook.py             主程序（单文件，零依赖可跑；装 sentence-transformers 后启用 384 维语义向量）
  SKILL.md               技能定义，含 A/B/C 三版 description（当前生效 A）
  setdesc.py             一键切换 description，带备份与校验
  contract.example.txt   契约示例，每行一条判据
  protocol.example.txt   验证协议示例，每行一道闸（G1–G7）
  codepolicy.example.txt 代码禁令示例，命中即拒绝执行
  frags.example.json     片段库示例（4 段，可自检、可组合）
  frags.assoc.json       跨域联想示例（日志域片段）
  test_expbook.py        整套回归（35 项：契约/协议/代码闸/片段/组合/记账）
  INSTALL.md             安装与选择说明书
  README.md              本文件
```

## 最小安装

```bash
mkdir -p ~/.agents/skills/expbook
cp expbook.py SKILL.md ~/.agents/skills/expbook/
python expbook.py doctor --json        # 验证
```

Windows 用 `%USERPROFILE%\.agents\skills\expbook`。详细路径对照与验证方法见 `INSTALL.md`。

## 关于 ZIP

平台不支持生成 `.zip`，因此按解压后的目录形态交付：整个 `expbook` 文件夹拷走即可，等价于一个压缩包。

## 当前状态

v3：契约全量可编辑（`add`/`del`/`set`/`import`/`reset`）、`import` 批量灌错题、
`--judge` 接本地模型（默认走 `EXPBOOK_JUDGE`，双向跑吃掉位置偏差）、
`stats` 跨域连通度、`drive` 结构缺口、`export pair|qa`。

v4：新增**验证协议**。`protocol` 可编辑五道闸，`verify` 跑 claim 后只给三种
裁决（已验证 / 失败 / 未验证），纯文字声明一律判未验证；`--reps` 要求可复算，
证据留输出尾部与 sha256。新增表 `protocol`、`verify`，`doctor` 显示协议与验证计数。

v4.1：新增**代码成品闸** `verify-code`。静态禁令（AST 扫描）+ 语法 + 运行 + 断言 +
证据，六道闸；G2/G3 未过时**拒绝执行**（fail-closed），命中 `os.system` 之类不再"先跑再说"。
`codepolicy` 可导入扩充禁令；失败自动进错题册，成功进成功路径。

v5：新增**组策略箱**（`frag` + `compose`）。片段带签名 `fin->fout`、需求关键词和自检；
组合按类型链搜索，每步都要需求命中，断链就拒绝并列出“可用类型链”；
拼出的代码必须过 `verify-code` 六道闸，只有已验证才打印并落盘到 `compose_out/`。
新增表 `frag`、`compose`；`doctor` 显示片段数与组合数。

v5.1：`compose` 接入**联想**（跨域放宽）。直接拼链失败时，放开功能域按需求检索；
命中后在输出中标注“联想引入”，写入 `assoc` 表留痕。联想只找候选，
最终仍须过类型链与 `verify-code`；`--no-assoc` 可关闭以对比。

v5.2：`verify-code` 增加**红态**（`--mutate "旧=>新"`）。变异后仍通过判「假绿」并整体失败；
变异点未命中直接失败。回归扩到 35 项，含红态成立、假绿、变异点未命中三种。
