"""独立于历史数据，生成可比口径的校记清理副本及基线。"""
from pathlib import Path
import re, json, statistics, subprocess, sys
from corpus import reference_units, clean_reference, NUMERIC_NOTE
from verify_protected import body, NOTE

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.work/v05/rc2'
NUMBER = NUMERIC_NOTE
clean = clean_reference


def comparable(folder):
    for f in sorted((ROOT / folder).glob('ch*.md')):
        text = body(f.read_text('utf8')).partition('\n')[2]
        yield re.sub(r'\s', '', NOTE.sub('', text))


def stats(texts):
    total = sum(map(len, texts))
    sizes = [len(x) for t in texts for x in re.split('[。！？；]',t) if len(x)>2]
    def rate(pattern):
        return 10000 * sum(len(re.findall(pattern,t)) for t in texts)/total
    return [f'{total:,}', *(f'{rate(p):.2f}' for p in ('便','一面','一面[^，。]{1,12}，[^，。]{0,10}一面','被')), f'{statistics.mean(sizes):.2f}']


def main():
    raw = sorted((ROOT/'corpus').glob('h*.txt'))
    assert [int(p.stem[1:]) for p in raw] == [n for n in range(1,81) if n!=18]
    target = OUT/'clean'; target.mkdir(parents=True, exist_ok=True)
    historical, revised = [], []
    for p in raw:
        title, _, text = p.read_text('utf8').partition('\n')
        fixed = clean(text)
        (target/p.name).write_text(title+'\n'+fixed,encoding='utf8')
        historical.append(re.sub(r'\s','',text)); revised.append(re.sub(r'\s','',fixed))
    original = '\n'.join(p.read_text('utf8').partition('\n')[2] for p in raw)
    primary = list(reference_units(ROOT/'corpus'))
    marks = re.findall(NUMBER,original)
    residue = re.findall('^'+NUMBER+'.*$',original,re.M)
    data = OUT/'clean-data'; data.mkdir(exist_ok=True)
    for tool, dest in [('build_baseline',data/'baseline.json'), ('build_style_model',data)]:
        subprocess.run([sys.executable,'-X','utf8',str(ROOT/'tools'/(tool+'.py')),str(target),str(dest)],check=True,stdout=subprocess.DEVNULL)
    report = ['# 前八十回复核 · V0.5-rc3','',
              f'原有 79 个文件（十七、十八合回）。正文匹配到 {len(marks)} 个数字校记号，其中 {len(residue)} 个位于行首。另有非数字方括内容，曲名等保留。',
              '校正试算去掉数字校记号及数字校记引出的整行；旧档不改。按项目取样约定，排除第64、67回，主样本共78回、77个文件。这一约定不作为作者归属鉴定。', '',
              '| 样本 | 字符 | 便/万 | 一面/万 | 一面配对/万 | 被/万 | 平均句长 |', '|---|---:|---:|---:|---:|---:|---:|']
    for label,texts in [('原基线',historical),('清理后·含64及67',revised),('主基线·去64及67',primary),('蓝皮',list(comparable('source'))),('润色',list(comparable('polished')))]:
        report.append('| '+' | '.join([label]+stats(texts))+' |')
    report += ['', '各组均去标题与空白、保留标点及诗词；蓝皮与精修另排除括注。句长按句号、问号、感叹号、分号切分，排除不满三字的片段。配对沿用模型正则，仅为结构近似。',
               '旧报告按词面统计“一面”，不能用作两个动作同时发生的计数；旧稿与基线对标题、换行和批语的处理也不同。后续对照优先用上表，勿跨口径比较。',
               '复现：python tools/recheck_style.py。排除64、67回的主模型副本保存在 .work/v05/rc2/clean-data。']
    (ROOT/'docs/V0.5基线复核.md').write_text('\n'.join(report)+'\n',encoding='utf8')
    print('\n'.join(report[:10]))
    print([t[:32] for t in residue[:8]])


if __name__ == '__main__':
    main()
