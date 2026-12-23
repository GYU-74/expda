#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""判据 BT：场状态.json → KU-MOL 正本（五层：O/M/A/V/P）＋ 分子像 .mzp2。"""
import glob
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import expbook
import 场域编程
import 场域家档

通过 = 未过 = 0


def 判(ok, 名, 实测=""):
    global 通过, 未过
    if ok:
        通过 += 1
        print("[通过] %s %s" % (名, 实测))
    else:
        未过 += 1
        print("[未过] %s %s" % (名, 实测))


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


td = tempfile.mkdtemp(prefix="bt_")
expbook.DB = os.path.join(td, "t.db")
p = os.path.join(td, "销售.csv")
with open(p, "w", encoding="utf-8") as f:
    f.write("地区,月份,金额\n东,1,10\n东,2,20\n南,1,30\n南,2,40\n西,1,50\n")
S = 场域编程.场域编程会话(td)
r = S.执行("统计这张销售表有几行几列，输出 JSON", [r'regex:"rows"\s*:\s*6', r'regex:"cols"\s*:\s*3'], 输入=p)
st_path = S.state_path
自动md = glob.glob(os.path.join(S.root, "正本", "家档正本_v*.md"))
自动mz = glob.glob(os.path.join(S.root, "像", "*.mzp2"))
判(bool(r.get("家档")) and len(自动md) == 1 and len(自动mz) == 1,
   "BT12 执行后自动落正本与像件（不必手动导出）",
   "%s %s" % (len(自动md), len(自动mz)))

# ---------- BT1 导出 ----------
out = S.导出家档()
正本 = out["正本"]
像 = out["像"]
md = open(正本, encoding="utf-8").read()
raw = open(st_path, "rb").read()
state = json.loads(raw.decode("utf-8"))
源sha = hashlib.sha256(raw).hexdigest()
st_before = 源sha
判(r.get("状态") == "已验证" and os.path.isfile(正本) and os.path.isfile(像),
   "BT1 真跑任务后导出正本与像件", "%s / %s" % (out["档号"], out["版本"]))
判(out["档号"].startswith("YF1:FIELD:O:0000001:") and out["出版码"] == "M0001",
   "BT2 内码与出版码", "%s %s" % (out["档号"], out["出版码"]))

# ---------- BT3 档头十一字段 ----------
头 = md.splitlines()[0]
缺 = [k for k in ("口径=", "档=", "题=", "时=", "状=", "事=", "因=", "果=", "证=", "指=", "钉=", "缺=")
     if k not in 头]
判(not 缺 and "KU-MOL" in 头, "BT3 档头字段齐全", "缺=%s" % (缺 or "无"))

# ---------- BT4 五层 ----------
层 = ["## 一、O 原质", "## 二、M 分子", "## 三、A 锚射", "## 四、V 回证", "## 五、P 权限"]
缺层 = [x for x in 层 if x not in md]
判(not 缺层, "BT4 五层 O/M/A/V/P 齐全", "缺=%s" % (缺层 or "无"))

# ---------- BT5 O 原质冷存 ----------
判(_sha(out["原质冷存"]) == 源sha and ("content_raw_sha256=%s" % 源sha) in md,
   "BT5 原质冷存逐字节一致", "sha=%s" % 源sha[:16])

# ---------- BT6 M 分子逐键 ----------
键 = list(state.keys())
m块 = md.split("## 二、M 分子")[1].split("## 三、A 锚射")[0]
数 = m块.count("### M")
正文对 = True
for k in 键:
    body = json.dumps(state[k], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if ("｜key=%s\n" % k) not in m块 or ("body=%s\n" % body) not in m块:
        正文对 = False
        break
判(数 == len(键) and 正文对, "BT6 每个顶层键一条分子且正文一致",
   "分子=%d 键=%d" % (数, len(键)))

# ---------- BT7 V 回证 ----------
判("verification_status=FULL_RECONCILED" in md and "coverage=100.0%" in md
   and ("claimed_count=%d" % len(键)) in md and ("observed_count=%d" % len(键)) in md,
   "BT7 V 回证 FULL_RECONCILED 与覆盖度", "键=%d" % len(键))

# ---------- BT8 像件与官方回放 ----------
mz = open(像, "rb").read()
回放 = os.path.join(BASE, "样例_锚", "MZP2", "官方回放.py")
outdir = os.path.join(td, "回放")
os.makedirs(outdir, exist_ok=True)
cp = subprocess.run([sys.executable, 回放, 像, "--outdir", outdir],
                    capture_output=True, text=True, timeout=120)
png = os.path.join(outdir, "latest.png")
info1 = out["像信息"]
旧偏移 = info1["偏移"]
_plen1 = struct.unpack("<BdI", mz[旧偏移:旧偏移 + 13])[2]
旧段长 = 13 + _plen1
旧段钉 = hashlib.sha256(mz[旧偏移:旧偏移 + 旧段长]).hexdigest()[:16]
判(mz[:4] == b"MZP2" and mz[-5:] == b"MZEND" and cp.returncode == 0
   and os.path.isfile(png) and ("像=像/%s" % os.path.basename(像)) in md
   and ("段钉=%s" % 旧段钉) in md and 旧段钉 == info1["段钉"]
   and info1["层"] == 0 and info1["帧"] == 0,
   "BT8 首帧写底景(层0)可被官方回放器读通并导出画面",
   "回放=%s 画面=%s 层%d帧%d" % (cp.returncode, info1.get("画面"), info1["层"], info1["帧"]))

# ---------- BT9 幂等（同内容不重写） ----------
正本sha = _sha(正本)
像sha2 = _sha(像)
out2 = S.导出家档()
判(out2["新写"] is False and out2["正本"] == 正本 and _sha(正本) == 正本sha
   and _sha(out2["像"]) == 像sha2 and out2["像信息"].get("帧") == 0
   and out2["像信息"].get("画面") == out["像信息"].get("画面"),
   "BT9 同内容重复导出不重写不叠帧", "新写=%s 帧=%s" % (out2["新写"], out2["像信息"].get("帧")))

# ---------- BT11 转档不改源文件 ----------
import shutil
副本 = os.path.join(td, "来源副本.json")
shutil.copy2(st_path, 副本)
副前 = _sha(副本)
场域家档.转场状态(副本, os.path.join(td, "独立导出"))
判(_sha(副本) == 副前 and _sha(st_path) == st_before,
   "BT11 转场状态 不改源文件", 副前[:16])

# ---------- BT10 内容变更 → 新版本；像件同文件叠层不新建 ----------
S.设置维数(512)
out3 = S.导出家档()
md3 = open(out3["正本"], encoding="utf-8").read()
判(out3["版本"] == 2 and out3["新写"] is True and out3["正本"] != 正本
   and _sha(正本) == 正本sha and out3["档号"].startswith("YF1:FIELD:O:0000002:")
   and out3["出版码"] == "M0002" and "## 一、O 原质" in md3,
   "BT10 状态变了另起 v2 且旧正本不改",
   "v%d %s" % (out3["版本"], out3["档号"]))

# ---------- BT13 同一份 .mzp2 按层叠：不新建文件，旧段原地保留 ----------
像文件数 = len(glob.glob(os.path.join(S.root, "像", "*.mzp2")))
mz2 = open(像, "rb").read()
info2 = out3["像信息"]
旧段在 = hashlib.sha256(mz2[旧偏移:旧偏移 + 旧段长]).hexdigest()[:16] == 旧段钉
cp2 = subprocess.run([sys.executable, 回放, 像, "--outdir", outdir],
                     capture_output=True, text=True, timeout=120)
判(out3["像"] == 像 and 像文件数 == 1 and "段钉=%s" % info2["段钉"] in md3
   and info2["层"] == 1 and info2["帧"] == 1 and 旧段在
   and len(mz2) > len(mz) and cp2.returncode == 0 and "1: 1" in cp2.stdout,
   "BT13 同一份 .mzp2 追加动面(层1帧1)，不新建像文件，旧段不删",
   "像数=%d 帧=%s 账=%s" % (像文件数, info2["帧"],
                            cp2.stdout.splitlines()[0] if cp2.stdout else cp2.stderr[:80]))

print("合计 通过 %d / 未过 %d" % (通过, 未过))
sys.exit(0 if 未过 == 0 else 1)
