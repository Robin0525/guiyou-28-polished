#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""语料装载工具：校注本 epub 与本地分回 md 共用。"""
import glob
import os
import re
import zipfile

CN = "一二三四五六七八九十百"


def strip_tags(html):
    html = re.sub(r"<(script|style)[\s\S]*?</\1>", "", html, flags=re.I)
    html = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    html = re.sub(r"</p>", "\n", html, flags=re.I)
    html = re.sub(r"<[^>]+>", "", html)
    for a, b in [("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"')]:
        html = html.replace(a, b)
    return html


def cn2int(s):
    d = {c: i for i, c in enumerate("〇一二三四五六七八九")}
    d["零"] = 0
    s = s.strip()
    # 逐位数字串：一一九→119、一〇八→108
    if s and all(c in d for c in s) and not re.search(r"[十百]", s):
        return int("".join(str(d[c]) for c in s))
    if "百" in s:
        a, _, b = s.partition("百")
        return (d.get(a, 1) if a else 1) * 100 + (cn2int(b) if b else 0)
    if "十" in s:
        a, _, b = s.partition("十")
        return (d.get(a, 1) if a else 1) * 10 + (d.get(b, 0) if b else 0)
    return d.get(s[0], 0) if s else 0


def load_epub(path):
    z = zipfile.ZipFile(path)
    buf = []
    for name in sorted(n for n in z.namelist() if n.endswith((".xhtml", ".html"))):
        try:
            buf.append(strip_tags(z.read(name).decode("utf-8", "ignore")))
        except Exception:
            continue
    text = "\n".join(buf)
    text = re.sub(r"[ \t\u3000]+", "", text)
    return re.sub(r"\n{2,}", "\n", text)


def front80(text, lo=1, hi=80):
    marks = list(re.finditer(r"^第([" + CN + r"]{1,5})回(.*)$", text, re.M))
    best = {}
    for i, m in enumerate(marks):
        n = cn2int(m.group(1))
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        body = text[m.start():end]
        if lo <= n <= hi and len(body) > 2000:
            if n not in best or len(body) > len(best[n]):
                best[n] = body
    return "\n".join(best[k] for k in sorted(best)), len(best)


EXCLUDED = frozenset({64, 67})
SCOPE = '前八十回去第64、67回（78回，十七十八合排）'
NUMERIC_NOTE = r'〔[一二三四五六七八九十百〇零○]+〕'


def clean_reference(text):
    text = re.sub('^'+NUMERIC_NOTE+'.*$', '', text, flags=re.M)
    return re.sub(NUMERIC_NOTE, '', text)


def reference_units(d):
    from pathlib import Path
    paths = {p.name:p for p in Path(d).glob('h*.txt') if p.name not in {'h%03d.txt'%n for n in EXCLUDED}}
    expected = {'h%03d.txt'%n for n in range(1,81) if n!=18 and n not in EXCLUDED}
    if set(paths)!=expected:
        raise ValueError('前八十回样本异常：'+str(sorted(expected ^ set(paths))))
    for name in sorted(paths):
        text = paths[name].read_text(encoding='utf8').partition('\n')[2]
        yield re.sub(r'\s','',clean_reference(text))


def load_corpus(d):
    units = list(reference_units(d))
    return '\n'.join(units),len(units)


def load_dir(d):
    from pathlib import Path
    from verify_protected import body, NOTE
    return '\n'.join(re.sub(r'\s','',NOTE.sub('',body(f.read_text('utf8')).partition('\n')[2]))
                     for f in sorted(Path(d).glob('ch*.md')))
