"""用 MuPDF 重排本地 EPUB。检查正文、版面边界与情榜断行，不能替代真机验收。"""
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import pymupdf

from edition import publication_date


SAMPLES = ((320, 568, 16), (375, 667, 20), (600, 800, 16), (1024, 768, 18))


def compact(text):
    return ''.join(text.split())


def check(epub, archive, width, height, size):
    epub.layout(width=width, height=height, fontsize=size)
    toc = epub.get_toc()[-30:]
    names = [f'ch{n:03}' for n in range(81, 109)] + ['appendix', 'appendix2']
    assert len(toc) == len(names)
    for name, entry in zip(names, toc):
        body = ET.fromstring(archive.read(f'OEBPS/{name}.xhtml')).find('{*}body')
        # 按章节取页，避免把 linear="no" 的卷末导航并入附录二。
        chapter, offset = epub.location_from_page_number(entry[2] - 1)
        assert offset == 0, (name, offset)
        lines = []
        for n in range(epub.chapter_page_count(chapter)):
            page = epub.load_page((chapter, n))
            lines.extend(page.get_text().splitlines())
            for x0, y0, x1, y1, *_ in page.get_text('blocks'):
                assert x0 >= -1 and y0 >= -1 and x1 <= width + 1 and y1 <= height + 1, (
                    name, n + 1, width, height, size, x0, y0, x1, y1)
        assert compact(''.join(lines)) == compact(''.join(body.itertext())), (name, width, height, size)
        if name == 'ch108':
            cells = [el.text for el in body.iter() if el.get('class') == 'qb-cell']
            assert len(cells) == 108
            rendered = '\n'.join(compact(line) for line in lines)
            for cell in cells:
                assert compact(cell) in rendered, (cell, width, height, size)
            assert '——妙　玉' in '\n'.join(lines) and '妙　玉——' in '\n'.join(lines)
    print(f'{width}×{height} / {size} pt，{len(epub)} 页，30 单元回读、文本块边界和情榜通过')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    version = parser.parse_args().version
    publication_date(version)
    path = Path(__file__).resolve().parents[1] / 'dist' / f'guiyou-28-polished-{version}.epub'
    with ZipFile(path) as archive, pymupdf.open(path) as epub:
        for sample in SAMPLES:
            check(epub, archive, *sample)
