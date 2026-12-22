# -*- coding: utf-8 -*-
"""判据 AE：统一证据边表与迁移对照。

运行：python3 _验收_场域证据.py
"""
import os
import sqlite3
import sys
import tempfile
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import expbook as E
import 场域编程 as F

PASS, FAIL = [], []
断言 = [r'regex:"rows"\s*:\s*3', r'regex:"cols"\s*:\s*2']
需求 = "统计表格行列并输出 JSON"


def check(tid, name, cond, detail=""):
    (PASS if cond else FAIL).append((tid, name, bool(cond), detail))
    print("[%s] %s %s  %s" % ("通过" if cond else "未过", tid, name, detail))


def 会话(tag):
    d = tempfile.mkdtemp(prefix="ae_" + tag + "_")
    with open(os.path.join(d, "t.csv"), "w", encoding="utf-8") as f:
        f.write("3,7\n5,2\n9,4\n")
    return d, F.场域编程会话(d)


def 时刻清零():
    """把全部边的 `时间` 打成 1000，之后只有被重写的边才会带当前时间。"""
    c = E.db()
    c.execute("UPDATE 证据边 SET 时间=1000")
    c.commit()
    c.close()


def 被重写():
    return {r["结论"] + "|" + r["碎片"] for r in E.证据_列表(上限=9999) if r["时间"] != 1000}


def main():
    d, s = 会话("main")
    for _ in range(2):
        s.执行(需求, 断言, 输入="t.csv")

    # AE1：表结构
    c = E.db()
    cols = [r[1] for r in c.execute("PRAGMA table_info(证据边)").fetchall()]
    c.close()
    check("AE1", "证据边 11 字段齐全（原 8 + 证据态/锚/权限）",
          cols == ["id", "结论", "碎片", "权重", "区结论", "区碎片", "来源", "时间",
                   "证据态", "锚", "权限"],
          {"列": cols})

    # AE2：题和迁移（3 次成功 → +3；无失败）
    c = E.db()
    n题 = c.execute("SELECT COUNT(*) FROM 证据边 WHERE 来源 LIKE '迁移:题和%'").fetchone()[0]
    c.close()
    行 = [r for r in E.证据_列表() if r["来源"].startswith("迁移:题和")]
    check("AE2", "题和迁移：正计数写成 +N 边，区=知识→记忆",
          n题 > 0 and all(r["区结论"] == "知识" and r["区碎片"] == "记忆"
                          and r["权重"] > 0 for r in 行),
          {"条数": n题, "样例": 行[0] if 行 else None})

    # AE3/AE4：联想与共现迁移
    assoc = [r for r in E.证据_列表() if r["来源"].startswith("迁移:assoc")]
    edge = [r for r in E.证据_列表() if r["来源"] == "迁移:共现"]
    check("AE3", "联想迁移：成功 +1、失败 −1",
          all(abs(r["权重"]) == 1.0 for r in assoc),
          {"条数": len(assoc)})
    check("AE4", "共现迁移：片段→片段，两区皆知识",
          all(r["区结论"] == "知识" and r["区碎片"] == "知识" for r in edge),
          {"条数": len(edge)})

    # AE5：工作事件迁移
    工作 = [r for r in E.证据_列表() if r["来源"] == "迁移:工作事件"]
    check("AE5", "工作事件迁移：区碎片=工作，已验证 +1",
          bool(工作) and all(r["区碎片"] == "工作" and r["权重"] == 1.0 for r in 工作),
          {"条数": len(工作)})

    # AE6：幂等
    前 = E.证据_数()
    再 = s._迁移证据()
    check("AE6", "重复迁移不新增（同结论+碎片覆盖）",
          E.证据_数() == 前, {"前": 前, "后": E.证据_数(), "遍历": 再})

    # AE7：可回溯
    一条 = 行[0] if 行 else None
    追 = E.证据_列表(一条["结论"]) if 一条 else []
    check("AE7", "按结论可回溯碎片/权重/区域/来源",
          bool(追) and all("碎片" in r and "来源" in r for r in 追),
          {"结论": 一条["结论"] if 一条 else None, "条数": len(追)})

    # AE8：迁移不改状态（新建会话，对比迁移前后权与题和）
    d2, s2 = 会话("cmp")
    s2.执行(需求, 断言, 输入="t.csv")
    权前 = dict(s2.state["权"])
    题前 = {k: list(v) for k, v in s2.state["题和"].items()}
    链前, _ = E._chain(E.frag(), 需求, "str", "str", 4)
    s2.state["证据已迁移"] = False
    s2._迁移证据()
    权后 = dict(s2.state["权"])
    题后 = {k: list(v) for k, v in s2.state["题和"].items()}
    链后, _ = E._chain(E.frag(), 需求, "str", "str", 4)
    check("AE8", "迁移不改权与题和", 权前 == 权后 and 题前 == 题后,
          {"权同": 权前 == 权后, "题同": 题前 == 题后})
    check("AE9", "迁移不改决策（_chain 一致）",
          [f["name"] for f in (链前 or [])] == [f["name"] for f in (链后 or [])],
          {"前": [f["name"] for f in (链前 or [])],
           "后": [f["name"] for f in (链后 or [])]})

    # AF：聚合权对照（从证据边算出的权 vs 状态里的标量）
    d3, s3 = 会话("agg")
    for _ in range(3):
        s3.执行(需求, 断言, 输入="t.csv")
    吻合 = all(abs(s3._聚合权(fid) - float(w)) < 1e-6
               for fid, w in s3.state["权"].items())
    check("AF1", "聚合权复现标量权（3 次成功 → 1.555）", 吻合,
          {"标量": s3.state["权"],
           "聚合": {k: s3._聚合权(k) for k in s3.state["权"]}})
    前3 = dict(s3.state["权"])
    s3._聚合权(next(iter(前3)))
    check("AF2", "聚合只读，不改状态", 前3 == dict(s3.state["权"]))
    E.证据_add("片段:测试上限", "情境:代码/表格", 3000.0, "知识", "记忆", "迁移:题和+",
              证据态="FILED")
    E.证据_add("片段:测试下限", "情境:代码/表格", -30.0, "知识", "记忆", "迁移:题和-",
              证据态="FILED")
    check("AF3", "上限截断 4.0", s3._聚合权("测试上限") == F.权上限,
          {"值": s3._聚合权("测试上限")})
    check("AF4", "下限截断 0.2", s3._聚合权("测试下限") == 0.2,
          {"值": s3._聚合权("测试下限")})

    # AG：决策已改读证据边（不是缓存）
    d4, s4 = 会话("dec")
    s4.执行(需求, 断言, 输入="t.csv")
    候选 = s4._内部候选(s4.exp.frag(), 需求, None, 0.3, "代码/表格")
    同 = all(abs(float(r["片段权"]) - s4._聚合权(r["id"])) < 1e-6 for r in 候选)
    check("AG1", "候选的片段权 = 聚合权（决策读证据表）", 同,
          {"样例": [(r["名称"], r["片段权"]) for r in 候选[:3]]})
    目标 = 候选[0]["id"]
    旧缓存 = float(s4.state["权"].get(目标, 1.0))
    E.证据_add("片段:%s" % 目标, "情境:代码/表格", 30.0, "知识", "记忆",
              "迁移:题和+强支持", 证据态="FILED")
    新候选 = s4._内部候选(s4.exp.frag(), 需求, None, 0.3, "代码/表格")
    新权 = next(float(r["片段权"]) for r in 新候选 if r["id"] == 目标)
    check("AG2", "改证据边立刻改变权重，且不依赖 state[\"权\"] 缓存",
          abs(新权 - 2.374) < 1e-9 and abs(float(s4.state["权"].get(目标, 1.0)) - 旧缓存) < 1e-9,
          {"新权": 新权, "缓存": float(s4.state["权"].get(目标, 1.0)), "旧缓存": 旧缓存})

    # AH：增量迁移与游标
    d5, s5 = 会话("inc")
    s5.执行(需求, 断言, 输入="t.csv")
    联 = [r for r in E.证据_列表() if r["来源"].startswith("迁移:assoc")]
    共 = [r for r in E.证据_列表() if r["来源"] == "迁移:共现"]
    工 = [r for r in E.证据_列表() if r["来源"] == "迁移:工作事件"]
    题 = [r for r in E.证据_列表() if r["来源"].startswith("迁移:题和")]
    check("AH1", "首迁四路齐全（题和/工作/联想/共现）",
          bool(题) and bool(工) and bool(共) and
          all(r["区碎片"] == "记忆" for r in 题) and
          all(r["区碎片"] == "工作" for r in 工),
          {"题和": len(题), "工作": len(工), "联想": len(联), "共现": len(共)})

    前数 = E.证据_数()
    再 = s5._迁移证据()
    check("AH2", "零重复：第二次迁移写 0 条，总数不变",
          再 == 0 and E.证据_数() == 前数, {"返回": 再, "前": 前数, "后": E.证据_数()})

    # AH3：题和按值增量——只重写变化的那一条
    时刻清零()
    题键 = sorted(k for k in s5.state["题和"] if s5.state["题和"][k][0] > 0)[0]
    s5.state["题和"][题键][0] += 5
    写3 = s5._迁移证据()
    动了 = 被重写()
    目标结论 = "片段:%s" % 题键.split(":")[-1]
    check("AH3", "题和按值增量：只重写计数变化的那条边",
          写3 == 1 and 动了 == {目标结论 + "|情境:%s" % 题键.split(":")[1]},
          {"写入": 写3, "变动的边": sorted(动了), "目标": 目标结论})

    # AH4：工作事件按下标增量
    时刻清零()
    起点 = len(s5.state["工作事件"])
    片段号 = s5.state["工作事件"][-1]["片段"]
    s5.state["工作事件"].extend([
        {"时间": 1000001, "需求": "增量一", "片段": 片段号, "结果": "已验证", "验证权": 1.0},
        {"时间": 1000002, "需求": "增量二", "片段": 片段号, "结果": "失败", "验证权": 1.0}])
    写 = s5._迁移证据()
    旧动 = 被重写()
    check("AH4", "工作事件按下标增量：只补新事件，旧边不动",
          写 == 2 and 旧动 == {"片段:%s|事件:1000001" % 片段号,
                              "片段:%s|事件:1000002" % 片段号} and
          len(s5.state["工作事件"]) - 起点 == 2,
          {"写入": 写, "重写的边": sorted(旧动), "游标": s5.state["迁移游标"]["工作"]})

    # AH5：共现按内容增量（权重改了要重写）
    c = E.db()
    a, b, w = c.execute("SELECT a,b,w FROM edge LIMIT 1").fetchone()
    c.close()
    时刻清零()
    E.edge_add(a, b, 3.0)
    写2 = s5._迁移证据()
    行 = [r for r in E.证据_列表("片段:%s" % a) if r["碎片"] == "片段:%s" % b]
    别动 = 被重写()
    check("AH5", "共现按内容增量：权重变化被重写，其余不动",
          写2 == 1 and bool(行) and abs(行[0]["权重"] - float(w) - 3.0) < 1e-6 and
          别动 == {"片段:%s|片段:%s" % (a, b)},
          {"写入": 写2, "新权": 行[0]["权重"] if 行 else None, "重写的边": sorted(别动)})

    # AH6：批量与逐条等价
    d6, s6 = 会话("bat")
    E.证据_add("片段:对照", "片段:甲", 2.5, "知识", "知识", "迁移:共现", 1234567,
               "FILED", "锚:甲", "INTERNAL")
    E.证据_批量([("片段:对照", "片段:甲", 2.5, "知识", "知识", "迁移:共现", 1234567,
                 "FILED", "锚:甲", "INTERNAL")])
    对1 = [r for r in E.证据_列表("片段:对照") if r["碎片"] == "片段:甲"][0]
    E.证据_add("片段:对照2", "片段:乙", -1.0, "记忆", "工作", "迁移:题和-", 7654321)
    E.证据_批量([("片段:对照2", "片段:乙", -1.0, "记忆", "工作", "迁移:题和-", 7654321)])
    对2 = [r for r in E.证据_列表("片段:对照2") if r["碎片"] == "片段:乙"][0]
    check("AH6", "批量写入与逐条等价（11 字段一致）",
          对1 == {"结论": "片段:对照", "碎片": "片段:甲", "权重": 2.5, "区结论": "知识",
                  "区碎片": "知识", "来源": "迁移:共现", "时间": 1234567,
                  "证据态": "FILED", "锚": "锚:甲", "权限": "INTERNAL"} and
          对2 == {"结论": "片段:对照2", "碎片": "片段:乙", "权重": -1.0, "区结论": "记忆",
                  "区碎片": "工作", "来源": "迁移:题和-", "时间": 7654321,
                  "证据态": "REPORTED", "锚": "", "权限": "LOCAL"},
          {"甲": 对1, "乙": 对2})

    # AH7：索引在位
    c = E.db()
    索 = sorted(r[0] for r in c.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='证据边'").fetchall())
    c.close()
    check("AH7", "证据边有 结论+碎片 唯一索引与 结论 索引",
          "ix_证据_键" in 索 and "ix_证据_结论" in 索, {"索引": 索})

    # AH8：1000 条共现边下的增量开销
    d7, s7 = 会话("perf")
    for i in range(1000):
        E.edge_add("perf_a%03d" % i, "perf_b%03d" % i, 1.0)
    t0 = time.time()
    s7._迁移证据()
    t1 = time.time()
    s7._迁移证据()
    t2 = time.time()
    首, 次 = (t1 - t0) * 1000.0, (t2 - t1) * 1000.0
    check("AH8", "1000 条边时第二次迁移 < 首次 50% 且 < 20ms",
          次 < 首 * 0.5 and 次 < 20.0,
          {"首次ms": round(首, 2), "第二次ms": round(次, 2),
           "边数": E.证据_数()})

    # AK：证据态 / 锚 / 权限三轴
    d8, s8 = 会话("ak")
    s8.执行(需求, 断言, 输入="t.csv")
    边 = E.证据_列表(上限=9999)
    题边 = [r for r in 边 if r["来源"].startswith("迁移:题和")]
    联边 = [r for r in 边 if r["来源"].startswith("迁移:assoc")]
    共边 = [r for r in 边 if r["来源"] == "迁移:共现"]
    工边 = [r for r in 边 if r["来源"] == "迁移:工作事件"]
    check("AK1", "表结构 11 列（含证据态/锚/权限）",
          len([r[1] for r in E.db().execute("PRAGMA table_info(证据边)").fetchall()]) == 11,
          {"列": [r[1] for r in E.db().execute("PRAGMA table_info(证据边)").fetchall()]})
    check("AK5", "迁移打档：题和/工作已验证 FILED，联想/共现 REPORTED",
          all(r["证据态"] == "FILED" for r in 题边) and
          all(r["证据态"] == "FILED" for r in 工边) and
          all(r["证据态"] == "REPORTED" for r in 联边 + 共边),
          {"题和": sorted({r["证据态"] for r in 题边}),
           "工作": sorted({r["证据态"] for r in 工边}),
           "联想": sorted({r["证据态"] for r in 联边}),
           "共现": sorted({r["证据态"] for r in 共边})})
    check("AK6", "锚不冒充：迁移边锚为空，状态报未锚数",
          all(r["锚"] == "" for r in 边) and s8.状态()["未锚边"] == len(边),
          {"未锚": s8.状态()["未锚边"], "总": len(边)})
    E.证据_add("片段:外发", "情境:代码/表格", 1.0, 权限="REDACTED")
    外 = [r for r in E.证据_列表("片段:外发")][0]
    check("AK7", "权限默认 LOCAL，可显式写 REDACTED",
          all(r["权限"] == "LOCAL" for r in 边) and 外["权限"] == "REDACTED",
          {"迁移边权限": sorted({r["权限"] for r in 边}), "外发边": 外["权限"]})

    目标 = E.frag()[0]["id"]
    前权 = s8._聚合权(目标)
    E.证据_add("片段:%s" % 目标, "情境:代码/表格", 30.0, "知识", "记忆", "迁移:题和+")
    报边 = [r for r in E.证据_列表("片段:%s" % 目标) if abs(r["权重"] - 30.0) < 1e-9][0]
    报权 = s8._聚合权(目标)
    check("AK3", "默认 REPORTED 不计权威：+30 不改变聚合权",
          abs(报权 - 前权) < 1e-9 and 报边["证据态"] == "REPORTED",
          {"前": 前权, "后": 报权, "证据态": 报边["证据态"]})
    E.证据_add("片段:%s" % 目标, "情境:代码/表格", 30.0, "知识", "记忆", "迁移:题和+",
              证据态="FILED")
    立权 = s8._聚合权(目标)
    check("AK4", "改 FILED 后同一 +30 边立刻生效（封顶 4.0）",
          abs(立权 - 2.374) < 1e-9, {"前": 报权, "后": 立权})

    # AK2：旧 8 列库自动补列
    旧库 = os.path.join(tempfile.mkdtemp(prefix="ak_old_"), "old.db")
    cc = sqlite3.connect(旧库)
    cc.execute("CREATE TABLE 证据边(id TEXT PRIMARY KEY,结论 TEXT NOT NULL,碎片 TEXT NOT NULL,"
               "权重 REAL NOT NULL,区结论 TEXT NOT NULL,区碎片 TEXT NOT NULL,"
               "来源 TEXT DEFAULT '',时间 INTEGER DEFAULT 0)")
    cc.execute("INSERT INTO 证据边 VALUES('x1','片段:旧','情境:旧',1.0,'知识','记忆',"
               "'迁移:题和+',100)")
    cc.commit()
    cc.close()
    原DB = E.DB
    E.DB = 旧库
    E.证据_add("片段:新", "情境:新", 2.0, "知识", "记忆", "迁移:题和+", 证据态="FILED")
    旧行 = E.证据_列表("片段:旧")[0]
    列数 = len([r[1] for r in E.db().execute("PRAGMA table_info(证据边)").fetchall()])
    E.DB = 原DB
    check("AK2", "旧 8 列库自动补 3 列，旧行 证据态=UNRESOLVED / 锚空 / 权限 LOCAL",
          列数 == 11 and 旧行["证据态"] == "UNRESOLVED" and
          旧行["锚"] == "" and 旧行["权限"] == "LOCAL",
          {"列数": 列数, "旧行": 旧行})
    check("AK8", "旧判据不回归（AE2/AF1/AG2/AH2 本套内全过）",
          not [x for x in FAIL if x[0] in ("AE2", "AF1", "AG2", "AH2")],
          {"未过": [x[0] for x in FAIL]})

    print("\n合计 通过 %d / 未过 %d" % (len(PASS), len(FAIL)))

    for row in FAIL:
        print("未过：", row)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
