#!/usr/bin/env python3
# setdesc.py — 切换 expbook 的 SKILL.md description（A/B/C 三版本）
# 只改 frontmatter 里那一行，不动正文、不动数据。写盘前自动备份 SKILL.md.bak。
import argparse, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, 'SKILL.md')
BAK = SKILL + '.bak'

DESCS = {
    'A': '经验册与实验对比工具。凡是执行会失败的命令、调试报错、对比两个方案优劣、或需要沉淀这次踩的坑时使用。提供命令包装自动捕获错误、跨领域检索相似历史、按可编辑契约做A/B判定、批量导入既有错题、导出训练数据。',
    'B': '结构化实验记录系统。用于三件事：(1) 用 run 包装命令以自动记录失败并检索同结构历史经验；(2) 用 compare 依据契约准则对两个方案做只比不选的判定；(3) 用 export 导出QA或偏好对数据。不用于普通的一次性命令执行。',
    'C': '当你遇到以下情况时使用本技能：命令执行失败想看有没有类似历史；同一个错误在不同项目里反复出现；需要在两个修复方案之间做选择但不确定依据；想把一批历史报错批量入库；想导出微调数据。关键词：报错、失败、根因、对比方案、经验沉淀、错题本、契约判定。',
}
LABELS = {
    'A': '宽触发（日常推荐）',
    'B': '精准触发（嫌吵 / 习惯手动调用）',
    'C': '场景驱动（跨客户端命中最稳）',
}
HINTS = {
    'A': '误触发偏多，漏触发几乎为零。刚开始用选它。',
    'B': '边界清楚，不会在一次性命令上乱跳。觉得吵换它。',
    'C': '列举式最好懂，换别的客户端也不易掉链子。要最稳换它。',
}


def split_fm(text):
    if not text.startswith('---'):
        sys.exit('SKILL.md 第一行必须是 frontmatter 分隔符 ---')
    end = text.find('\n---', 3)
    if end < 0:
        sys.exit('frontmatter 未闭合：找不到第二个 ---')
    return text[:end + 1], text[end + 1:]


def get_desc(fm):
    m = re.search(r'^description:\s*"?(.*?)"?\s*$', fm, re.M)
    return m.group(1) if m else None


def get_name(fm):
    m = re.search(r'^name:\s*(\S+)\s*$', fm, re.M)
    return m.group(1) if m else None


def build_fm(fm, key):
    line = 'description: "%s"' % DESCS[key]
    if re.search(r'^description:', fm, re.M):
        return re.sub(r'^description:.*$', line.replace('\\', '\\\\'), fm, count=1, flags=re.M)
    return fm.rstrip('\n') + '\n' + line + '\n'


def main():
    ap = argparse.ArgumentParser(prog='setdesc',
                                 description='切换 expbook 的 description 版本 A/B/C')
    ap.add_argument('key', nargs='?', choices=['A', 'B', 'C'], help='要启用的版本')
    ap.add_argument('--list', action='store_true', help='列出三版本全文与当前生效版本')
    ap.add_argument('--show', action='store_true', help='打印当前生效的 description')
    ap.add_argument('--verify', action='store_true', help='体检 frontmatter：能否解析、name 是否等于目录名')
    ap.add_argument('--dry-run', action='store_true', help='只预览切换结果，不写盘')
    a = ap.parse_args()

    if not os.path.exists(SKILL):
        sys.exit('找不到 ' + SKILL)
    text = open(SKILL, encoding='utf-8').read()
    fm, body = split_fm(text)
    cur = get_desc(fm)
    cur_key = next((k for k, v in DESCS.items() if v == cur), None)
    folder = os.path.basename(os.path.dirname(SKILL))
    name = get_name(fm)

    if a.verify:
        print('文件：' + SKILL)
        print('name：' + (name or '(缺失)') + '   目录名：' + folder +
              '   ' + ('一致' if name == folder else '不一致（多数客户端会静默不加载）'))
        print('description 长度：' + str(len(cur or '')) + ' 字符')
        print('当前版本：' + (('A/B/C 中的 ' + cur_key) if cur_key else '自定义（不属于 A/B/C）'))
        print('正文非空：' + ('是' if body.strip() else '否（异常）'))
        print('结论：' + ('OK' if (name == folder and cur and body.strip()) else '有问题，见上'))
        return

    if a.show or (not a.key and not a.list):
        if cur_key:
            print('当前生效：版本 ' + cur_key + ' · ' + LABELS[cur_key])
        else:
            print('当前 description 为自定义内容（不属于 A/B/C）')
        print(cur)
        return

    if a.list:
        print('当前生效：' + (cur_key or '自定义') + '\n')
        for k in ('A', 'B', 'C'):
            mark = '   ← 生效中' if k == cur_key else ''
            print('[%s] %s%s' % (k, LABELS[k], mark))
            print('    ' + DESCS[k])
            print('    ' + HINTS[k] + '\n')
        print('切换：python3 setdesc.py A|B|C（写盘前自动备份为 SKILL.md.bak）')
        return

    if a.dry_run:
        sys.stdout.write(build_fm(fm, a.key) + body)
        return

    if a.key == cur_key:
        print('版本 ' + a.key + ' 已是当前生效版本，未做修改')
        return

    shutil.copy2(SKILL, BAK)
    new = build_fm(fm, a.key) + body
    nf, nb = split_fm(new)
    if get_name(nf) != folder:
        open(SKILL, 'w', encoding='utf-8').write(text)
        sys.exit('校验失败：name 被改动，已回滚')
    if get_desc(nf) != DESCS[a.key] or not nb.strip():
        open(SKILL, 'w', encoding='utf-8').write(text)
        sys.exit('校验失败：description 写入异常或正文丢失，已回滚')
    open(SKILL, 'w', encoding='utf-8').write(new)
    print('已切换到版本 ' + a.key + ' · ' + LABELS[a.key])
    print('原版本：' + (cur_key or '自定义') + '（备份在 ' + BAK + '）')
    print('生效方式：重启客户端，或让它重新加载技能列表')


if __name__ == '__main__':
    main()
