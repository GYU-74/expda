# -*- coding: utf-8 -*-
"""判据 AM：锚接入决策（写入、定档、缓存）。

运行：python3 _验收_场域锚接入.py
"""
import hashlib
import os
import sys
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import expbook as E
import 场域编程 as F

PASS, FAIL = [], []
断言 = [r'regex:"rows"\s*:\s*3', r'regex:"cols"\s*:\s*2']
需求 = "统计表格行列并输出 JSON"
样例 = os.path.join(BASE, "样例_锚", "MZP2")


def check(tid, name, cond, detail=""):
    (PASS if cond else FAIL).append((tid, name, bool(cond), detail))
    print("[%s] %s %s  %s" % ("通过" if cond else "未过", tid, name, detail))


def sha12(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def 会话(tag):
    d = tempfile.mkdtemp(prefix="am_" + tag + "_")
    with open(os.path.join(d, "t.csv"), "w", encoding="utf-8") as f:
        f.write("3,7\n5,2\n9,4\n")
    return d, F.场域编程会话(d)


def main():
    # AM1：空锚不降级——3 次成功后聚合权仍 1.3，题和打档仍 FILED
    d, s = 会话("main")
    for _ in range(3):
        s.执行(需求, 断言, 输入="t.csv")
    权 = {fid: s._聚合权(fid) for fid in s.state["权"]}
    边 = E.证据_列表(上限=9999)
    题边 = [r for r in 边 if r["来源"].startswith("迁移:题和")]
    check("AM1", "空锚不降级：聚合权仍 1.555，题和仍 FILED，15 条边锚全空",
          all(abs(v - 1.555) < 1e-9 for v in 权.values()) and
          all(r["证据态"] == "FILED" for r in 题边) and
          all(r["锚"] == "" for r in 边),
          {"权": 权, "题和档": sorted({r["证据态"] for r in 题边}),
           "空锚": sum(1 for r in 边 if not r["锚"]), "总": len(边)})

    # AM2：带锚未登记不计权威
    目标 = next(iter(s.state["权"]))
    E.证据_add("片段:%s" % 目标, "情境:代码/表格", 30.0, "知识", "记忆", "迁移:题和+",
              证据态="FILED")
    满权 = s._聚合权(目标)
    锚串 = ("v1|源=MZP2双层样例.家语:%s|工具=编码器_b2135.elf:%s|中=产物.elf:cfca2c8d0b51"
            "|产物=双层样例.mzp2:266d37223c0d|行为=zlib像素/adler:1dee05fb+1dee03fd"
            % (sha12(os.path.join(样例, "MZP2双层样例.家语")),
               sha12(os.path.join(样例, "编码器_b2135.elf"))))
    c = E.db()
    c.execute("UPDATE 证据边 SET 锚=? WHERE id=?",
              (锚串, E._证据id("片段:%s" % 目标, "情境:代码/表格")))
    c.commit()
    c.close()
    未登记权 = s._聚合权(目标)
    check("AM2", "带锚未登记：+30 先给 2.374，加锚但未登记回 1.0",
          abs(满权 - 2.374) < 1e-9 and abs(未登记权 - 1.0) < 1e-9,
          {"加锚前": 满权, "加锚未登记": 未登记权, "缓存": E.锚_定档(锚串)})

    # AM3：登记后生效
    态, 明 = E.证据_登记锚("片段:%s" % 目标, "情境:代码/表格", 锚串, 样例)
    登记后权 = s._聚合权(目标)
    check("AM3", "登记真样例锚：缓存 FILED，聚合权回 2.374",
          态 == "FILED" and E.锚_定档(锚串) == "FILED" and abs(登记后权 - 2.374) < 1e-9,
          {"态": 态, "缓存": E.锚_定档(锚串), "权": 登记后权,
           "产物": 明.get("产物"), "行为": 明.get("行为")})

    # AM4：失效锚降级
    目标2 = [fid for fid in s.state["权"] if fid != 目标][0]
    E.证据_add("片段:%s" % 目标2, "情境:代码/表格", 30.0, "知识", "记忆", "迁移:题和+",
              证据态="FILED")
    篡锚 = 锚串.replace("产物=双层样例.mzp2:266d37223c0d",
                        "产物=双层样例.mzp2:266d37223c0e")
    态4, 明4 = E.证据_登记锚("片段:%s" % 目标2, "情境:代码/表格", 篡锚, 样例)
    失效权 = s._聚合权(目标2)
    check("AM4", "失效锚降级：产物 sha 改一位 → UNRESOLVED，不计权威",
          态4 == "UNRESOLVED" and E.锚_定档(篡锚) == "UNRESOLVED" and
          abs(失效权 - 1.0) < 1e-9,
          {"态": 态4, "缓存": E.锚_定档(篡锚), "权": 失效权, "原因": 明4.get("原因")})

    # AM5：_聚合权 永不跑子进程（桩掉 subprocess.run 计数）
    原run = E.subprocess.run
    计数 = {"n": 0}

    def 桩(*a, **kw):
        计数["n"] += 1
        return 原run(*a, **kw)

    E.subprocess.run = 桩
    try:
        for _ in range(5):
            s._聚合权(目标)
            s._聚合权(目标2)
        s._内部候选(s.exp.frag(), 需求, None, 0.3, "代码/表格")
    finally:
        E.subprocess.run = 原run
    check("AM5", "连续聚合与检索：子进程调用数为 0（只读缓存，不复算）",
          计数["n"] == 0, {"子进程调用": 计数["n"]})

    check("AM6", "不回归（AE2/AF1/AG2/AK5 由主套件保证，本套无新增失败）",
          not FAIL, {"未过": [x[0] for x in FAIL]})

    print("\n合计 通过 %d / 未过 %d" % (len(PASS), len(FAIL)))
    for row in FAIL:
        print("未过：", row)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
