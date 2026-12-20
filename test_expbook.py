# -*- coding: utf-8 -*-
"""expbook 整套回归：契约 / 验证协议 / 代码闸 / 片段库 / 组合与联想 / 记账。

用法：python test_expbook.py [--keep]
退出码：0 全过；1 有失败。每个用例组独立数据库，临时目录默认自动清理。
"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
XB = str(HERE / "expbook.py")
ROOT = Path(tempfile.mkdtemp(prefix="expbook_reg_"))
rows = []


def case(name, **files):
    d = ROOT / name
    d.mkdir(parents=True, exist_ok=True)
    for fn, text in files.items():
        (d / fn).write_text(text, encoding="utf-8")
    return d


def run(name, args):
    d = ROOT / name
    d.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, EXPBOOK_DB=str(d / "ec.db"))
    p = subprocess.run([sys.executable, XB] + args, capture_output=True,
                       text=True, env=env, cwd=str(d))
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def dbq(name, sql, params=()):
    c = sqlite3.connect(str(ROOT / name / "ec.db"))
    try:
        return list(c.execute(sql, params))
    finally:
        c.close()


def check(name, ok, detail=""):
    rows.append((name, bool(ok), detail))


try:
    # ---------- 契约 ----------
    out = run("K1", ["contract"])[1]
    check("K1 默认契约 5 条", sum(1 for l in out.splitlines() if l[:1].isdigit()) == 5, "")
    run("K1", ["contract", "add", "必须能复现"])
    out = run("K1", ["contract"])[1]
    check("K1 新增契约生效", "必须能复现" in out, "")

    # ---------- 验证协议 ----------
    out = run("P1", ["protocol"])[1]
    check("P1 默认协议 5 条", sum(1 for l in out.splitlines() if l[:1].isdigit()) == 5, "")
    run("P1", ["protocol", "import", str(HERE / "protocol.example.txt")])
    n = len(dbq("P1", "SELECT * FROM protocol"))
    check("P1 导入协议去重后 7 条", n == 7, f"n={n}")

    # ---------- claim 三态 ----------
    rc, out = run("V1", ["verify", "--feature", "测试/命令", "--claim", "命令能跑通",
                         "--assert", "contains:ok", "--", sys.executable, "-c", "print('ok')"])
    check("V1 通过→已验证", rc == 0 and "已验证" in out, "")

    rc, out = run("V1", ["verify", "--feature", "测试/命令", "--claim", "纯文字",
                         "--assert", "contains:ok"])
    check("V1 无命令→未验证", rc == 1 and "未验证" in out, "")

    rc, out = run("V1", ["verify", "--feature", "测试/命令",
                         "--", sys.executable, "-c", "print('ok')"])
    check("V1 无断言→未验证", rc == 1 and "未验证" in out, "")

    rc, out = run("V1", ["verify", "--feature", "测试/命令", "--claim", "断言不符",
                         "--assert", "contains:never", "--", sys.executable, "-c", "print('ok')"])
    check("V1 断言不符→失败", rc == 1 and "失败" in out, "")

    rc, out = run("V1", ["verify", "--feature", "测试/命令", "--claim", "可复算", "--reps", "3",
                         "--assert", "contains:ok", "--", sys.executable, "-c", "print('ok')"])
    check("V1 复算 3 次→已验证", rc == 0 and "3/3" in out, "")

    # ---------- 代码闸 ----------
    case("C1", **{"good.py": "print('total 10')\n"})
    rc, out = run("C1", ["verify-code", "--feature", "测试/代码", "--claim", "合格",
                         "--file", "good.py", "--assert", "contains:total 10"])
    sha = dbq("C1", "SELECT sha FROM verify WHERE verdict='verified'")
    check("C1 合格代码→已验证且留 sha", rc == 0 and bool(sha) and len(sha[0][0]) == 16, "")

    case("C2", **{"bad.py": "open('ran.txt','w').write('x')\nX = (\n"})
    rc, out = run("C2", ["verify-code", "--feature", "测试/代码", "--claim", "语法错",
                         "--file", "bad.py", "--assert", "contains:x"])
    ran = (ROOT / "C2" / "ran.txt").exists()
    check("C2 语法错→失败且拒绝执行", rc == 1 and not ran and "静态闸未过" in out, f"ran={ran}")

    case("C3", **{"ban.py": "import os\nopen('ran.txt','w').write('x')\nos.system('echo hi')\n"})
    rc, out = run("C3", ["verify-code", "--feature", "测试/代码", "--claim", "禁令",
                         "--file", "ban.py", "--assert", "contains:hi"])
    ran = (ROOT / "C3" / "ran.txt").exists()
    check("C3 命中禁令→失败且未执行", rc == 1 and not ran and "os.system" in out, f"ran={ran}")

    case("C4", **{"code.py": "raise SystemExit(3)\n"})
    rc, out = run("C4", ["verify-code", "--feature", "测试/代码", "--claim", "退出码",
                         "--file", "code.py", "--assert", "contains:x"])
    check("C4 退出码不符→失败", rc == 1 and "期望=0" in out, "")

    case("C5", **{"code.py": "print('ok')\n"})
    rc, out = run("C5", ["verify-code", "--feature", "测试/代码", "--claim", "无断言", "--file", "code.py"])
    check("C5 无断言→未验证", rc == 1 and "未验证" in out, "")

    case("C6", **{"flip.py": "import os, sys\nif os.path.exists('flag.txt'):\n    sys.exit(1)\n"
                              "open('flag.txt','w').write('1')\nprint('ok')\n"})
    rc, out = run("C6", ["verify-code", "--feature", "测试/代码", "--claim", "不稳定",
                         "--file", "flip.py", "--reps", "2", "--assert", "contains:ok"])
    check("C6 两次不一致→失败", rc == 1, "")

    # ---------- 红态（负例对照） ----------
    case("D1", **{"flag.py": "x = 1\nprint('ok' if x == 1 else 'no')\n"})
    rc, out = run("D1", ["verify-code", "--feature", "测试/红态", "--claim", "拆保护应坏",
                         "--file", "flag.py", "--assert", "contains:ok",
                         "--mutate", "x == 1=>x == 2"])
    check("D1 变异后失败→红态成立", rc == 0 and "红态成立" in out, "")

    case("D2", **{"ok.py": "print('ok')\n"})
    rc, out = run("D2", ["verify-code", "--feature", "测试/红态", "--claim", "假绿",
                         "--file", "ok.py", "--assert", "contains:ok",
                         "--mutate", "print('ok')=>print('ok')  # 无实质变化"])
    check("D2 变异后仍通过→判假绿", rc == 1 and "假绿" in out, "")

    case("D3", **{"ok.py": "print('ok')\n"})
    rc, out = run("D3", ["verify-code", "--feature", "测试/红态", "--claim", "变异点不存在",
                         "--file", "ok.py", "--assert", "contains:ok",
                         "--mutate", "不存在的代码=>x"])
    check("D3 变异点未命中→失败", rc == 1 and "变异点未命中" in out, "")

    # ---------- 片段库 ----------
    case("F1", **{"one.py": "def f(x):\n    return x\n"})
    rc, out = run("F1", ["frag", "add", "one.py", "--feature", "测试/片段", "--name", "原样",
                         "--need", "原样 返回", "--fin", "str", "--fout", "str", "--probe", "'x'"])
    probed = dbq("F1", "SELECT probed FROM frag WHERE name='原样'")
    check("F1 合规片段→登记并自检通过", rc == 0 and probed and probed[0][0] == 1, "")

    case("F2", **{"two.py": "def a():\n    pass\n\n\ndef b():\n    pass\n"})
    rc, out = run("F2", ["frag", "add", "two.py", "--feature", "测试/片段", "--name", "双函数",
                         "--need", "双", "--fin", "str", "--fout", "str"])
    check("F2 两个函数→拒绝登记", rc == 1 and "正好一个函数" in out, "")

    case("F3", **{"bad.py": "def f(:\n"})
    rc, out = run("F3", ["frag", "add", "bad.py", "--feature", "测试/片段", "--name", "语法错",
                         "--need", "坏", "--fin", "str", "--fout", "str"])
    check("F3 语法错→拒绝登记", rc == 1 and "语法错" in out, "")

    case("F4", **{"boom.py": "def f(x):\n    raise ValueError('必失败')\n"})
    rc, out = run("F4", ["frag", "add", "boom.py", "--feature", "测试/片段", "--name", "自检失败",
                         "--need", "失败", "--fin", "str", "--fout", "str", "--probe", "'x'"])
    probed = dbq("F4", "SELECT probed FROM frag WHERE name='自检失败'")
    check("F4 自检失败→probed=2", probed and probed[0][0] == 2, "")

    case("F5", **{"one.py": "def f(x):\n    return x\n"})
    run("F5", ["frag", "add", "one.py", "--feature", "测试/片段", "--name", "待删",
               "--need", "删", "--fin", "str", "--fout", "str"])
    fid = dbq("F5", "SELECT id FROM frag WHERE name='待删'")[0][0]
    out = run("F5", ["frag", "del", fid])[1]
    n = dbq("F5", "SELECT COUNT(*) FROM frag")[0][0]
    check("F5 删除片段生效", "已删除" in out and n == 0, f"n={n}")

    # ---------- 组合与联想 ----------
    s_csv = "name,age\na,1\nb,2\n"
    log = "ERROR a\nWARN b\nok c\n"
    for c in ("A1", "A2", "A3", "A4", "A5", "A6", "A7"):
        d = case(c, **{"s.csv": s_csv, "log.txt": log})
        run(c, ["frag", "import", str(HERE / "frags.example.json")])
        run(c, ["frag", "import", str(HERE / "frags.assoc.json")])

    rc, out = run("A1", ["compose", "--feature", "代码/表格", "--need", "统计表格行数并输出 json",
                         "--goal", "str", "--input", "s.csv", "--assert", 'regex:"rows":\\s*3'])
    saved = list((ROOT / "A1" / "compose_out").glob("*.py"))
    okrun = ""
    if saved:
        okrun = subprocess.run([sys.executable, str(saved[0]), "s.csv"], cwd=str(ROOT / "A1"),
                               capture_output=True, text=True).stdout.strip()
    check("A1 精确组合→已验证并落盘", rc == 0 and len(saved) == 1, f"saved={len(saved)}")
    check("A1 成品质检可运行", okrun == '{"rows": 3, "cols": 2}', okrun)

    rc, out = run("A2", ["compose", "--feature", "代码/日志", "--need", "分析日志行数并输出 json",
                         "--goal", "str", "--input", "log.txt", "--assert", 'contains:"signals": 2'])
    check("A2 联想组合→已验证", rc == 0 and "count_log_lines" in out, "")
    check("A2 标注联想来源", "联想引入：读文本并按行拆分（跨域：代码/表格）" in out, "")

    rc, out = run("A3", ["compose", "--feature", "代码/日志", "--need", "分析日志行数并输出 json",
                         "--goal", "str", "--input", "log.txt", "--no-assoc",
                         "--assert", 'contains:"signals": 2'])
    check("A3 关闭联想→拒绝", rc == 1 and "没有可作起点的片段" in out, "")

    rc, out = run("A4", ["compose", "--feature", "代码/表格", "--need", "统计表格行数"])
    check("A4 无断言→退出码 2", rc == 2 and "至少一条 --assert" in out, f"exit={rc}")

    rc, out = run("A5", ["compose", "--need", "画柱状图出 png", "--goal", "png",
                         "--assert", "contains:x", "--input", "s.csv"])
    check("A5 断链→拒绝并列可用链", rc == 1 and "可用类型链" in out, "")

    rc, out = run("A6", ["compose", "--feature", "代码/表格", "--need", "统计表格行数并输出 json",
                         "--goal", "str", "--input", "s.csv", "--reps", "2",
                         "--assert", 'regex:"rows":\\s*3'])
    check("A6 组合复算 2 次→已验证", rc == 0 and "2/2" in out, "")

    rc, out = run("A7", ["compose", "--feature", "代码/表格", "--need", "统计表格行数并输出 json",
                         "--goal", "str", "--input", "s.csv", "--assert", 'regex:"rows":\\s*3',
                         "--json"])
    try:
        j = json.loads(out.strip().splitlines()[-1])
        ok = j["verdict"] == "verified" and j["chain"]
    except Exception:
        ok = False
    check("A7 --json 可解析", ok, "")

    # ---------- 记账 ----------
    err = dbq("C4", "SELECT raw,kind FROM exp WHERE kind='error'")
    check("R1 失败进错题册", bool(err), "")
    if err:
        rc, out = run("C4", ["match", "--feature", "测试/代码", err[0][0][:40]])
        check("R2 错题可被 match 命中", "命中" in out, out.splitlines()[0][:40] if out else "")

    out = run("A1", ["doctor"])[1]
    keys = dict(l.split(": ", 1) for l in out.splitlines() if ": " in l and not l.startswith("提示"))
    need = {"frag", "compose", "assoc", "protocol", "codepolicy", "verify", "verified"}
    check("R3 doctor 字段齐全", need <= set(keys), ",".join(sorted(need - set(keys))) or "完整")
finally:
    if "--keep" in sys.argv:
        print("临时目录保留：" + str(ROOT))
    else:
        shutil.rmtree(ROOT, ignore_errors=True)

print("\nexpbook 整套回归")
print("-" * 70)
for name, ok, detail in rows:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  | {detail}" if detail else ""))
bad_n = sum(1 for _, ok, _ in rows if not ok)
print("-" * 70)
print(f"合计 {len(rows)} 项，通过 {len(rows) - bad_n}，失败 {bad_n}")
sys.exit(1 if bad_n else 0)
