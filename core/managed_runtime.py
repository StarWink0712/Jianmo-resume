"""Locate the local TeX runtime."""

import json
from pathlib import Path

from platform_adapters.detect import platform_key


RUNTIME_ROOT = Path(__file__).resolve().parents[1] / '.runtime'


def compiler_manifest(root):
    root = Path(root).resolve()
    key = platform_key()
    extension = '.exe' if key == 'windows-x64' else ''
    return {'platform': key, 'runtime_root': str(root), 'tex_root': str(root / 'tex'),
            'engine': str(root / ('tex/bin/xelatex' + extension)),
            'driver': str(root / ('tex/bin/xdvipdfmx' + extension)),
            'fonts_root': str(root / 'tex/fonts'), 'isolated': True}


def verify_runtime(root):
    root = Path(root).resolve()
    manifest = json.loads((root / 'runtime.json').read_text(encoding='utf-8'))
    if manifest.get('schema') != 1 or manifest.get('platform') != platform_key():
        raise ValueError('运行环境与当前系统不匹配，请重新安装。')
    paths = compiler_manifest(root)
    for path in (paths['engine'], paths['driver'], root / 'tex/formats/xelatex.fmt',
                 root / 'tex/cmaps/Adobe-GB1-UCS2'):
        if not Path(path).is_file():
            raise ValueError('运行环境文件缺失，请重新安装。')
    return manifest


def default_runtime(*, no_sandbox=False):
    from core.runtime_install import current_release
    key = platform_key()
    directory = 'windows-local' if no_sandbox else key
    return current_release(RUNTIME_ROOT / directory, key)
