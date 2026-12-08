#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 polished/ 的二十八回与两个附录打成 EPUB 3。

与 PDF 同一套版式约定：
- 正文衬线，诗词无衬线，回目隶书（无此字体时退楷体），批语朱色；
- 每回一个 XHTML，两个附录各自成篇；
- 不内嵌字体文件，靠阅读器字体栈，避免十几兆的字体进包。

用法:
    python tools/build_epub.py --out dist/xxx.epub
"""
import argparse
import glob
import html
import os
import re
import zipfile
import datetime

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VERSION = "v261123.03"
TITLE = "石头记（癸酉本）后二十八回"
SUBTITLE = "按前八十回文风重写行文·润色本"
URL = "https://github.com/Robin0525/guiyou-28-polished"

F_TITLE = r"C:\Windows\Fonts\SIMLI.TTF"      # 隶书
F_BODY = r"C:\Windows\Fonts\simsun.ttc"      # 宋体

CSS = """@charset "utf-8";

html, body { margin: 0; padding: 0; }

body {
  font-family: "Songti SC", "Source Han Serif SC", "Noto Serif CJK SC",
               "SimSun", "宋体", "STSong", serif;
  font-size: 1em;
  line-height: 1.8;
  text-align: justify;
  -webkit-hyphens: none;
  hyphens: none;
}

p { margin: 0; text-indent: 2em; }

/* 回目 */
h1.ch { margin: 1.4em 0 1.8em; text-align: center; font-weight: normal; }
h1.ch span { display: block; text-indent: 0; }
h1.ch .no {
  font-family: "STLiti", "LiSu", "隶书", "Kaiti SC", "STKaiti", "KaiTi", "楷体", serif;
  font-size: 0.95em; letter-spacing: 0.12em; margin-bottom: 0.7em;
  color: #333;
}
h1.ch .mu {
  font-family: "STLiti", "LiSu", "隶书", "Kaiti SC", "STKaiti", "KaiTi", "楷体", serif;
  font-size: 1.32em; line-height: 1.55; letter-spacing: 0.06em;
}

/* 附录篇名 */
h1.ap { margin: 1.6em 0 1.4em; text-align: center; font-weight: normal; }
h1.ap .no {
  display: block; font-family: "STLiti", "LiSu", "隶书", "Kaiti SC", "STKaiti", "KaiTi", "楷体", serif;
  font-size: 0.9em; letter-spacing: 0.16em; color: #444; margin-bottom: 0.6em;
}
h1.ap .mu {
  display: block; font-family: "STLiti", "LiSu", "隶书", "Kaiti SC", "STKaiti", "KaiTi", "楷体", serif;
  font-size: 1.15em; letter-spacing: 0.04em;
}

/* 诗、词 */
p.verse {
  font-family: "SimHei", "黑体", "Heiti SC", "Noto Sans CJK SC", sans-serif;
  text-indent: 0; margin: 0.15em 0 0.15em 2em;
  font-size: 0.94em; line-height: 1.95; letter-spacing: 0.02em;
}
p.verse-label {
  font-family: "SimHei", "黑体", "Heiti SC", "Noto Sans CJK SC", sans-serif;
  text-indent: 0; margin: 1.1em 0 0.4em 1em;
  font-size: 0.88em; color: #555;
}

/* 批语 */
p.crit {
  font-family: "Kaiti SC", "STKaiti", "KaiTi", "楷体", serif;
  text-indent: 0; margin: 0.6em 0.8em;
  font-size: 0.88em; line-height: 1.75; color: #B00000;
}

/* 情榜 */
h2.qb-title {
  font-family: "SimHei", "黑体", "Heiti SC", "Noto Sans CJK SC", sans-serif;
  font-size: 0.95em; font-weight: normal; text-indent: 0;
  margin: 1.3em 0 0.4em 0;
}
p.qb-list { text-indent: 0; margin: 0 0 0.2em 1.4em; font-size: 0.95em; }

/* 附录二的小节与条目 */
h2.sec {
  font-family: "SimHei", "黑体", "Heiti SC", "Noto Sans CJK SC", sans-serif;
  font-size: 1em; font-weight: normal; text-indent: 0;
  margin: 1.5em 0 0.6em 0;
}
h2.sec3 { font-size: 0.95em; font-weight: bold; color: #333;
          text-indent: 0; margin: 1.2em 0 0.5em 0; }
p.item { text-indent: 0; margin: 0.35em 0 0.35em 1.5em; font-size: 0.94em; }

/* 说明页 */
h1.notes-t { font-size: 1.25em; font-weight: normal; margin: 0 0 1.2em 0; text-indent: 0; }
p.note { text-indent: 0; margin: 0.85em 0; font-size: 0.95em; }
p.note-url {
  text-indent: 0; margin: 0.5em 0 0.5em 2em;
  font-size: 0.9em; color: #333; word-break: break-all;
}

/* 书末标记 */
p.end { text-indent: 0; text-align: center; margin: 2em 0; color: #555; }

/* 书名页 */
div.tp { margin-top: 4em; text-align: center; }
div.tp .t1 { font-family: "STLiti", "LiSu", "隶书", "Kaiti SC", "STKaiti", "KaiTi", "楷体", serif;
             font-size: 1.9em; letter-spacing: 0.08em; }
div.tp .t2 { font-size: 1.05em; color: #444; margin-top: 1.2em; }
div.tp .t3 { font-size: 0.9em; color: #666; margin-top: 3.5em; line-height: 1.9; }
div.tp .t4 { font-size: 0.85em; color: #777; margin-top: 2.5em; }

/* 目录 */
nav h1 { font-size: 1.25em; font-weight: normal; margin: 0 0 1.2em 0; }
nav ol { list-style: none; margin: 0; padding-left: 1.1em; }
nav > ol { padding-left: 0; }
nav li { margin: 0.4em 0; line-height: 1.6; }
nav a { text-decoration: none; color: #1a1a1a; }
nav > ol > li > a { color: #555; letter-spacing: 0.08em; }

/* 封面：图片铺满 */
body.cover { margin: 0; padding: 0; text-align: center; }
body.cover img { max-width: 100%; max-height: 100%; }
"""


def esc(s):
    return html.escape(s, quote=False)


def load(path):
    t = open(path, encoding="utf-8").read()
    body = re.sub(r"^---[\s\S]*?---\s*", "", t, count=1).strip()
    parts = [x.strip() for x in body.split("\n\n") if x.strip()]
    return parts[0].lstrip("# ").strip(), parts[1:]


def is_verse(s):
    return len(s) <= 34 and s.endswith(("。", "？", "！")) and "，" in s


def verse_like(p):
    """整段是诗：按句切开后，每句不超过九字、句数不少于三。"""
    segs = [x for x in re.split(r"(?<=[。！？])", p.replace("\n", "")) if x.strip()]
    if len(segs) < 3:
        return None
    if any(len(re.sub(r"\s", "", x)) > 9 for x in segs):
        return None
    return [x.strip() for x in segs]


def verse_block(p):
    """整段以单换行分行的诗（如第八十八回回前诗）。"""
    lines = [x.strip() for x in p.split("\n") if x.strip()]
    if len(lines) < 2:
        return None
    for x in lines:
        if len(x) > 18:
            return None
        if any(len(y) > 8 for y in re.split(r"[，、]", x.rstrip("。！？"))):
            return None
    return lines


def poem_head(p):
    """原稿把回前诗与紧随的正文并成一段时，切出前头的诗句。"""
    flat = p.replace("\n", "")
    segs = [x for x in re.split(r"(?<=[。！？])", flat) if x.strip()]
    def looks_verse(s):
        s = s.strip()
        if len(s) > 18:
            return False
        return all(len(x) <= 8 for x in re.split(r"[，、]", s.rstrip("。！？")))

    k = 0
    while k < len(segs) and looks_verse(segs[k]):
        k += 1
    if 1 <= k < len(segs):
        return [s.strip() for s in segs[:k]], "".join(segs[k:]).strip()
    return None


def split_leading_crit(p):
    """剥出段首的批语（圆括号或方括号），返回 (批语列表, 余下正文)。"""
    segs, i, n = [], 0, len(p)
    while i < n and p[i] in "（[":
        close = "）" if p[i] == "（" else "]"
        j = p.find(close, i)
        if j < 0:
            break
        segs.append(p[i:j + 1])
        i = j + 1
        while i < n and p[i] in " \u3000":
            i += 1
    return segs, p[i:].strip()


QB = re.compile(r"^([“]?(?:-{2,}|—{1,2})金陵十二[^-—\n]+?-{2,})(.*)$", re.S)
SEC_RE = re.compile(r"^第[一二三四五六七八九十百零]+回$")


def render(paras, kind="ch"):
    """把段落列表转成 XHTML 片段。kind: ch（正文）/ ap（附录）"""
    out, in_verse = [], False
    for p in paras:
        mq = QB.match(p)
        if mq:
            head, rest = mq.group(1), mq.group(2).strip()
            quote = ""
            if head.startswith("“"):
                quote, head = "“", head[1:]
            out.append('<h2 class="qb-title">%s</h2>' % esc(head))
            for seg in (quote + rest).split("\n"):
                if seg.strip():
                    out.append('<p class="qb-list">%s</p>' % esc(seg.strip()))
            in_verse = False
            continue
        if p.startswith(("诗云：", "词云：")):
            out.append('<p class="verse-label">%s</p>' % esc(p))
            in_verse = True
            continue
        if p.startswith("§"):
            out.append('<h2 class="sec">%s</h2>' % esc(p.lstrip("§").strip()))
            in_verse = False
            continue
        if p.startswith("·"):
            out.append('<p class="item">%s</p>' % esc(p))
            in_verse = False
            continue
        if kind == "ap":
            if SEC_RE.match(p):
                out.append('<h2 class="sec3">%s</h2>' % esc(p))
            elif "版：" in p[:4]:
                out.append('<p class="item">%s</p>' % esc(p))
            else:
                out.append('<p>%s</p>' % esc(p))
            in_verse = False
            continue
        if p == "（全书完）":
            out.append('<p class="end">（全书完）</p>')
            in_verse = False
            continue
        if p.startswith(("（", "[")):
            segs, rest = split_leading_crit(p)
            for s in segs:
                out.append('<p class="crit">%s</p>' % esc(s))
            if rest:
                vl = verse_like(rest) if in_verse else None
                if vl:
                    for line in vl:
                        out.append('<p class="verse">%s</p>' % esc(line))
                else:
                    out.append('<p>%s</p>' % esc(rest))
            in_verse = False
            continue
        if in_verse:
            vb = verse_block(p)
            if vb:
                for line in vb:
                    out.append('<p class="verse">%s</p>' % esc(line))
                continue
            if is_verse(p) and len(p) <= 34:
                out.append('<p class="verse">%s</p>' % esc(p))
                continue
            vl = verse_like(p)
            if vl:                                  # 十独吟一类整段连排的诗
                for line in vl:
                    out.append('<p class="verse">%s</p>' % esc(line))
                continue
            ph = poem_head(p)                       # 诗与正文并在一段
            if ph:
                for line in ph[0]:
                    out.append('<p class="verse">%s</p>' % esc(line))
                if ph[1]:
                    out.append('<p>%s</p>' % esc(ph[1]))
                in_verse = False
                continue
        in_verse = False
        out.append('<p>%s</p>' % esc(p))
    return "\n".join(out)


def page(title, body, etype="chapter", cls="", lang="zh-CN"):
    return """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="%(lang)s" lang="%(lang)s">
<head>
  <meta charset="utf-8"/>
  <title>%(title)s</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body%(cls)s epub:type="bodymatter">
%(body)s
</body>
</html>
""" % {"lang": lang, "title": esc(title), "cls": (' class="%s"' % cls) if cls else "", "body": body}


def china_title(t):
    """『第百零八回 上 下』→ 三行"""
    m = re.match(r"^(第[^回]*回)\s+(.+)$", t)
    if not m:
        return '<h1 class="ch"><span class="mu">%s</span></h1>' % esc(t)
    no, rest = m.group(1), m.group(2)
    segs = rest.split(" ") if " " in rest else [rest]
    lines = "".join('<span class="mu">%s</span>' % esc(s) for s in segs)
    return '<h1 class="ch"><span class="no">%s</span>%s</h1>' % (esc(no), lines)


def ap_title(t):
    no, _, mu = t.partition("　")
    if not mu:
        return '<h1 class="ap"><span class="mu">%s</span></h1>' % esc(t)
    return '<h1 class="ap"><span class="no">%s</span><span class="mu">%s</span></h1>' % (
        esc(no), esc(mu))


def build_cover(path):
    W, H = 1400, 2000
    img = Image.new("RGB", (W, H), "#F7F3EA")
    d = ImageDraw.Draw(img)

    ink = "#2B2B2B"
    d.rectangle([60, 60, W - 60, H - 60], outline="#8C2B2B", width=3)
    d.rectangle([76, 76, W - 76, H - 76], outline="#8C2B2B", width=1)

    def center(text, y, font, fill=ink, spacing=0):
        if spacing:                       # 逐字加宽
            text = (" " * 0).join(text)
        bb = d.textbbox((0, 0), text, font=font)
        d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y), text, font=font, fill=fill)
        return bb[3] - bb[1]

    f_big = ImageFont.truetype(F_TITLE, 210, index=0)
    f_mid = ImageFont.truetype(F_BODY, 74, index=0)
    f_sm = ImageFont.truetype(F_BODY, 48, index=0)
    f_xs = ImageFont.truetype(F_BODY, 34, index=0)

    center("石头记", 360, f_big)
    center("癸酉本·后二十八回", 700, f_mid)
    d.line([(W / 2 - 240, 830), (W / 2 + 240, 830)], fill="#8C2B2B", width=2)
    center("按前八十回文风重写行文", 900, f_sm)
    center("润 色 本", 1010, ImageFont.truetype(F_TITLE, 92, index=0))
    center("正文二十八回　附录二种", 1420, f_xs, "#555")
    center(VERSION, 1490, f_xs, "#777")
    center("回目·诗·词·批语 一字未动", 1690, f_xs, "#666")

    img.save(path, "JPEG", quality=92)


def build(out_path):
    chs = []
    for f in sorted(glob.glob(os.path.join(ROOT, "polished/ch*.md"))):
        chs.append((os.path.splitext(os.path.basename(f))[0],) + load(f))
    apps = []
    for f in sorted(glob.glob(os.path.join(ROOT, "polished/appendix*.md"))):
        apps.append((os.path.splitext(os.path.basename(f))[0],) + load(f))

    tmp = os.path.join(ROOT, ".work")
    os.makedirs(tmp, exist_ok=True)
    cover_jpg = os.path.join(tmp, "epub-cover.jpg")
    build_cover(cover_jpg)

    files = {}          # 包内路径 -> bytes

    files["OEBPS/style.css"] = CSS.encode("utf-8")
    files["OEBPS/cover.jpg"] = open(cover_jpg, "rb").read()
    files["OEBPS/cover.xhtml"] = page(
        "封面",
        '<div><img src="cover.jpg" alt="%s"/></div>' % esc(TITLE),
        cls="cover",
    ).encode("utf-8")

    files["OEBPS/titlepage.xhtml"] = page(
        "书名", """<div class="tp">
  <p class="t1">石头记</p>
  <p class="t2">癸酉本·后二十八回　润色本</p>
  <p class="t3">原稿：石头记癸酉本（后二十八回）三周年纪念版·凡第六版<br/>
发布 何莉莉　整理 刘俊俊　2011-09-22</p>
  <p class="t4">%s<br/>%s</p>
</div>""" % (esc(VERSION), esc(URL)),
    ).encode("utf-8")

    notes = [
        ("p", "一、本书是《石头记》癸酉本后二十八回的润色本。原稿的回目、诗、词、批语一字未动，"
              "所改者仅为行文——句法、词汇、标点，按人民文学出版社《红楼梦》前八十回"
              "（中国艺术研究院红楼梦研究所校注本）的语言统计特征重写。"),
        ("p", "二、原稿的文字问题不代为遮掩：回目中的错字（如「行狭义」「大瘐岭」）、"
              "批语中的误植（如「如梗在喉」）、回前诗不合近体诗格律，均按原样保留，"
              "逐条说明见附录二《勘误与保留说明》。"),
        ("p", "三、原稿并非曹雪芹手笔，其真伪与来源在学界有争议。本书只处理语言，"
              "不主张任何考证结论；以本书作为「曹雪芹原文」或红学证据的引用，均属误用。"),
        ("p", "四、正文中少量原稿误植已改正（如「丫鬓」改「丫鬟」、「阂府」改「阖府」），"
              "原稿与改后对照亦见附录二。"),
        ("p", "五、正文后附《前八十回批语摘录与版本备忘录》，系原稿编者所附，"
              "不属第百零八回正文，单列为附录一。附录内原文与批语混排，不另标色。"),
        ("p", "六、本书文本以 CC BY-NC-SA 4.0 发布，禁止商业使用。"),
        ("p", "七、本书的校订底稿、逐回校订记录与核验工具，均开源发布在下列地址："),
        ("url", URL),
        ("p", "发现讹误、异文或体例问题，欢迎在仓库中提出，以便后续版本修订。"),
    ]
    nb = ['<h1 class="notes-t">几点说明</h1>']
    for kind, t in notes:
        nb.append('<p class="%s">%s</p>' % ("note-url" if kind == "url" else "note", esc(t)))
    files["OEBPS/notes.xhtml"] = page("几点说明", "\n".join(nb), etype="preface").encode("utf-8")

    items, spine = [], []

    def add(fid, href, media, props=None, linear=None):
        """linear 为 None 表示只进 manifest，不进 spine。"""
        items.append((fid, href, media, props))
        if linear:
            spine.append((fid, linear))

    add("nav", "nav.xhtml", "application/xhtml+xml", "nav", "no")
    add("css", "style.css", "text/css")
    add("cover-img", "cover.jpg", "image/jpeg", "cover-image")
    add("cover", "cover.xhtml", "application/xhtml+xml", None, "yes")
    add("titlepage", "titlepage.xhtml", "application/xhtml+xml", None, "yes")
    add("notes", "notes.xhtml", "application/xhtml+xml", None, "yes")

    nav_ch, nav_ap = [], []
    for cid, title, paras in chs:
        fn = cid + ".xhtml"
        files["OEBPS/" + fn] = page(title, china_title(title) + "\n" + render(paras)).encode("utf-8")
        add(cid, fn, "application/xhtml+xml", None, "yes")
        nav_ch.append((title, fn))

    for cid, title, paras in apps:
        fn = cid + ".xhtml"
        files["OEBPS/" + fn] = page(title, ap_title(title) + "\n" + render(paras, "ap")).encode("utf-8")
        add(cid, fn, "application/xhtml+xml", None, "yes")
        nav_ap.append((title, fn))

    nav = ['<nav epub:type="toc" id="toc"><h1>目录</h1><ol>']
    nav.append("<li><a href=\"notes.xhtml\">几点说明</a></li>")
    nav.append("<li><a href=\"ch081.xhtml\">正文</a><ol>")
    for title, fn in nav_ch:
        nav.append('<li><a href="%s">%s</a></li>' % (fn, esc(title)))
    nav.append("</ol></li>")
    nav.append("<li><a href=\"appendix.xhtml\">附录</a><ol>")
    for title, fn in nav_ap:
        nav.append('<li><a href="%s">%s</a></li>' % (fn, esc(title)))
    nav.append("</ol></li></ol></nav>")
    nav.append('<nav epub:type="landmarks" id="lm" hidden="hidden"><ol>')
    nav.append('<li><a epub:type="cover" href="cover.xhtml">封面</a></li>')
    nav.append('<li><a epub:type="toc" href="nav.xhtml">目录</a></li>')
    nav.append('<li><a epub:type="bodymatter" href="ch081.xhtml">正文</a></li>')
    nav.append("</ol></nav>")
    files["OEBPS/nav.xhtml"] = page("目录", "\n".join(nav)).encode("utf-8")

    # NCX：老阅读器（掌阅、多看、部分 Kindle）仍读这个
    pts, order = [], 1
    for title, fn in [("几点说明", "notes.xhtml")] + nav_ch + nav_ap:
        pts.append('    <navPoint id="np%d" playOrder="%d">'
                   "<navLabel><text>%s</text></navLabel>"
                   '<content src="%s"/></navPoint>' % (order, order, esc(title), fn))
        order += 1
    ncx = """<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="zh-CN">
  <head>
    <meta name="dtb:uid" content="guiyou-28-polished-%(ver)s"/>
    <meta name="dtb:depth" content="1"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle><text>%(title)s</text></docTitle>
  <navMap>
%(pts)s
  </navMap>
</ncx>
""" % {"ver": VERSION, "title": esc(TITLE), "pts": "\n".join(pts)}
    files["OEBPS/toc.ncx"] = ncx.encode("utf-8")
    add("ncx", "toc.ncx", "application/x-dtbncx+xml")

    # 阅读顺序：封面、书名页、说明、二十八回、附录一、附录二，目录置于末尾
    spine = [(i, "no" if i == "nav" else "yes")
             for i in (["cover", "titlepage", "notes"]
                       + [c for c, _, _ in chs]
                       + [a for a, _, _ in apps]
                       + ["nav"])]

    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    man = []
    for fid, href, media, props in items:
        p = ' properties="%s"' % props if props else ""
        man.append('    <item id="%s" href="%s" media-type="%s"%s/>' % (fid, href, media, p))
    sp = ['    <itemref idref="%s"%s/>' % (i, "" if lin == "yes" else ' linear="%s"' % lin)
          for i, lin in spine]

    opf = """<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="zh-CN">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="uid">guiyou-28-polished-%(ver)s</dc:identifier>
    <dc:title>%(title)s·%(sub)s</dc:title>
    <dc:creator id="cre1">何莉莉 发布；刘俊俊 整理（原稿）</dc:creator>
    <dc:language>zh-CN</dc:language>
    <dc:date>2026-11-23</dc:date>
    <dc:rights>CC BY-NC-SA 4.0（禁止商业使用）</dc:rights>
    <dc:description>《石头记》癸酉本后二十八回的润色本。回目、诗、词、批语一字未动，只按前八十回文风重写行文。</dc:description>
    <dc:source>石头记癸酉本（后二十八回）三周年纪念版·凡第六版</dc:source>
    <meta property="dcterms:modified">%(now)s</meta>
    <meta name="cover" content="cover-img"/>
  </metadata>
  <manifest>
%(man)s
  </manifest>
  <spine toc="ncx" page-progression-direction="ltr">
%(spine)s
  </spine>
  <guide>
    <reference type="cover" href="cover.xhtml" title="封面"/>
    <reference type="toc" href="nav.xhtml" title="目录"/>
    <reference type="text" href="ch081.xhtml" title="正文"/>
  </guide>
</package>
""" % {"ver": VERSION, "title": esc(TITLE), "sub": esc(SUBTITLE), "now": now,
       "man": "\n".join(man), "spine": "\n".join(sp)}
    files["OEBPS/content.opf"] = opf.encode("utf-8")

    container = """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with zipfile.ZipFile(out_path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip",
                   compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        for name in sorted(files):
            z.writestr(name, files[name], compress_type=zipfile.ZIP_DEFLATED)
    return out_path


def verify(path):
    """结构自检：mimetype、XML 良构、manifest 与文件一一对应。"""
    import xml.etree.ElementTree as ET
    z = zipfile.ZipFile(path)
    infos = z.infolist()
    assert infos[0].filename == "mimetype", "mimetype 必须第一个"
    assert infos[0].compress_type == zipfile.ZIP_STORED, "mimetype 不能压缩"
    assert z.read("mimetype") == b"application/epub+zip"
    bad = []
    for n in z.namelist():
        if n.endswith((".xhtml", ".opf", ".xml")):
            try:
                ET.fromstring(z.read(n))
            except Exception as e:
                bad.append((n, str(e)))
    assert not bad, bad
    ns = {"o": "http://www.idpf.org/2007/opf"}
    opf = ET.fromstring(z.read("OEBPS/content.opf"))
    man = {i.get("href") for i in opf.findall(".//o:manifest/o:item", ns)}
    have = {n[len("OEBPS/"):] for n in z.namelist() if n.startswith("OEBPS/")}
    missing = {h for h in man if h.split("#")[0] not in have}
    assert not missing, "manifest 指向缺失文件：%s" % missing
    spine = [i.get("idref") for i in opf.findall(".//o:spine/o:itemref", ns)]
    ids = {i.get("id") for i in opf.findall(".//o:manifest/o:item", ns)}
    assert set(spine) <= ids, "spine 引用了不存在的 id"
    return len(man), len(spine), len(z.namelist())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(
        ROOT, "dist", "guiyou-28-polished-%s.epub" % VERSION))
    a = ap.parse_args()
    p = build(a.out)
    n_items, n_spine, n_files = verify(p)
    print("生成 %s（%.1f MB）manifest %d 项，spine %d 项，包内 %d 个文件"
          % (p, os.path.getsize(p) / 1048576, n_items, n_spine, n_files))


if __name__ == "__main__":
    main()
