"""蓝皮版高风险回归：防止正文重复、批语错位和日期前置。"""
from pathlib import Path
import unittest
from tools.edition import paragraphs, publication_date
from tools.verify_protected import check

ROOT = Path(__file__).resolve().parents[1]


class EditionTest(unittest.TestCase):
    def test_dates(self):
        self.assertIsNone(publication_date('V0.5-rc1'))
        self.assertEqual(publication_date('V0.5.20261218'), '2026-12-18')
        for bad in ('V0.5.20260230', 'v261208.04', 'V0.5.2026121'):
            with self.assertRaises(ValueError):
                publication_date(bad)

    def test_critical_changes(self):
        for n, old, new in [(102, '负君诺','负君渃'), (108,'情妒','情顺'),
                            (108,'涵养风度超群','学养风度超乎群'), (91,'【回前批','【回前批：错】\n\n【回前批'),
                            (106,'孤卧平林霜欺醒','孤卧平林霜欺醒，孤卧平林霜欺醒')]:
            with self.subTest(n=n, old=old):
                a, b = [(ROOT / d / f'ch{n:03}.md').read_text('utf8') for d in ('source','polished')]
                self.assertIn(old,b)
                self.assertTrue(check(n,a,b.replace(old,new))[1])

    def test_no_broken_prose_paragraph(self):
        for n in range(81, 109):
            with self.subTest(chapter=n):
                for part in paragraphs(ROOT / 'polished' / f'ch{n:03}.md'):
                    self.assertNotRegex(part, r'^[，。、；：？！）】》]')

    def test_multiline_comment(self):
        for n in range(91,95):
            parts = paragraphs(ROOT / 'polished' / f'ch{n:03}.md')
            self.assertTrue(parts[1].startswith('【回前批') and parts[1].endswith('】'))
            self.assertTrue(parts[2].startswith('诗云：'))
