"""PDF 与 EPUB 共用的版本规则和段落边界。"""
from datetime import datetime
from pathlib import Path
import re

VERSION = 'V0.5-rc6'


def publication_date(version):
    if re.fullmatch(r'V0\.[1-9]\d*-rc[1-9]\d*', version):
        return None
    if not re.fullmatch(r'V0\.[1-9]\d*\.[0-9]{8}', version):
        raise ValueError('版本格式：V0.X.YYYYMMDD 或 V0.X-rcN')
    return datetime.strptime(version.rsplit('.', 1)[1], '%Y%m%d').date().isoformat()


def paragraphs(path):
    text = Path(path).read_text(encoding='utf8')
    text = re.sub(r'\A---\n.*?\n---\s*', '', text, count=1, flags=re.S)
    # 回前批内部可有空行。以完整括号为界分组，保留内部分行。
    text = re.sub(r'【[^】]*】', lambda m: re.sub(r'\n+', '\n', m[0]), text)
    return [p.strip() for p in text.split('\n\n') if p.strip()]


BOOK_TITLE = re.compile(r'^——金陵十二[^—\n]+——$')
BOOK_ROW = re.compile(r'^[^—]{2,3}—{1,2}[^—，。]+，[^—]+——')
COUPLET = re.compile(r'^“?(?:[^，。！？：；“”]{7}，[^，。！？：；“”]{7}[。！？]|[^，。！？：；“”]{5}，[^，。！？：；“”]{5}[。！？])”?$')


if __package__:
    from .blue_notes import notes_for
else:
    from blue_notes import notes_for

SEC = re.compile(r'^第[一二三四五六七八九十百零]+回$')
INLINE = re.compile(r'【按：原文墨污不能辨认】|清明时节雨纷纷[^’]*|(?:侬今葬花|一朝春尽红颜老|尔今死去|城阙辅三秦)[^”]*?(?=”)')


def rank_entries(row):
    # 两字名字占三格；破折号数依底本，含“情不情—贾宝玉”。
    cells = re.findall(r'([^—，。]+—{1,2})([^—，。]+)([，。])', re.sub(r'\s+', '', row))
    if len(cells) != 4 or ''.join(''.join(c) for c in cells) != re.sub(r'\s+', '', row):
        raise ValueError('情榜应每行四项：'+row)
    if any(len(tag)!=4 or len(name) not in (2,3) for tag,name,_ in cells):
        raise ValueError('情榜栏宽异常：'+row)
    return [tag + ('　'.join(name) if len(name)==2 else name) + mark for tag,name,mark in cells]


def book_parts(path):
    parts = paragraphs(path)
    if Path(path).stem.startswith('appendix'):
        return [re.sub(r'\s*\n\s*','',p) for p in parts]
    result = []
    comments = False
    for p in parts:
        if Path(path).stem == 'ch108':
            if p.startswith('另有诸人考语'):
                comments = True
            if p.startswith('宝玉尚未尽读'):
                comments = False
            if comments and '——' in p:
                name, rest = p.split('——', 1)
                name = ''.join(name.split())
                if len(name) == 2:
                    p = '　'.join(name) + '——' + rest
        if result and p[0] in '，。；、！？':
            result[-1] += p
        else:
            result.append(p)
    return result + notes_for(path)


def verse_indices(paras):
    found = set()
    if '诗云：' in paras:
        i = paras.index('诗云：') + 1
        while i < len(paras) and not re.match(r'(话|却|且)\s*说',paras[i]):
            if not paras[i].startswith('【'):
                found.add(i)
            i += 1
    end = None
    for i,p in enumerate(paras):
        if p in ('满庭芳','青玉案'):
            end = '悠梦何必醒。' if p=='满庭芳' else '独吹碧玉箫。'
        if p.startswith('维干戈寥落'):
            end='尚飨！'
        if end or COUPLET.fullmatch(p) or re.fullmatch(r'其[一二三四五](?: .+)?|诗[一二]',p) or re.match(r'^(春懒倚湖风|坡秀水如蓝|杂英覆柳渚|喧鸟满芳甸|春色倍宜人|淑气愈增暖|林花添新红|径草开春灿|诗家雅趣兴|清景晴光转|绿柳黄未匀|碧波翠堪染|船前立蜻蜓|波中照深浅|香风若醇酒|佳苑脱尘纤|心事近日成|妙姻人俱欢)[，。]$',p):
            if not p.startswith('【'):
                found.add(i)
        if end and end in p:
            end=None
    if end:
        raise ValueError('诗词边界缺失：'+end)
    return found
