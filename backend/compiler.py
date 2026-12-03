from pathlib import Path

from backend.domain import AppError
from core.resume_checks import compact, expected_text
from core.tex_pipeline import compile_tex
from core.fonts import uses_bundled_fonts, verify_fonts
from core.managed_runtime import compiler_manifest, verify_runtime
from core.pdf import ensure_unicode_maps, inspect_pdf
from core.render import render_resume, RenderError
from platform_adapters.detect import get_adapter


class Compiler:
    def __init__(self, runtime, adapter=None, *, no_sandbox=False):
        self.adapter = adapter or get_adapter()
        self.adapter.CAPABILITIES.require_compilation()
        if no_sandbox and self.adapter.KEY != 'windows-x64':
            raise ValueError('--no-sandbox 仅支持 Windows x64。')
        runtime_info = verify_runtime(runtime)
        self.root = Path(runtime).resolve()
        self.fonts_root = verify_fonts(self.root / 'tex/fonts')
        self.fingerprint = self.adapter.KEY + ':' + runtime_info['version'] + ':renderer-2'
        self.manifest = compiler_manifest(self.root)
        self.manifest['no_sandbox'] = no_sandbox

    def __call__(self, document, assets, job):
        try:
            source, avatar = render_resume(document, assets)
        except RenderError as error:
            raise AppError(422, 'unsupported_markdown', '内容已保存，但含不支持的 Markdown。请检查 HTML、代码、图片、链接或过深列表。') from error
        result = compile_tex(source, job, self.manifest, avatar, adapter=self.adapter)
        if result['timed_out']:
            raise AppError(422, 'timed_out', '编译超时，已停止任务。保存内容不受影响。')
        if result['memory_exceeded']:
            raise AppError(422, 'memory_limit', '编译超过内存保护阈值，已停止任务。')
        if not result['ok']:
            raise AppError(422, 'compile_failed', 'PDF 编译失败，可能含字体不支持的字符；内容已保存。')
        pdf = job / 'main.pdf'
        ensure_unicode_maps(pdf, self.root / 'tex/cmaps/Adobe-GB1-UCS2')
        checked = inspect_pdf(pdf)
        text = compact(checked['text'])
        if (result['overfull_boxes'] or any(compact(fragment) not in text for fragment in expected_text(document))
                or not uses_bundled_fonts(checked['fonts'])):
            raise AppError(422, 'pdf_validation_failed', 'PDF 内容或版面检查未通过。请缩短过长字段，或调整排版。')
        return pdf.read_bytes(), checked['pages']
