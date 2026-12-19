#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 polished/ 的二十八回与附录合排成一本书，输出 A5 PDF。

排版约定：
- 正文宋体，诗词楷体，回目隶书，批语楷体朱色；
- 标点避头尾（行首不放收尾标点，行尾不放起首标点），逐行手工断；
- 附录单列（附录一 前八十回批语摘录、附录二 勘误与保留说明），不计入第百零八回。

用法:
    python tools/build_pdf.py --version V0.5-rc1
"""
import argparse
import glob
import os
import re
import sys

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A5
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, NextPageTemplate,
                                PageBreak, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FONTS = {
    "Song": (r"C:\Windows\Fonts\simsun.ttc", 0),      # 宋体
    "Hei": (r"C:\Windows\Fonts\simhei.ttf", None),    # 黑体
    "Li": (r"C:\Windows\Fonts\SIMLI.TTF", None),      # 隶书
    "Kai": (r"C:\Windows\Fonts\STKAITI.TTF", None),   # 楷体
}

if __package__:
    from .edition import VERSION, publication_date, book_parts, BOOK_TITLE, BOOK_ROW, rank_entries, SEC, INLINE, verse_indices
else:
    from edition import VERSION, publication_date, book_parts, BOOK_TITLE, BOOK_ROW, rank_entries, SEC, INLINE, verse_indices
TITLE = "石头记（癸酉本）后二十八回"
SUBTITLE = "按前八十回文风重写行文·润色本"
FRONT_PAGES = 4

# 避头尾：不可出现在行首 / 不可出现在行尾
NO_START = "，。、；：？！）〕〉》」』】”’·…％‰℃"
NO_END = "（〔〈《「『【“‘"


def register_fonts():
    for name, (path, idx) in FONTS.items():
        if not os.path.exists(path):
            sys.exit("缺字体：%s" % path)
        f = TTFont(name, path) if idx is None else TTFont(name, path, subfontIndex=idx)
        pdfmetrics.registerFont(f)


ASCII = set("0123456789abcdefghijklmnopqrstuvwxyz"
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ._~:/?#@!$&*+=%-")


def _tokens(text):
    """把「字＋后随标点」绑成不可分单元；ASCII 连写（网址、西文）整串不拆。

    任何以行首禁则标点开头的单元，一律并入前一个单元，确保标点不起行。
    """
    toks, i, n = [], 0, len(text)

    def push(tok):
        if tok and tok[0] in NO_START and toks:
            toks[-1] += tok                 # 标点并入前一个单元
        elif tok:
            toks.append(tok)

    while i < n:
        if text.startswith(('——','……'), i):
            push(text[i:i+2])
            i += 2
            continue
        if text[i] in ASCII:                 # 网址与西文：整串作一个单元
            j = i + 1
            while j < n and text[j] in ASCII:
                j += 1
            push(text[i:j])
            i = j
            continue
        j = i + 1
        while j < n and text[j] in NO_START:
            j += 1
        if text[i] in NO_END and j < n:
            k = j + 1
            while k < n and text[k] in NO_START:
                k += 1
            j = k
        push(text[i:j])
        i = j
    return toks


def wrap_cjk(text, width, font, size, indent=0.0):
    """按不可分单元断行：标点不起行、开引号不收行。"""
    lines, cur, w = [], "", 0.0
    limit = width - indent - 1.5 if indent else width - 1.5
    for tk in _tokens(text):
        tw = pdfmetrics.stringWidth(tk, font, size)
        if cur and w + tw > limit:
            lines.append(cur)
            cur, w = tk, tw
            limit = width - 1.5
        else:
            cur += tk
            w += tw
    if cur:
        lines.append(cur)
    return lines


def is_verse(s):
    return len(s) <= 34 and s.endswith(("。", "？", "！")) and "，" in s


def split_leading_crit(p):
    """剥出段首的批语（圆括号、方括号或【】），返回 (批语列表, 余下正文)。

    原稿有「（应第一回脂批……）两个吟罢……」这类批语与正文挤在一段的写法，
    整段标朱会把正文也染红，故按括号切开分别排。
    """
    segs, i, n = [], 0, len(p)
    while i < n and p[i] in "（[【":
        close = "）" if p[i] == "（" else ("]" if p[i] == "[" else "】")
        j = p.find(close, i)
        if j < 0:
            break
        segs.append(p[i:j + 1])
        i = j + 1
        while i < n and p[i] in " \u3000":
            i += 1
    return segs, p[i:].strip()


def load_md(path):
    return book_parts(path)


def load_book():
    chs = []
    for f in sorted(glob.glob(os.path.join(ROOT, "polished/ch*.md"))):
        paras = load_md(f)
        chs.append((paras[0].lstrip("# ").strip(), paras[1:]))
    apps = []
    for f in sorted(glob.glob(os.path.join(ROOT, "polished/appendix*.md"))):
        paras = load_md(f)
        apps.append((paras[0].lstrip("# ").strip(), paras[1:]))
    return chs, apps


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Book(BaseDocTemplate):
    def __init__(self, filename, **kw):
        BaseDocTemplate.__init__(self, filename, **kw)
        self.chapter = ""
        self.front = 0                 # 前置页数，首遍为 0（不显示页码）
        self.pages = []
        self._no = ""
        self._up = ""

    def afterFlowable(self, flowable):
        name = getattr(getattr(flowable, "style", None), "name", "")
        if name == "ChapterNo":
            self._no = flowable.getPlainText()
            self._up = ""
        elif name == "ChapterMu":
            self._up = flowable.getPlainText()
        elif name == "ChapterMuLast":
            tail = flowable.getPlainText()
            txt = "%s　%s" % (self._no, tail) if not self._up else \
                "%s　%s %s" % (self._no, self._up, tail)
            self.chapter = txt
            key = "k%d" % self.page
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(txt, key, level=0)
            self.pages.append((txt, self.page))

    def on_page(self, canv, doc):
        canv.saveState()
        if doc.page > doc.front:
            canv.setFont("Kai", 8.5)
            canv.setFillGray(0.38)
            canv.drawCentredString(A5[0] / 2, A5[1] - 14 * mm, doc.chapter)
            canv.setStrokeGray(0.78)
            canv.setLineWidth(0.4)
            canv.line(20 * mm, A5[1] - 17 * mm, A5[0] - 20 * mm, A5[1] - 17 * mm)
            canv.setFont("Song", 9)
            canv.setFillGray(0.3)
            canv.drawCentredString(A5[0] / 2, 12 * mm, str(doc.page - doc.front))
        canv.restoreState()


from reportlab.platypus import Flowable


class RankRow(Flowable):
    # Keep each four-entry row together. Draw at fixed advances, independent of space glyph widths.
    def __init__(self, text):
        super().__init__()
        self.cells = rank_entries(text)
        self.height = 17

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        return self.width, self.height

    def draw(self):
        size = min(9.0, self.width / 32)
        x = (self.width - 32*size) / 2
        self.canv.setFont('Song', size)
        for i, cell in enumerate(self.cells):
            for j, ch in enumerate(cell):
                if ch != '　':
                    self.canv.drawString(x + (8*i+j)*size, 5, ch)


def _build(out_path, version, toc_entries, front=0):
    register_fonts()
    chs, apps = load_book()

    def P(text, style, font, size, width, indent=0.0):
        if re.match(r"^\S　\S——", text):
            # ReportLab splits on ideographic spaces. Keep the em as an explicit advance.
            from reportlab.pdfbase.pdfmetrics import stringWidth
            gap_size = size / stringWidth('\u00a0',font,1)
            lines = wrap_cjk(text.replace('　','名',1),width,font,size,indent)
            html = '<br/>'.join(esc(line) for line in lines)
            return Paragraph(html[:1]+f'<font size="{gap_size}">&#160;</font>'+html[2:],style)
        text = text.replace(" ", "\u00a0")      # 空格不参与断行
        lines = [line for part in text.splitlines()
                 for line in wrap_cjk(part, width, font, size, indent)]
        def styled(line, start):
            if style.name != 'Body':
                return esc(line)
            chunks, cursor = [], 0
            for match in INLINE.finditer(text):
                a,b = max(0,match.start()-start), min(len(line),match.end()-start)
                if a < b:
                    tag = '<font name="Kai" color="#B00000">' if match[0].startswith('【') else '<font name="Kai">'
                    chunks.extend([esc(line[cursor:a]), tag+esc(line[a:b])+'</font>'])
                    cursor=b
            return ''.join(chunks)+esc(line[cursor:])
        offsets, cursor = [], 0
        for line in lines:
            cursor=text.index(line,cursor)
            offsets.append(styled(line,cursor))
            cursor+=len(line)
        return Paragraph('<br/>'.join(offsets),style)

    W = A5[0] - 40 * mm

    body = ParagraphStyle("Body", fontName="Song", fontSize=10.5, leading=18.5,
                          firstLineIndent=21, alignment=TA_JUSTIFY, wordWrap=None,
                          spaceAfter=2)
    verse = ParagraphStyle("Verse", fontName="Kai", fontSize=10, leading=16.5,
                           leftIndent=24, wordWrap=None)
    verse_label = ParagraphStyle("VerseLabel", fontName="Kai", fontSize=9.5, leading=16,
                                 spaceBefore=6, spaceAfter=4, wordWrap=None)
    crit = ParagraphStyle("Crit", fontName="Kai", fontSize=9, leading=15,
                          leftIndent=12, rightIndent=12, wordWrap=None,
                          textColor="#B00000", spaceBefore=2, spaceAfter=2)
    ch_no = ParagraphStyle("ChapterNo", fontName="Li", fontSize=12, leading=18,
                           alignment=TA_CENTER, spaceBefore=6, spaceAfter=8)
    ch_mu = ParagraphStyle("ChapterMu", fontName="Li", fontSize=15, leading=25,
                           alignment=TA_CENTER, spaceAfter=2)
    ch_mu_last = ParagraphStyle("ChapterMuLast", parent=ch_mu, spaceAfter=22)
    qb_title = ParagraphStyle("QBTitle", fontName="Hei", fontSize=9.5, leading=16,
                              spaceBefore=7, spaceAfter=3)
    toc1 = ParagraphStyle("TOC1", fontName="Song", fontSize=9, leading=15, wordWrap=None)
    toc2 = ParagraphStyle("TOC2", parent=toc1, alignment=2)
    toc_title = ParagraphStyle("TOCTitle", fontName="Li", fontSize=17, leading=30,
                               alignment=TA_CENTER, spaceAfter=14)
    note = ParagraphStyle("Note", fontName="Song", fontSize=9.5, leading=17,
                          alignment=TA_JUSTIFY, wordWrap=None, spaceAfter=6)
    ap_body = ParagraphStyle("ApBody", fontName="Song", fontSize=10.5, leading=17.2,
                             firstLineIndent=21, alignment=TA_JUSTIFY, wordWrap=None,
                             spaceAfter=1.5)
    ap_sec = ParagraphStyle("ApSec", fontName="Hei", fontSize=10, leading=16.5,
                            spaceBefore=9, spaceAfter=3)
    ap_item = ParagraphStyle("ApItem", fontName="Song", fontSize=9.5, leading=16,
                             leftIndent=24, rightIndent=0, wordWrap=None, spaceAfter=0.5)
    end_mark = ParagraphStyle("EndMark", fontName="Song", fontSize=10, leading=18,
                              alignment=TA_CENTER, textColor="#555555",
                              spaceBefore=10, spaceAfter=10)
    url_st = ParagraphStyle("Url", fontName="Song", fontSize=9.5, leading=16.5,
                            leftIndent=21, rightIndent=0, wordWrap=None, spaceAfter=6)

    for st in (body, verse, verse_label, crit, ch_no, ch_mu, ch_mu_last,
               qb_title, toc1, toc2, toc_title, note, ap_sec, ap_item,
               url_st, ap_body, end_mark):
        st.allowWidows = st.allowOrphans = 0
        st.splitLongWords = 0          # 行已手工断好，禁止 reportlab 二次切

    ap_sub = ParagraphStyle('ApSub', parent=ap_sec, fontName='Kai',fontSize=11,leading=19,spaceBefore=10,spaceAfter=4)
    ap_sec.fontSize, ap_sec.leading, ap_sec.spaceBefore = 11, 20, 12
    ap_item.firstLineIndent, ap_item.leftIndent, ap_item.spaceAfter = -18, 18, 3
    foot = ParagraphStyle('Original',parent=ap_item,fontSize=9,leading=15.5,textColor='#403a35',leftIndent=24,firstLineIndent=-24)
    for st in (ap_sub,ap_sec,verse_label,qb_title):
        st.keepWithNext=1
    doc = Book(out_path, pagesize=A5,
               leftMargin=20 * mm, rightMargin=20 * mm,
               topMargin=22 * mm, bottomMargin=20 * mm,
               title=TITLE, author="金俊俊 何玄鹤 整理（原稿）；个人研究校样",
               subject=SUBTITLE, creator="guiyou-28-polished " + version)
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([
        PageTemplate(id="front", frames=[frame], onPageEnd=doc.on_page),
        PageTemplate(id="main", frames=[frame], onPageEnd=doc.on_page),
    ])

    S = []
    S.append(Spacer(1, 38 * mm))
    S.append(Paragraph(TITLE, ParagraphStyle("T1", fontName="Li", fontSize=20,
                                             leading=30, alignment=TA_CENTER)))
    S.append(Spacer(1, 6 * mm))
    S.append(Paragraph(SUBTITLE, ParagraphStyle("T2", fontName="Kai", fontSize=12,
                                                leading=20, alignment=TA_CENTER)))
    S.append(Spacer(1, 48 * mm))
    for line in ["原稿：癸酉本石头记后28回（2017 当代世界出版社 典藏版）",
                 "整理 金俊俊　何玄鹤"]:
        S.append(Paragraph(line, ParagraphStyle("T3", fontName="Kai", fontSize=9,
                                                leading=16, alignment=TA_CENTER,
                                                textColor="#555555")))
    S.append(Spacer(1, 14 * mm))
    S.append(Paragraph(version, ParagraphStyle("T5", fontName="Song", fontSize=10,
                                               alignment=TA_CENTER, textColor="#666666")))
    S.append(PageBreak())

    S.append(Paragraph("几点说明", ParagraphStyle("NT", fontName="Li", fontSize=14,
                                                  leading=22, spaceAfter=12)))
    notes = [
        ("p", "一、本书是《石头记》癸酉本后二十八回的润色本。原稿的回目、诗、词、批语一字未动，"
              "所改者仅为行文——句法、词汇、标点，按人民文学出版社《红楼梦》前八十回"
              "（中国艺术研究院红楼梦研究所校注本）润色。文风统计排除第六十四、六十七回。"),
        ("p", "二、原稿的文字问题不代为遮掩：回目中的生造词（如「孤倔王孙」「淡后事今生」）、"
              "残诗缺字与脱漏（如第八十七回仅存残句、第八十五回脱漏一联）、"
              "回前诗多首不谐平仄，均按原样保留，逐条说明见附录二《勘误与保留说明》。"),
        ("p", "三、原稿的作者与来源尚有争议。本书只处理语言，"
              "不主张任何考证结论；以本书作为「曹雪芹原文」或红学证据的引用，均属误用。"),
        ("p", "四、正文中少量原稿误植已改正（如「阂府」改「阖府」、「强吞虎咽」改「狼吞虎咽」），"
              "原稿与改后对照亦见附录二。"),
        ("p", "五、正文后附《前八十回批语摘录》，系 2017 年蓝皮原书所附，"
              "不属第百零八回正文，单列为附录一。附录内原文与批语混排，不另标色。"),
        ("p", "六、各回末的蓝皮本原注保留原序号。序号后列底本定位词，再列原注。正文或经润色，字面未必与定位词相同。"),
        ("p", "七、本册为个人研究校样。底本、整理、注释及所引文字的权利归相应权利人。未经许可，请勿上传或转发。"),
    ]
    for kind, t in notes:
        if kind == "url":
            S.append(P(t, url_st, "Song", 9.5, W - 21))
        else:
            S.append(P(t, note, "Song", 9.5, W))
    S.append(PageBreak())

    S.append(Paragraph("目　录", toc_title))
    entries = toc_entries if toc_entries is not None else \
        [(t, 0) for t, _ in chs] + [(t, 0) for t, _ in apps]
    rows = [[P(x, toc1, "Song", 9, W - 34), Paragraph(str(n), toc2)] for x, n in entries]
    tbl = Table(rows, colWidths=[W - 34, 34])
    tbl.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1.8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    S.append(tbl)
    S.append(NextPageTemplate("main"))
    S.append(PageBreak())

    # 只在有短尾页的回次略收行距，回内统一，字号、诗词与注文不变。
    # 保留 Body 名称，供 P() 识别行内诗和朱批。
    compact_body = ParagraphStyle("Body", parent=body, leading=18.3)
    short_ends = {85, 98, 99, 104, 105, 106}

    def emit(title, paras, body_style=body):
        if title.startswith("附录"):
            no, _, mu = title.partition("　")
            S.append(Paragraph(esc(no), ch_no))
            S.append(Paragraph(esc(mu or title), ch_mu_last))
            for p in paras:
                if SEC.fullmatch(p) or p.startswith('§（'):
                    S.append(P(p.lstrip('§'),ap_sub,'Kai',11,W))
                elif p.startswith('§'):
                    S.append(P(p[1:],ap_sec,'Hei',11,W))
                elif p.startswith('·') or re.match(r'^（[0-9]+）',p):
                    S.append(P(p,ap_item,'Song',9.5,W-18))
                elif p.startswith('癸酉本石头记前八十回'):
                    S.append(P(p,ap_sub,'Kai',11,W))
                else:
                    S.append(P(p,ap_body,'Song',10.5,W,indent=21))
            return
        m = re.match(r"^(第[^回]*回)\s+(.+)$", title)
        if m and " " in m.group(2):
            S.append(Paragraph(esc(m.group(1)), ch_no))
            up, down = m.group(2).split(" ", 1)
            S.append(Paragraph(esc(up), ch_mu))
            S.append(Paragraph(esc(down), ch_mu_last))
        else:
            S.append(Paragraph(esc(title), ch_mu_last))
        verses = verse_indices(paras)
        for i,p in enumerate(paras):
            if p == '蓝皮本原注':
                S.append(P(p,ap_sub,'Kai',11,W))
                continue
            if p.startswith('〔'):
                S.append(P(p,foot,'Song',9,W-24))
                continue
            if BOOK_TITLE.match(p):
                S.append(P(p, qb_title, "Hei", 9.5, W))
                continue
            if BOOK_ROW.match(p):
                S.append(RankRow(p))
                continue
            if i in verses:
                S.append(P(p, verse, "Kai", 10, W - 24))
                continue
            if p.startswith(("诗云：", "词云：")):
                S.append(P(p, verse_label, "Kai", 9.5, W))
                continue
            if p == "（全书完）":
                S.append(P(p, end_mark, "Song", 10, W))
                continue
            if p.startswith(("（", "[", "【")):
                segs, rest = split_leading_crit(p)
                for s in segs:                        # 批语朱色
                    S.append(P(s, crit, "Kai", 9, W - 24))
                if rest:                              # 同段正文按正文排
                    S.append(P(rest, body_style, "Song", 10.5, W, indent=21))
                continue
            S.append(P(p, body_style, "Song", 10.5, W, indent=21))

    for idx, (title, paras) in enumerate(chs):
        if idx:
            S.append(PageBreak())
        emit(title, paras, compact_body if idx + 81 in short_ends else body)

    for title, paras in apps:
        S.append(PageBreak())
        emit(title, paras)

    doc.front = front
    doc.build(S)
    return doc.pages if toc_entries is None else out_path


def link_original_notes(path):
    """在已排定的字形上添加页内跳转，保留目录、断行和页码。"""
    import pymupdf
    from pathlib import Path
    from tempfile import TemporaryDirectory
    if __package__:
        from .blue_notes import notes_for, note_links
    else:
        from blue_notes import notes_for, note_links
    with TemporaryDirectory(dir=Path(path).parent) as folder:
        linked = Path(folder) / 'linked.pdf'
        with pymupdf.open(path) as doc:
            toc = doc.get_toc()
            for idx in range(28):
                chapter = 81 + idx
                notes = notes_for(Path(f'ch{chapter:03}.md'))
                if not notes:
                    continue
                chars, positions = [], []
                for page_no in range(toc[idx][2]-1, toc[idx+1][2]-1):
                    page = doc[page_no]
                    for block in page.get_text('rawdict')['blocks']:
                        for line in block.get('lines', []):
                            if not (50 < line['bbox'][1] < page.rect.height-45):
                                continue
                            for span in line['spans']:
                                for char in span['chars']:
                                    if not char['c'].isspace():
                                        chars.append(char['c'])
                                        positions.append((page_no, pymupdf.Rect(char['bbox'])))
                body, tail = ''.join(chars).rsplit('蓝皮本原注', 1)
                for number, phrase, label in note_links(chapter, notes[1:]):
                    if body.count(phrase)!=1 or tail.count(label)!=1:
                        raise ValueError((chapter, number, phrase))
                    a = body.index(phrase)
                    b = len(chars)-len(tail)+tail.index(label)
                    for start, length, dest in [(a,len(phrase),b),(b,len(label),a)]:
                        target, point = positions[dest]
                        groups = {}
                        for pn, rect in positions[start:start+length]:
                            key = (pn, round(rect.y0, 1))
                            groups[key] = groups.get(key, rect) | rect
                        for (pn, _), rect in groups.items():
                            page = doc[pn]
                            page.insert_link({'kind':pymupdf.LINK_GOTO, 'from':rect, 'page':target,
                                              'to':pymupdf.Point(0,max(0,point.y0-25))})
                            page.draw_line(rect.bl, rect.br, color=(.2,.32,.48), width=.45)
            doc.save(linked)
        os.replace(linked, path)


def build(out_path, version=VERSION):
    publication_date(version)
    pages = _build(out_path, version, None, 0)          # 首遍不印页码
    front = pages[0][1] - 1                             # 正文首页物理页 - 1
    entries = [(t, max(1, p - front)) for t, p in pages]
    _build(out_path, version, entries, front)
    link_original_notes(out_path)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--version", default=VERSION)
    a = ap.parse_args()
    publication_date(a.version)
    if not a.out:
        a.out = os.path.join(ROOT, "dist", f"guiyou-28-polished-{a.version}.pdf")
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    p = build(a.out, a.version)
    print("生成 %s（%.1f MB）" % (p, os.path.getsize(p) / 1048576))


if __name__ == "__main__":
    main()
