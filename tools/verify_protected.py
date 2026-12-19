#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核验「回目、诗、词、批语一字未改」。

用法:
    python tools/verify_protected.py            # 打印逐回清单
    python tools/verify_protected.py --md docs/核验报告.md

做法:
    从 source/ 抽出四类保护块 —— 回目、回前诗、正文诗、批语 ——
    在 polished/ 对应回里逐字查找（去空白后比对）。
    任一缺失即判定失败，退出码 1。
"""
import argparse
from pathlib import Path
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 正文中引出诗的提示语
POEM_HINT = re.compile(r"(吟道|念道|题曰|题诗|写道|诗曰|赋诗|词曰|曲曰)[：:]?\s*“([^”]{14,})”")


def norm(s):
    return re.sub(r"\s", "", s)


def blocks(src):
    """返回 (回目, 回前诗列表, 正文诗列表, 批语列表)。"""
    src = body(src)
    lines = [l.strip() for l in src.split("\n")]
    title = ""
    for l in lines:
        if l.startswith("# "):
            title = l
            break

    head_poem = []
    m = re.search(r"诗云：\s*\n?(.*?)(?=话\s*说|且\s*说|却\s*说)", src, re.S)
    if m:
        t = norm(m.group(1))
        if t:
            head_poem.append(t)

    inline = [norm(g) for h, g in POEM_HINT.findall(src) if "，" in g or "；" in g]
    crit = crit_texts(src)
    return title, head_poem, inline, crit


def body(text):
    return re.sub(r'\A---\n.*?\n---\s*', '', text, count=1, flags=re.S)


NOTE = re.compile(r'【[^】]+】|（[^）]+）|\([^)]*\)|\[[^\]]+\]')


def crit_texts(src):
    return [norm(x[1:-1]) for x in NOTE.findall(body(src))]


# 无引号的诗、祭文等，以首尾字定位；缺失锚点也必须报错。
EXTRA = {
    82: [('诗魂恨断', '春衫有泪登眉山。'), ('展眼春尽', '银月盈亏离恨连。')],
    85: [('寒霜染尽', '□□□□□□□，□□□□□□□。'), ('修篁飘逸', '轩窗明月泻竹林。')],
    87: [('自古红妆', '霜侵风□□□□。')],
    98: [('维干戈寥落', '尚飨！')],
    101: [('家败岂罕', '两行清泪悲无尽。')],
    102: [('兵败诏下', '誓灭胡虏梦未阑。'), ('河山飘絮', '不如弃笔赴军台。'),
          ('欢聚南楼', '国亡不堪唱关山。'), ('莫罕我装聋', '情唏嘘分付梅花。')],
    106: [('风拨芦苇', '行人无处问乡关。'), ('孤卧平林', '抬头却见满天星。'),
          ('芦花撩乱', '游子情味唯苍茫。'), ('巷陌蔓草', '人间几度是飞花。'),
          ('误尽平生', '幽人应笑我痴多。'), ('华年流转', '换来王孙梦相迎。'),
          ('青玉案寒月', '独吹碧玉箫。'), ('相见幽情', '月冷阑干髻慵梳。')],
    107: [('家破王孙在', '戍鼓扰人眠。')],
    108: [('菟丝引蔓', '恶人自有恶人磨。'), ('人间今夜', '暖溶月浮慈母颜。'),
          ('年年月圆', '沧海桑田皆寂寞。'), ('豪华去后', '子孙久享在人间。')],
}


def ranking(text):
    section = norm(text).split('——金陵十二钗正册——', 1)[1].split('另有诸人考语', 1)[0]
    books = re.split('——金陵十二[^—]+——', section)
    comments = norm(text).split('贾宝玉——痴情是他', 1)[1].split('宝玉尚未尽读', 1)[0]
    return [len(re.findall('—+[一-鿿]+[，。]', book)) for book in books], comments.count('——') + 1


def check(n, source, polished):
    src, pol = body(source), body(polished)
    a, b = norm(src), norm(pol)
    title, hp, quoted, notes = blocks(src)
    errors = []
    if not title or not pol.startswith(title + '\n') or len(re.findall('^# ', pol, re.M)) != 1:
        errors.append('回目或位置')
    if not hp or hp != blocks(pol)[1] or b.count('诗云：' + ''.join(hp)) != 1:
        errors.append('回前诗或位置')
    if notes != crit_texts(pol):
        errors.append('批语内容、数量或次序')
    ms = list(re.finditer(r'【[^【】]*】', pol))
    if len(ms) != len(notes) or pol.count('【') != len(ms) or pol.count('】') != len(ms):
        errors.append('批语括号')
    for m in ms:
        before, after = pol[:m.start()], pol[m.end():]
        if m[0] == '【按：原文墨污不能辨认】':
            if not before.endswith('□'):
                errors.append('墨污按语未紧跟缺字')
            continue
        if (not before.endswith('\n\n') or (after.strip() and not after.startswith('\n\n'))
                or before.rstrip().endswith(('，','、','；'))
                or (m[0].startswith('【回前批') and '诗云：' in before)):
            errors.append('批语段式：' + m[0][:12])
    if re.findall('□+', a) != re.findall('□+', b) or '■' in b:
        errors.append('缺字数量或分组')
    if re.findall('□+(?=（按：原文墨污不能辨认）)', a) != re.findall('□+(?=【按：原文墨污不能辨认】)', b):
        errors.append('缺字标记')
    if b.count('“') != b.count('”'):
        errors.append('引号')
    for start, end in EXTRA.get(n, []):
        try:
            if a.count(start) != b.count(start) or a.count(end) != b.count(end):
                errors.append("引文边界重复或缺失：" + start)
            i = a.index(start)
            quoted.append(a[i:a.index(end,i)+len(end)])
        except ValueError:
            errors.append('底本定位：' + start)
    last = -1
    for x in sorted(set(quoted), key=a.index):
        if a.count(x) != b.count(x) or b.find(x) < last:
            errors.append('引文：' + x[:14])
        last = b.find(x)
    if n == 108:
        try:
            for t in (a,b):
                if ranking(t) != ([12]*9, 18):
                    errors.append('九册情榜或考语数量')
            start, end = '——金陵十二钗正册——', '宝蟾——情似烈火'
            section = a[a.index(start):a.index('……',a.index(end))+2]
            if b.count(section) != 1:
                errors.append('情榜、考语或顺序')
        except (ValueError, IndexError):
            errors.append('情榜界标')
    return (len(hp),len(set(quoted)),len(notes),a.count('□')), errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--md')
    ap.add_argument('--source', default='source')
    ap.add_argument('--polished', default='polished')
    args = ap.parse_args()
    src, pol = Path(ROOT)/args.source, Path(ROOT)/args.polished
    errors, rows = [], []
    files = {f'ch{n:03}.md' for n in range(81,109)}
    for folder, extra in [(src, set()), (pol, {'appendix2.md'})]:
        expected = files | {'appendix.md'} | extra
        for name in sorted(expected ^ {p.name for p in folder.glob('*.md')}):
            errors.append(f'{folder.name} 文件集异常：{name}')
    for name in sorted(files):
        if not all((d/name).is_file() for d in (src,pol)):
            continue
        n = int(name[2:5])
        counts, issues = check(n, (src/name).read_text('utf8'), (pol/name).read_text('utf8'))
        rows.append((n,*counts))
        errors.extend(f'{n}：{issue}' for issue in issues)
    if all((d/'appendix.md').exists() for d in (src,pol)):
        if norm(body((src/'appendix.md').read_text('utf8'))) != norm(body((pol/'appendix.md').read_text('utf8'))):
            errors.append('附录一全文')
    if (pol/'appendix2.md').exists():
        app = body((pol/'appendix2.md').read_text('utf8'))
        if not app.startswith('# 附录二') or not app.partition('\n')[2].strip():
            errors.append('附录二标题或内容')
    report = ['# 蓝皮 2017 · 保护文本核验', '',
              '比对本地 source 与 polished，排除文件头，忽略空白。批语按原序逐条核对，含墨污按语及其紧邻的缺字组。', '',
              '| 项目 | 数量 |','|---|---:|', f'| 回目 | {len(rows)} |']
    for i,label in enumerate(['回前诗组','正文引文块','正文批语与校记','缺字方框'],1):
        report.append(f'| {label} | {sum(row[i] for row in rows)} |')
    report += [f'| 缺失或改动 | {len(errors)} 处 |','', *errors, '',
               '另核第 108 回九册各 12 项及 18 条考语的全文和顺序；附录一比全文，附录二验标题和非空正文。', '',
               '正文引文按提示词与手列首尾定位，可能交叠，不能证明未标记文字无误。批语核段式和次序，具体所指需结合叙事复核。', '',
               '| 回 | 回前诗组 | 引文 | 批语与校记 | □ |','|---|---:|---:|---:|---:|']
    report.extend('| %d | %d | %d | %d | %d |' % row for row in rows)
    report += ['', '`python tools/verify_protected.py --md docs/诗词批语回目核验.md`','']
    out = '\n'.join(report)
    print(out)
    if args.md:
        (Path(ROOT)/args.md).write_text(out,encoding='utf8')
    sys.exit(int(bool(errors)))


if __name__ == '__main__':
    main()
