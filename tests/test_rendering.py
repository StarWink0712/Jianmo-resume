import copy
import unittest

from core.render import RenderError, escape_text, render_contact_link, render_markdown, render_resume
from core.resume_checks import expected_text

from core.contracts import build_case, cases


class RenderingTests(unittest.TestCase):
    def test_all_special_characters_are_escaped_once(self):
        self.assertEqual(escape_text('\\&%$#_{}~^'), r'\textbackslash{}\&\%\$\#\_\{\}\textasciitilde{}\textasciicircum{}')

    def test_command_like_text_is_never_executed(self):
        rendered = render_markdown(r'\input{outside} & 100%')
        self.assertNotIn(r'\input{outside}', rendered)
        self.assertIn(r'\textbackslash{}input\{outside\}', rendered)

    def test_supported_inline_and_lists(self):
        source = '**bold** and *italic* [link](https://example.com/a?q=1&b=2)\n\n3. parent\n   - child'
        result = render_markdown(source)
        for expected in (r'\textbf{bold}', r'\textit{italic}', r'\href{https://example.com/a?q=1\&b=2}', r'\begin{enumerate}[start=3]', r'\begin{itemize}'):
            self.assertIn(expected, result)

    def test_unsupported_nodes_and_links_are_rejected(self):
        for source in ('# heading', '> quote', '`code`', '```\ncode\n```', '<b>html</b>',
                       '![image](https://example.com/p.png)', '[bad](javascript:alert(1))',
                       '[bad](file:///tmp/secret)', '<https://example.com>',
                       '- one\n  - two\n    - three'):
            with self.subTest(source=source), self.assertRaises(RenderError):
                render_markdown(source)

    def test_control_characters_rejected(self):
        for value in ('test\x00', '\u202ehidden'):
            with self.assertRaises(RenderError):
                escape_text(value)

    def test_all_catalog_render_expectations(self):
        for case in cases():
            with self.subTest(case=case['id']):
                resume, assets = build_case(case)
                if case['valid'] and not case.get('render_expectation'):
                    self.assertIn(r'\end{document}', render_resume(resume, assets)[0])
                else:
                    with self.assertRaises(RenderError):
                        render_resume(resume, assets)

    def test_hidden_unsafe_markdown_still_rejected(self):
        resume, assets = build_case(next(case for case in cases() if case['id'] == 'unsafe-markdown-draft'))
        resume['sections'][2]['visible'] = False
        with self.assertRaises(RenderError):
            render_resume(resume, assets)

    def test_rendering_does_not_mutate_saved_data(self):
        resume, assets = build_case(cases()[0])
        original = copy.deepcopy(resume)
        render_resume(resume, assets)
        self.assertEqual(resume, original)

    def test_avatar_is_checked_and_normalized(self):
        resume, assets = build_case(next(case for case in cases() if case['id'] == 'avatar'))
        self.assertTrue(render_resume(resume, assets)[1].startswith(b'\x89PNG'))
        assets[next(iter(assets))] += b'corrupt'
        with self.assertRaises(RenderError):
            render_resume(resume, assets)

    def test_header_centering_is_scoped_with_and_without_avatar(self):
        for case_id in ('standard-one-page-target', 'avatar'):
            resume, assets = build_case(next(case for case in cases() if case['id'] == case_id))
            resume['basics'].update(gender='女', age=25)
            source, _ = render_resume(resume, assets)
            header = source.split(r'\par\endgroup')[0]
            self.assertIn(r'\begingroup\centering', header)
            self.assertIn(r'女 \textbar{} 25岁 \textbar{} 示例市', header)
            self.assertNotIn(r'\centering', source.split(r'\par\endgroup')[1])
            if case_id == 'avatar':
                self.assertEqual(source.count(r'{26mm}'), 2)
                self.assertIn(r'{\dimexpr\linewidth-52mm\relax}', source)
                self.assertIn(r'width=24mm,height=32mm,keepaspectratio', source)

    def test_missing_or_cleared_demographics_do_not_print_placeholders(self):
        resume, assets = build_case(next(case for case in cases() if case['id'] == 'blank'))
        resume['basics'].update(gender='', age=None)
        source, _ = render_resume(resume, assets)
        self.assertNotIn('岁', source)
        self.assertNotIn('None', source)
        resume['basics']['age'] = 0
        self.assertIn('0岁', render_resume(resume, assets)[0])
        self.assertIn('0岁', expected_text(resume))
        resume['basics']['age'] = 25.0
        self.assertIn('25岁', render_resume(resume, assets)[0])
        self.assertNotIn('25.0岁', render_resume(resume, assets)[0])

    def test_optional_contact_label_uses_safe_bare_url(self):
        resume, _ = build_case(next(case for case in cases() if case['id'] == 'blank'))
        for label in ('', '  '):
            link = {'id': 'link-test', 'label': label, 'url': 'https://example.com/a_b?q=1&k=2'}
            source = render_contact_link(link)
            self.assertNotIn('Link', source)
            self.assertIn(r'\href{https://example.com/a\_b?q=1\&k=2}', source)
            self.assertIn(r'\allowbreak{}', source)
            resume['basics']['links'] = [link]
            self.assertIn(link['url'], expected_text(resume))
        link['label'] = '作品集'
        self.assertTrue(render_contact_link(link).endswith('{作品集}'))
        self.assertIn('作品集', expected_text(resume))


if __name__ == '__main__':
    unittest.main()
