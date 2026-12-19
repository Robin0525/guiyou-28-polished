"""从本地蓝皮 EPUB 独立恢复原注，正文仍用无标号底稿。"""
from pathlib import Path
import sys, re, json
if __package__:
    from .extract_blue_2017 import read_epub
else:
    from extract_blue_2017 import read_epub

NOTES = Path(__file__).resolve().parents[1] / '.work/v05/rc2/blue-notes.json'


def extract(epub):
    items = read_epub(epub)
    starts = [i for i,(c,t) in enumerate(items) if 'bt1-5148-0' in c.split()]
    starts.append(max(i for i,(c,t) in enumerate(items) if t.strip()=='癸酉本石头记前八十回批语摘录'))
    if len(starts)!=29:
        raise ValueError('原书结构变化，停止抽取')
    result = {}
    for n,(a,b) in enumerate(zip(starts,starts[1:]),81):
        refs, notes = [], []
        for i,(c,t) in enumerate(items[a:b]):
            if 'x-7341-0' in c.split():
                m = re.fullmatch(r'\s*\[(\d+)\]\s*(.+)', t, re.S)
                if not m:
                    raise ValueError((n,t[:20]))
                notes.append((m[1], re.sub(r'\s+', ' ', m[2]).strip()))
                continue
            t = re.sub(r'\s','',t)
            for m in re.finditer(r'\[(\d+)\]',t):
                lead = t[:m.start()].rstrip('，。！？；：”’')
                quote = re.split('[，。！？；：“”【】]',lead)[-1][-14:]
                if i < 2:
                    quote = lead
                quote = quote.lstrip('—')
                if not quote:
                    raise ValueError((n,lead))
                refs.append((m[1],('回目·' if i<2 else '')+quote))
        if [x[0] for x in refs]!=[x[0] for x in notes] or len(set(x[0] for x in refs))!=len(refs):
            raise ValueError(f'第{n}回注号错配')
        if refs:
            result[str(n)]=[f'〔{num}〕{quote}　{text}' for (num,quote),(_,text) in zip(refs,notes)]
    if sum(map(len,result.values()))!=37:
        raise ValueError('原注总数变化')
    return result


def notes_for(path):
    if not NOTES.exists():
        raise FileNotFoundError('先运行 python tools/blue_notes.py 蓝皮.epub')
    notes=json.loads(NOTES.read_text('utf8')).get(str(int(Path(path).stem[2:])),[])
    return ['蓝皮本原注', *notes] if notes else []


# 润色后字词有改动，或同回出现多次时，用原注所在句消歧。
NOTE_PHRASES = {
    (82, 1): '“十独吟”', (84, 1): '正是湘云平素所佩的那只',
    (86, 1): '又摸了些别的东西，就逃了', (95, 1): '“嶽神庙”',
    (97, 1): '你端了去罢', (99, 3): '袭人说他叫做银妋的',
    (100, 1): '着重锁枷压的脖子发红，病容发青', (100, 2): '大老爷去了，痛杀人也',
}


def note_links(chapter, notes):
    for note in notes:
        label, phrase = note.split('　', 1)[0].split('〕', 1)
        number = int(label[1:])
        if phrase.startswith('回目·'):
            phrase = phrase[3:]
            if chapter != 106:
                phrase = phrase[len(phrase)//2:]
        yield number, NOTE_PHRASES.get((chapter, number), phrase), label+'〕'


if __name__=='__main__':
    data=extract(sys.argv[1]);NOTES.parent.mkdir(parents=True,exist_ok=True)
    NOTES.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print(len(data), sum(map(len,data.values())))
