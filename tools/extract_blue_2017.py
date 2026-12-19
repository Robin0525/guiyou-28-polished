#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从《癸酉本石头记后28回》2017 当代世界出版社典藏版 EPUB 抽取后 28 回。

用法:
    python tools/extract_blue_2017.py <blue_2017.epub> source_blue/

会写出 source_blue/ch081.md ... ch108.md、source_blue/appendix.md。
只依赖标准库；只做段落还原与切分，不改动字句。
"""
import os
import re
import sys
import zipfile
from html.parser import HTMLParser

SOURCE_LINE = "《癸酉本石头记后28回》（2017 当代世界出版社 典藏版），金俊俊、何玄鹤整理"


class ParagraphCollector(HTMLParser):
    """按 <p> 收集段落，保留 class；<br/> 记为换行。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items = []
        self.cur = None

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.cur = {"class": dict(attrs).get("class", ""), "parts": []}
        elif tag == "br" and self.cur is not None:
            self.cur["parts"].append("\n")

    def handle_endtag(self, tag):
        if tag == "p" and self.cur is not None:
            self.items.append((self.cur["class"], "".join(self.cur["parts"])))
            self.cur = None

    def handle_data(self, data):
        if self.cur is not None:
            self.cur["parts"].append(data)


def clean_text(s, keep_lines=True):
    s = s.replace("\r", "").replace("\u00a0", " ")
    s = re.sub(r"\[\d+\]", "", s)              # 脚注标号 [1] [2] [3]
    lines = []
    for line in s.split("\n"):
        line = line.strip()
        if not line:
            continue
        line = re.sub(r"[ \t\u3000]+", " ", line)
        lines.append(line)
    if keep_lines:
        return "\n".join(lines)
    return " ".join(lines)


def read_epub(path):
    z = zipfile.ZipFile(path)
    html_names = [n for n in z.namelist() if n.endswith((".html", ".xhtml"))]
    # 正文只有一个大 XHTML；取含「第八十一回」且最大的那个，避免误取目录/封面
    best, best_len = None, -1
    for n in html_names:
        try:
            s = z.read(n).decode("utf-8", "ignore")
        except Exception:
            continue
        if "第八十一回" in s and len(s) > best_len:
            best, best_len = s, len(s)
    if not best:
        raise SystemExit("找不到正文 XHTML")
    p = ParagraphCollector()
    p.feed(best)
    return p.items


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    epub, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    items = read_epub(epub)

    starts = [i for i, (c, _) in enumerate(items) if "bt1-5148-0" in c.split()]
    if len(starts) != 28:
        raise SystemExit("章标题数量不是 28：%d" % len(starts))
    # 附录标题（正文中的，不是目录）
    app = [i for i, (c, t) in enumerate(items)
           if t.strip() == "癸酉本石头记前八十回批语摘录" and "ml-1-7495-0" not in c.split()]
    if not app:
        raise SystemExit("找不到附录标题")
    app_start = app[-1]

    for k, i in enumerate(starts):
        cn = clean_text(items[i][1], keep_lines=False)
        title = clean_text(items[i + 1][1], keep_lines=False)
        title = re.sub(r"\s+", " ", title).strip()
        if title.endswith("回"):
            raise SystemExit("标题异常：%s %s" % (cn, title))
        n = 81 + k
        end = starts[k + 1] if k + 1 < len(starts) else app_start
        blocks = []
        for c, t in items[i + 2:end]:
            if "x-7341-0" in c.split():           # 回末脚注，非正文
                continue
            txt = clean_text(t)
            if not txt:
                continue
            blocks.append(txt)
        body = "\n\n".join(blocks).strip()
        chars = len(re.sub(r"\s", "", body))
        head = (
            "---\n"
            "回次: %d\n"
            "回目: %s\n"
            "字数: %d\n"
            "来源: %s\n"
            "---\n\n"
            "# %s %s\n\n" % (n, title, chars, SOURCE_LINE, cn, title)
        )
        path = os.path.join(outdir, "ch%03d.md" % n)
        with open(path, "w", encoding="utf-8") as f:
            f.write(head + body + "\n")
        print("ch%03d %s %d 字" % (n, title, chars))

    # 附录：前八十回批语摘录
    blocks = []
    for c, t in items[app_start:]:
        if "ml-1-7495-0" in c.split():
            continue
        txt = clean_text(t)
        if txt:
            blocks.append(txt)
    app_body = "\n\n".join(blocks).strip()
    app_path = os.path.join(outdir, "appendix.md")
    with open(app_path, "w", encoding="utf-8") as f:
        f.write(
            "---\n"
            "类型: 附录\n"
            "标题: 前八十回批语摘录\n"
            "来源: %s\n"
            "说明: 蓝皮本附录；原文照录，仅作排版\n"
            "---\n\n"
            "# 附录一　前八十回批语摘录\n\n%s\n" % (SOURCE_LINE, app_body)
        )
    print("appendix.md %d 字" % len(re.sub(r"\s", "", app_body)))
    print("完成：写入 %s" % outdir)


if __name__ == "__main__":
    main()
