#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""判据 BM：_frag_score 缺键与空权重的健壮性。"""
import os
import sys
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import expbook

通过 = 未过 = 0


def 判(ok, 名, 实测=""):
    global 通过, 未过
    if ok:
        通过 += 1
        print("[通过] %s %s" % (名, 实测))
    else:
        未过 += 1
        print("[未过] %s %s" % (名, 实测))


def 试(名, f, 期望=None):
    try:
        v = expbook._frag_score("统计行列", f)
    except Exception as e:
        判(False, 名, "%s: %s" % (type(e).__name__, e))
        return None
    判(期望 is None or abs(v - 期望) < 1e-9, 名, v)
    return v


# BM1/BM2 缺键不抛错
试("BM1 缺 need 不抛 KeyError", {"name": "甲"})
试("BM2 缺 name 不抛 KeyError", {"need": "统计 行列"})

# BM3 _weight=None 等价于不传
a = expbook._frag_score("统计行列", {"name": "统计行列数", "need": "统计 行列", "_weight": None})
b = expbook._frag_score("统计行列", {"name": "统计行列数", "need": "统计 行列"})
判(abs(a - b) < 1e-9 and a > 0, "BM3 _weight=None 按 1.0 计", {"None": a, "缺省": b})

# BM4 _weight=0.0 必须仍是 0，不能被 or 吞成 1.0
试("BM4 _weight=0.0 得 0 分", {"name": "统计行列数", "need": "统计 行列", "_weight": 0.0}, 0.0)

# BM5 name/need 为 None
试("BM5 name=None need=None 得 0 分", {"name": None, "need": None}, 0.0)

# BM6 负权截断到 0
试("BM6 _weight=-3.0 截断到 0", {"name": "统计行列数", "need": "统计 行列", "_weight": -3.0}, 0.0)

# BM7 _chain 里混入缺 need 的候选，不得中断组链
td = tempfile.mkdtemp(prefix="bm_")
expbook.DB = os.path.join(td, "t.db")
import 场域编程
S = 场域编程.场域编程会话(td)
pool = [dict(f) for f in S.exp.frag(含码=False)]
for f in pool:
    f["_weight"] = 1.0
坏 = {"id": "bad1", "name": "无名片段", "fin": "list[list[str]]", "fout": "dict",
      "feature": "代码/表格", "source": "", "code": ""}   # 没有 need 键
pool.append(坏)
try:
    ch, err = S.exp._chain(pool, "统计这张销售表有几行几列，输出 JSON", "any", "str")
    # 只验「不中断、能出链」；选中哪条由 L 覆盖决定，不属于健壮性判据的范围。
    判(ch is not None and len(ch) >= 2,
       "BM7 缺 need 候选混入后 _chain 正常出链", [f["name"] for f in ch] if ch else err)
except Exception as e:
    判(False, "BM7 缺 need 候选混入后 _chain 正常出链", "%s: %s" % (type(e).__name__, e))

print("\n合计 通过 %d / 未过 %d" % (通过, 未过))
sys.exit(0 if 未过 == 0 else 1)
