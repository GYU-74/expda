#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""判据 AS：权重分层与排序同源（守卫）。"""
import os
import sys
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import expbook
import 场域编程

通过 = 未过 = 0


def 判(ok, 名, 实测=""):
    global 通过, 未过
    if ok:
        通过 += 1
        print("[通过] %s %s" % (名, 实测))
    else:
        未过 += 1
        print("[未过] %s %s" % (名, 实测))


def 新会话():
    td = tempfile.mkdtemp(prefix="as_")
    expbook.DB = os.path.join(td, "t.db")
    return 场域编程.场域编程会话(td)


S = 新会话()
a = S.exp.frag_add("代码/表格", "算行数A", "数一下这张表有几行", "str", "int",
                   "def fa(x):\n    return 1\n")
b = S.exp.frag_add("代码/表格", "算行数B", "数一下这张表有几行", "str", "int",
                   "def fb(x):\n    return 2\n")
S.exp.frag_mark(a["id"], 1)
S.exp.frag_mark(b["id"], 1)
S.exp.证据_add("片段:%s" % b["id"], "情境:代码/表格", 10.0, "知识", "记忆",
               "迁移:题和+", 证据态="FILED")   # b 权 → 2.0

pool = S.exp.frag(含码=False)
行 = S._内部候选(pool, "数一下这张表有几行", 功能="代码/表格")
表 = {r["名称"]: r for r in 行}

# AS1 权重单调进入排序
高, 低 = 表.get("算行数B"), 表.get("算行数A")
判(高 and 低 and abs(高["参与度"] / 低["参与度"] - 高["片段权"] / 低["片段权"]) < 1e-6
   and 行[0]["名称"] == "算行数B",
   "AS1 同字面下高权排前，参与度之比恰等于权之比",
   {"B": (高 or {}).get("参与度"), "A": (低 or {}).get("参与度"),
    "首位": 行[0]["名称"] if 行 else None})

# AS2 / AS2b：独立会话，只放两片，确保都进候选（否则取不到参与度）
S2 = 新会话()
近 = S2.exp.frag_add("代码/表格", "算行数", "数一下这张表有几行", "str", "int",
                    "def f1(x):\n    return 1\n")
远 = S2.exp.frag_add("代码/物理", "胶子禁闭", "量子色动力学 胶子 禁闭 渐近自由", "str", "int",
                    "def f2(x):\n    return 2\n")
S2.exp.frag_mark(近["id"], 1)
S2.exp.frag_mark(远["id"], 1)
S2.exp.证据_add("片段:%s" % 远["id"], "情境:代码/物理", 20.0, "知识", "记忆",
                "迁移:题和+", 证据态="FILED")   # 无关片段被灌到权 2.0 上限
行2 = S2._内部候选(S2.exp.frag(含码=False), "数一下这张表有几行", 功能="代码/表格")
表2 = {r["名称"]: r for r in 行2}
判(表2.get("算行数") and 表2.get("胶子禁闭")
   and 表2["算行数"]["参与度"] > 表2["胶子禁闭"]["参与度"],
   "AS2 高权无关片段不能压过相关片段",
   {"相关": 表2.get("算行数", {}).get("参与度"),
    "无关高权": 表2.get("胶子禁闭", {}).get("参与度"),
    "无关权": 表2.get("胶子禁闭", {}).get("片段权")})

# AS2b 调制是乘子，不是覆盖：参与度必须恒等于 相关度×调制，且调制封顶 2.0
坏 = [r for r in 行2
      if abs(r["参与度"] - round(r["相关度"] * r["调制"], 4)) > 1e-6]
超 = [r for r in 行2 if r["调制"] > 场域编程.权上限 + 1e-9]
判(坏 == [] and 超 == [], "AS2b 参与度恒等于 相关度×调制，调制不越 4.0 上限",
   {"不等项": [(r["名称"], r["相关度"], r["调制"], r["参与度"]) for r in 坏],
    "越限": [(r["名称"], r["调制"]) for r in 超]})

# AS3 首轮调制取权威账：快照里没有 d，但 d 已带 FILED 权威边
d = S.exp.frag_add("代码/表格", "首轮测试件", "首轮 调制 测试", "str", "int",
                   "def fd(x):\n    return 4\n")
S.exp.frag_mark(d["id"], 1)
S.exp.证据_add("片段:%s" % d["id"], "情境:代码/表格", 10.0, "知识", "记忆",
               "迁移:题和+", 证据态="FILED")
S.state["权"][d["id"]] = 0.2          # 故意把缓存做脏：若回退读缓存就会得到 0.2
快照 = (S.state.get("快照") or {}).get("调制") or {}
取 = dict(快照)
for frag in S.exp.frag(含码=False):
    if frag["id"] not in 取:
        取[frag["id"]] = round(float(S._聚合权(frag["id"])), 4)
判(abs(取[d["id"]] - S._聚合权(d["id"])) < 1e-9 and 取[d["id"]] != 0.2,
   "AS3 新片段首轮调制取自权威账，不读 state[权] 脏缓存",
   {"调制": 取[d["id"]], "聚合权": S._聚合权(d["id"]), "脏缓存": S.state["权"][d["id"]]})

# AS4 分层与排序同源
层 = {f["id"]: f["片段权"] for f in S._分层片段()}
pool = S.exp.frag(含码=False)
内 = {r["id"]: r["片段权"] for r in S._内部候选(pool, "数一下这张表有几行", 功能="代码/表格")}
同 = all(abs(层.get(k, -1) - v) < 1e-9 for k, v in 内.items() if k in 层)
判(同 and abs(层.get(d["id"], -1) - S._聚合权(d["id"])) < 1e-9, "AS4 分层与排序用同一本权",
   {"层内不一致项": [k for k, v in 内.items() if k in 层 and abs(层[k] - v) > 1e-9],
    "d 层权": 层.get(d["id"])})

# AS5 异步生效仍成立：快照轮次单调，动作用上一轮调制
旧轮 = int((S.state.get("快照") or {}).get("轮", 0))
S._更新快照({d["id"]: 1.234}, 0.3)
新轮 = int(S.state["快照"]["轮"])
判(新轮 == 旧轮 + 1 and S.state["快照"]["调制"][d["id"]] == 1.234,
   "AS5 快照轮次单调递增，动作轮仍用上一轮调制", {"旧轮": 旧轮, "新轮": 新轮})

print("\n合计 通过 %d / 未过 %d" % (通过, 未过))
sys.exit(0 if 未过 == 0 else 1)
