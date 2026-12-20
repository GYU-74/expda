# expbook 安装与选择说明书

这份说明书解决两件事：**装到哪、怎么装**，以及**description 三个版本你到底选哪个**。
你现在还没决定好用哪个版本，没关系——照默认装完就能用，之后随时一键换，**换版本不会丢任何已记录的数据**。

---

## 〇、包里有什么

```
expbook/
  expbook.py             主程序（单文件，零依赖可跑）
  SKILL.md               技能定义（frontmatter 里的 description 就是三个版本在打的台）
  setdesc.py             一键切换 description 的小工具（A / B / C）
  contract.example.txt   契约示例（每行一条判据，拿去 contract import）
  INSTALL.md             本说明书
  README.md              包的总入口
```

真正必须进技能目录的是 **SKILL.md + expbook.py**，其余三个放不放都不影响运行。

---

## 一、先挑一档安装位置

| 档 | 装到哪 | 生效范围 | 适合谁 |
|---|---|---|---|
| **1 全局技能** | `~/.agents/skills/expbook/` | 所有项目的对话都能调用 | 想让 AI 主动帮你记坑（推荐） |
| **2 项目技能** | `你的仓库/.agents/skills/expbook/` | 只有这个项目 | 只想在某个项目里用 |
| **3 纯命令行** | 随便放，不进技能目录 | 你自己敲命令 | 不想让 AI 自动介入 |

按你截图里那几档路径，完整对照：

| 工具档 | 全局路径 | 项目路径 |
|---|---|---|
| Agents skill（开放标准，你截图里是**开着的**） | `~/.agents/skills` | `.agents/skills` |
| MiMoCode skill（始终启用） | `~/.config/mimocode/skills`、`~/.mimocode/skills` | `.mimocode/skills` |
| Claude skill | `~/.claude/skills` | `.claude/skills` |
| Codex skill | `~/.codex/skills` | `.codex/skills` |
| OpenCode skill | 同理，对应 `*/skills` | 同理 |

**选档 1 + Agents 路径最省事**：一份技能，MiMoCode / Claude / Codex 只要开了对应开关就都能读，不用维护好几份。

---

## 二、安装（档 1 为例，三分钟）

**Windows（你截图里是 `~\.config\mimocode\` 这种写法，应该是 Windows）**

```bat
mkdir "%USERPROFILE%\.agents\skills\expbook"
copy expbook.py SKILL.md setdesc.py contract.example.txt README.md INSTALL.md "%USERPROFILE%\.agents\skills\expbook\"
```

**macOS / Linux**

```bash
mkdir -p ~/.agents/skills/expbook
cp expbook.py SKILL.md setdesc.py contract.example.txt README.md INSTALL.md ~/.agents/skills/expbook/
```

**可选但强烈建议**（不装也能跑，只是跨域召回会明显变弱）：

```bash
pip install sentence-transformers
```

**建议顺手设的变量**（不是必需）：

```bash
export EXPBOOK_DB=~/.expbook.db                      # 数据库放哪，不设就是默认值
export EXPBOOK_JUDGE="ollama run qwen2.5:0.5b"       # 本地评审模型，不设 compare 走启发式粗筛
```

---

## 三、确认装上了

两个层面各验一次。

**A. 主程序能跑**（跟技能系统无关，先证明代码本身没问题）

```bash
cd 你的expbook目录
python expbook.py doctor --json
```

看到 `{"db": "...", "semantic": true/false, "exp": 0, ...}` 就说明程序 OK。
`semantic` 是 `false` 表示没装 sentence-transformers，已退回词面相似度，能用但跨域弱。

**B. 技能被识别**：重启客户端，在技能列表里找 `expbook`。

没出现的话，**九成是这三个原因**：

1. **文件夹名和 `name` 不一致**——文件夹叫 `expbook`，frontmatter 里就得是 `name: expbook`。
   跑 `python3 setdesc.py --verify` 会直接告诉你一致性如何。
2. **frontmatter 格式错**——`---` 必须是文件的**第一行**，前面不能有空行或 BOM。
3. **层级多套了一层**——要的是 `skills/expbook/SKILL.md`，不是 `skills/expbook/expbook/SKILL.md`。

对应开关也要确认是开的（比如你截图里 Claude / Codex 那两档是关的，放那儿就不读）。

---

## 四、三个版本怎么选（重点）

### 先讲清：description 是干什么的

技能目录里放着的不是一个会自己醒的东西，而是一行**简介**。AI 每轮只看这行简介来决定
"这活儿我该不该用它"。所以这行字写的词，直接决定**触发率**。
三个版本**功能完全一样**，差别只是这行字的"激进程度"。

### 对照表

| | A 宽触发 | B 精准触发 | C 场景驱动 |
|---|---|---|---|
| 一句话 | 见到报错/对比就想用 | 只在明确要做经验记录时用 | 列举五种具体情境 |
| 误触发 | 偏多 | 最低 | 低 |
| 漏触发 | 最低 | 偏多 | 低 |
| 上下文占用 | 中（约 110 字） | 中（约 120 字） | 高（约 140 字） |
| 跨客户端稳定性 | 好 | 一般（依赖模型理解"用于三件事"的结构） | **最好** |
| 适合谁 | 新手期、希望它主动 | 老手、自己会敲命令、嫌它吵 | 你要在 MiMoCode / Claude / Codex 之间搬 |

### 决策树（照着走）

```
你刚开始用，还没建立习惯？
  ├─ 是 → 选 A（默认已启用，不用做任何事）
  └─ 否 → 你介意 AI 自己跳出来用它吗？
            ├─ 介意，我更想手动控制 → 选 B
            └─ 不介意 → 你会同时在两三个客户端里用它吗？
                        ├─ 会 → 选 C（换工具时命中最稳）
                        └─ 不会 → 继续用 A
```

### 我的建议

**先按默认的版本 A 用一到两周**。理由很实在：expbook 的价值在**自动**——
你越是想不起来用它，它越该自己跳出来。误触发一次的代价是多做一次检索，
漏触发一次的代价是这个坑白踩了。**不对称，所以偏宽。**

用下来如果它太吵，切 B；如果发现它在某些客户端不跳出来，切 C。
三个版本都是"改一行字"的事，随时反悔。

### 怎么换

```bash
cd expbook
python3 setdesc.py --list       # 先看三版本全文，确认当前生效哪个
python3 setdesc.py B            # 换到 B（自动备份 SKILL.md.bak，可回滚）
python3 setdesc.py A --dry-run  # 只预览不落盘
python3 setdesc.py --verify     # 换完体检一下
```

手改也行：把 frontmatter 里 `description:` 那一行整行替换成 `--list` 打出来的对应文本，**别动 `name`**。

改完要**重启客户端或让它重新加载技能列表**才生效——缓存的关系。

---

## 五、装完先跑这五条（冒烟测试）

```bash
# 1 自检
python expbook.py doctor --json

# 2 登记一条教材骨架
python expbook.py book add --path "ELF/程序头/对齐" \
  --content "p_align 必须为 2 的幂；filesz 与 memsz 差额来自对齐填充" --tags ELF,对齐

# 3 记一条报错，然后换个域去查它，应能看到 <-> 跨域联想
python expbook.py run --feature ELF对齐 --step cmp_filesz --note "填充未计入" -- cat /nope/x
python expbook.py match --feature 网络超时 "filesz mismatch: 8 bytes differ"

# 4 两条路径二选一，只比不选
python expbook.py compare --feature ELF对齐 \
  "把 filesz 加上对齐填充再比较，根因是 p_align" "把阈值放宽到 16 字节绕过检查"

# 5 换成你自己的契约
python expbook.py contract import contract.example.txt
python expbook.py contract show
```

五条都正常，就可以开始把你那几个 G 的错题灌进来了：

```bash
python expbook.py import errors.txt --dry-run --json   # 先看怎么解析
python expbook.py import errors.txt --auto-feature     # 确认后真写
```

---

## 六、常见疑问

**`--json` 要写在哪？**
都行。`python expbook.py doctor --json` 与 `python expbook.py --json doctor` 等价，本包已兼容两种位置。

**跨域老是"无命中"怎么办？**
先看 `doctor` 的 `semantic`。没装 sentence-transformers 时是词面相似度，门槛自动降到 0.16；
装上语义模型后门槛回到 0.55。想手动收紧/放宽：`export EXPBOOK_MIN_SCORE=0.3`。
数值是越小越容易命中（但误联想会变多），别只靠调门槛，装上语义模型才是正解。

**换 description 会不会丢数据？**
不会。它只是 `SKILL.md` 里的一行文字，跟数据库（`expbook.py` 写的 SQLite）完全无关。

**能不能两个版本混着用？**
不能同时生效——frontmatter 只有一个 `description` 字段。但你可以把 B 的最后一句
（"不用于普通的一次性命令执行"）手工接到 A 后面，得到"A 的宽 + B 的边界"，这是最实用的混搭。

**MiMoCode 和 Claude 能共用同一份吗？**
能。放 `~/.agents/skills/expbook/`（开放标准路径），把对应档的开关打开即可，不用拷两份。
数据库默认是绝对路径 `~/.expbook.db`，所以**同一台机器上多个客户端天然共用同一个经验册**——
这通常是你要的效果。若想隔离，给不同客户端设不同的 `EXPBOOK_DB`。

**Windows 上 `~` 不认怎么办？**
换成 `%USERPROFILE%`，或用绝对路径 `C:\Users\你的名\.expbook.db`。

**怎么改回去 / 卸载？**
改回去：`python3 setdesc.py A`，或直接删 `SKILL.md.bak` 之外留着的备份手动还原。
卸载：删掉技能目录下的 `expbook` 文件夹即可。数据在 `~/.expbook.db`，想留就留，
以后重装直接接着用；想清掉就顺手删了这个文件。

**契约和 description 有什么区别，都是"设置"？**
两件事，别混：
- `description` 管**什么时候被想起来**（AI 侧的开关）。
- `contract` 管**判谁更好**（业务侧的准则）。
契约条数、内容都不校验，五条只是出厂默认，你完全可以设成自己的十条二十条。

---

## 七、一句话总结

装进 `~/.agents/skills/expbook/` → `doctor` 跑通 → 用默认版本 A →
`import` 把旧错题灌进来 → 跑两周嫌吵再 `setdesc.py B`。
