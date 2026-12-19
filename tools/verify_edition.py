from pathlib import Path
import pymupdf as fitz
import zipfile
import xml.etree.ElementTree as ET
import re
import sys
from edition import VERSION, book_parts, paragraphs, publication_date
from verify_protected import norm
from PIL import Image
root=Path(__file__).resolve().parents[1]
version=sys.argv[1] if len(sys.argv)>1 else VERSION
f=root/'dist'/f'guiyou-28-polished-{version}.pdf'
pdf=fitz.open(f)
epub=fitz.open(f.with_suffix('.epub'))
z=zipfile.ZipFile(f.with_suffix('.epub'))
toc=pdf.get_toc()
assert len(toc)==30 and version in pdf.metadata['creator']
assert z.testzip() is None
opf=ET.fromstring(z.read('OEBPS/content.opf'))
assert opf.findtext('.//{*}date')==publication_date(version)
assert version in opf.findtext('.//{*}identifier')
manifest={node.get('id'):node.get('href') for node in opf.findall('.//{*}item')}
assert set(manifest.values())|{'content.opf'}=={x[6:] for x in z.namelist() if x.startswith('OEBPS/')}
spine=[manifest[node.get('idref')] for node in opf.findall('.//{*}itemref')]
nav=[a.get('href') for a in ET.fromstring(z.read('OEBPS/nav.xhtml')).findall('.//{*}a')]
ncx=[a.get('src') for a in ET.fromstring(z.read('OEBPS/toc.ncx')).findall('.//{*}content')]
files=sorted((root/'polished').glob('ch*.md'))+sorted((root/'polished').glob('app*.md'))
expected=[p.stem+'.xhtml' for p in files]
for links in (spine,nav,ncx):
 assert all('OEBPS/'+x in z.namelist() for x in links)
 assert list(dict.fromkeys(x for x in links if x in expected))==expected
front=toc[0][2]-1
contents=norm(''.join(page.get_text() for page in pdf[2:front]))
red=[]
problems=[]
for i,p in enumerate(files):
 x=ET.fromstring(z.read('OEBPS/'+expected[i]));t=norm(''.join(x.find('{*}body').itertext()));a=norm(''.join(book_parts(p))).lstrip('#').replace('§','')
 assert a==t,(p,len(a),len(t))
 assert norm(toc[i][1])+str(toc[i][2]-front) in contents, toc[i]
 end=toc[i+1][2]-1 if i<29 else len(pdf)
 b=''
 for j in range(toc[i][2]-1,end):
  page=pdf[j];lines=page.get_text().strip().splitlines()
  assert lines[-1]==str(j+1-front) and norm(lines[-2])==norm(toc[i][1]),(j,lines[-2:])
  b+=norm(''.join(lines[:-2]))
  for block in page.get_text('dict')['blocks']:
   for line in block.get('lines',[]):
    for span in line['spans']:
     if span['color']>>16 > (span['color'] & 255)+20:red.append(span['text'])
 if a!=b:
  k=next((k for k,(u,v) in enumerate(zip(a,b)) if u!=v),min(len(a),len(b)))
  problems.append((p.name,len(a),len(b),a[k:k+14],b[k:k+14]))
assert not problems, problems
from verify_rank import verify_rank
if version not in ('V0.5-rc1', 'V0.5-rc2'):
    verify_rank(pdf, z)
print('EPUB chapters+appendices',len(files),'PDF pages',len(pdf),'EPUB pages',len(epub))
assert len(epub.get_toc()) >= 30
redtext = norm(''.join(red))
notes = [norm(x) for p in files[:28] for x in re.findall('【[^】]*】',p.read_text('utf8'))]
assert redtext == ''.join(notes), 'PDF 朱批与原稿不符'
printed = [norm(''.join(node.itertext())) for fn in expected[:28]
           for node in ET.fromstring(z.read('OEBPS/'+fn)).iter() if node.get('class') in ('crit','ink-note')]
assert sum(x.count('按：原文墨污不能辨认') for x in printed)==3
assert notes == printed, 'EPUB 批语样式与原稿不符'
from blue_notes import NOTES
import json
originals = json.loads(NOTES.read_text('utf8'))
assert len(originals) == 20 and sum(map(len, originals.values())) == 37
for n, name in enumerate(expected[:28], 81):
 chapter = ET.fromstring(z.read('OEBPS/'+name))
 texts = [norm(''.join(el.itertext())) for el in chapter.findall('.//{*}p[@class="original"]')]
 assert texts == list(map(norm, originals.get(str(n), []))), (name, '原注内容、次序或样式有误')
 assert len(chapter.findall('.//{*}h2[@class="original-title"]')) == int(bool(texts)), name
app = ET.fromstring(z.read('OEBPS/appendix.xhtml'))
heads = [norm(''.join(el.itertext())) for el in app.findall('.//{*}h2[@class="sec3"]')]
assert len(heads) == 32 and all(re.fullmatch('第.+回', h) for h in heads), heads
print('原注 20 回 37 条、附录一 32 个分回标题核验通过')
print('批校样式、书签、目录、页码、导航与正文回读通过')
(root/'.work/v05').mkdir(parents=True,exist_ok=True)
img=Image.new('RGB',(4*300,2*436),'#bbb')
for i,page in enumerate([pdf[0],pdf[2],pdf[toc[10][2]-1],pdf[toc[22][2]-1],next(p for p in pdf if '情妒' in p.get_text()),pdf[toc[28][2]-1],pdf[toc[29][2]-1],epub[epub.get_toc()[-3][2]-1]]):
 pix=page.get_pixmap();tile=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);tile.thumbnail((296,432));img.paste(tile,(i%4*300,i//4*436))
img.save(root/'.work/v05'/f'{version}-proof.png')
