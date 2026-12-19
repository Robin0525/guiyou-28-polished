from pathlib import Path
import re,zipfile,xml.etree.ElementTree as ET
import pymupdf as fitz

def verify_rank(doc,epub):
    x=ET.fromstring(epub.read('OEBPS/ch108.xhtml'))
    rows=x.findall('.//{*}p[@class="qb-list"]')
    assert len(rows)==27
    coords=[]
    for j in range(doc.get_toc()[27][2]-1,doc.get_toc()[28][2]-1):
        page=doc[j]
        coords.extend((c['c'],j+1,*c['origin']) for b in page.get_text('rawdict')['blocks'] for l in b.get('lines',[]) for s in l['spans'] for c in s['chars'] if not c['c'].isspace())
    text=''.join(c[0] for c in coords)
    def locate(value):
        t=''.join(value.split());i=text.index(t);return coords[i:i+len(t)]
    cols=[];count=0
    for row in rows:
        cells=row.findall('{*}span[@class="qb-cell"]');assert len(cells)==4
        chars=locate(''.join(row.itertext()))
        assert len({(a[1],round(a[3],1)) for a in chars})==1,chars
        cols.append(tuple(round(locate(c.text)[0][2],1) for c in cells))
        for c in cells:
            assert len(c.text)==8
            if '　' in c.text:
                count+=1;v=locate(c.text);assert abs(v[-2][2]-v[-3][2]-18)<.15,c.text
    assert len(set(cols))==1,cols
    entries=[e.text for e in x.findall('.//{*}p') if e.text and re.match('^.{2,3}——',e.text) and e.get('class')!='qb-list']
    assert len(entries)==18,entries
    short=0
    for entry in entries:
        v=locate(entry[:9]);name=entry.split('——')[0];assert len(name)==3,name
        if '　' in name:
            short+=1;assert abs(v[0][3]-v[1][3])<.1 and abs(v[1][2]-v[0][2]-21)<.2, v[:2]
    assert (count,short)==(65,5)
    print('情榜与考语坐标通过',count,short,cols[0])

if __name__=='__main__':
    f=Path('dist/guiyou-28-polished-V0.5-rc3.pdf')
    with fitz.open(f) as doc,zipfile.ZipFile(f.with_suffix('.epub')) as z:verify_rank(doc,z)
