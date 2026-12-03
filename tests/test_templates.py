import copy
import unittest

from backend.backup import export_backup, import_backup
from core.contracts import RESUME_SCHEMA, build_case, cases, validate_resume
from core.render import RenderError, render_entry_heading, render_resume
from core.style import STYLE_CONFIG


class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.document, self.assets = build_case(next(case for case in cases() if case['id'] == 'avatar'))

    def test_catalog_and_schema_offer_exactly_four_templates(self):
        templates = STYLE_CONFIG['templates']
        self.assertEqual(len(templates), 4)
        self.assertEqual(len({item['id'] for item in templates}), 4)
        schema = RESUME_SCHEMA['properties']['template']['properties']
        self.assertEqual(schema['id']['enum'], [item['id'] for item in templates])
        self.assertTrue(all(item['version'] == schema['version']['const'] for item in templates))

    def test_all_templates_preserve_content_avatar_styles_and_backup(self):
        for template in STYLE_CONFIG['templates']:
            with self.subTest(template=template['id']):
                self.document['template'] = {'id': template['id'], 'version': template['version']}
                original = copy.deepcopy(self.document)
                source, avatar = render_resume(self.document, self.assets)
                self.assertTrue(avatar.startswith(b'\x89PNG'))
                self.assertIn(r'\includegraphics[width=24mm,height=32mm,keepaspectratio]{avatar.png}', source)
                self.assertIn(self.document['basics']['name'], source)
                titles = [section['title'] for section in self.document['sections'] if section['visible']]
                positions = [source.index(title) for title in titles]
                self.assertEqual(positions, sorted(positions))
                self.assertEqual(source.count('color push'), source.count('color pop'))
                self.assertEqual(self.document, original)
                self.assertEqual(import_backup(export_backup(self.document, self.assets)), (original, self.assets))

    def test_unknown_templates_and_versions_are_rejected(self):
        for value in ({'id': '../template', 'version': '0.1.0'},
                      {'id': 'academic-cv', 'version': '2.0.0'}):
            self.document['template'] = value
            self.assertTrue(validate_resume(self.document))
            with self.assertRaises(RenderError):
                render_resume(self.document, self.assets)

    def test_business_has_left_header_and_monochrome_stacked_entries(self):
        self.document['template']['id'] = 'business-single-column'
        source, _ = render_resume(self.document, self.assets)
        self.assertIn(r'\begingroup\raggedright', source)
        self.assertNotIn(r'\begingroup\centering', source)
        self.assertNotIn('color push', source)
        self.assertIn(r'\linewidth-30mm', source)
        heading = render_entry_heading('Institution', 'Researcher', '2026', stacked=True)
        first, rest = heading.split(r'\par}', 1)
        self.assertIn('Institution', first)
        self.assertIn('2026', first)
        self.assertNotIn('Researcher', first)
        self.assertIn('Researcher', rest)
        self.assertIn(r'\href{https://example.com}{Paper}',
                      render_entry_heading('', '', '', 'https://example.com', 'Paper', stacked=True))
        self.assertEqual(render_entry_heading('', '', '', stacked=True), '')

    def test_modern_has_short_header_accent_and_section_markers(self):
        self.document['template']['id'] = 'modern-single-column'
        source, _ = render_resume(self.document, self.assets)
        self.assertIn(r'\rule{36bp}{2bp}', source)
        self.assertIn(r'\rule[-1bp]{2bp}', source)
        self.assertNotIn(r'\hrule', source)
        self.assertIn(r'\begingroup\raggedright', source)

    def test_academic_reserves_space_for_headers_and_numbering_without_mutation(self):
        self.document['template']['id'] = 'academic-cv'
        self.document['basics']['name'] = r'A & B % {Research}'
        self.document['style'] = copy.deepcopy(STYLE_CONFIG['defaults'])
        self.document['style']['margins_px'].update(top=0, bottom=0)
        before = copy.deepcopy(self.document)
        source, _ = render_resume(self.document, self.assets)
        self.assertIn(r'\pagestyle{jianmoacademic}', source)
        self.assertIn(r'\thispagestyle{jianmofirst}', source)
        self.assertIn(r'\selectfont\thepage', source)
        self.assertIn(r'\Needspace{6\baselineskip}', source)
        self.assertIn(r'A \& B \% \{Research\}', source)
        self.assertIn('includeheadfoot', source)
        self.assertIn('bottom=6.000000bp', source)
        self.assertEqual(self.document, before)


if __name__ == '__main__':
    unittest.main()
