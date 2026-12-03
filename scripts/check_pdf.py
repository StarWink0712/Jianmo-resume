"""Compile reference resumes and layout templates with the installed runtime."""

import argparse
import copy
from pathlib import Path
import tempfile

from pypdf import PdfReader

from backend.compiler import Compiler
from backend.examples import EXAMPLES, example_document
from core.contracts import ROOT, build_case, cases, read_json
from core.managed_runtime import default_runtime
from core.pdf import inspect_pdf
from core.resume_checks import compact
from core.style import STYLE_CONFIG


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, help='Keep fictional sample PDFs for visual review.')
    args = parser.parse_args()
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
    compiler = Compiler(default_runtime())

    def check(document, assets, name):
        with tempfile.TemporaryDirectory() as temporary:
            job = Path(temporary).resolve()
            pdf, pages = compiler(document, assets, job)
            assert pdf.startswith(b'%PDF-')
            text = compact(inspect_pdf(job / 'main.pdf')['text'])
            position = 0
            for section in document['sections']:
                if section['visible'] and any(entry['visible'] for entry in section['entries']):
                    position = text.index(compact(section['title']), position) + len(compact(section['title']))
            if name in ('academic-multipage', 'academic-long-name'):
                assert pages > 1
                for number, page in enumerate(PdfReader(job / 'main.pdf').pages, 1):
                    page_text = page.extract_text()
                    assert str(number) in [line.strip() for line in page_text.splitlines()]
                    if number > 1:
                        assert compact(document['basics']['name']) in compact(page_text)
            if args.output_dir:
                (args.output_dir / (name + '.pdf')).write_bytes(pdf)
            print(name + ': ' + str(pages) + ' page(s)')

    for kind in EXAMPLES:
        check(example_document(kind), {}, kind)
    english = read_json((ROOT / 'fixtures/resumes/english.json').read_bytes())
    avatar, assets = build_case(next(case for case in cases() if case['id'] == 'avatar'))
    for template in STYLE_CONFIG['templates']:
        for base, files, name in ((example_document('java'), {}, 'chinese'), (english, {}, 'english'),
                                  (avatar, assets, 'avatar')):
            document = copy.deepcopy(base)
            document['template'] = {'id': template['id'], 'version': template['version']}
            check(document, files, template['id'] + '-' + name)
    academic = copy.deepcopy(english)
    academic['template']['id'] = 'academic-cv'
    publications = academic['sections'][1]
    publications['entries'] = [dict(entry, id=f'publication-{index}-{entry["id"]}')
                               for index in range(4) for entry in publications['entries']]
    check(academic, {}, 'academic-multipage')
    academic['basics']['name'] = '示例' * 40
    check(academic, {}, 'academic-long-name')


if __name__ == '__main__':
    main()
