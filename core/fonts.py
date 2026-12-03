"""Bundled fonts shared by the editor, renderer and installer."""

from pathlib import Path


FONT_VERSION = 'Noto Sans CJK SC 2.004 / Noto Sans 2.008'
FONT_FILES = (
    'NotoSansCJKsc-Regular.otf', 'NotoSansCJKsc-Bold.otf',
    'NotoSans-Regular.ttf', 'NotoSans-Bold.ttf',
    'NotoSans-Italic.ttf', 'NotoSans-BoldItalic.ttf',
)
FONT_LICENSES = ('LICENSE', 'NotoSans-LICENSE')


def font_media_type(name):
    return 'font/otf' if name.endswith('.otf') else 'font/ttf'


def verify_fonts(root):
    root = Path(root)
    for name in FONT_FILES:
        if not (root / name).is_file():
            raise ValueError('缺少字体文件：' + name + '，请重新安装运行环境。')
    return root


def uses_bundled_fonts(fonts):
    names = tuple(Path(name).stem for name in FONT_FILES)
    return all(any(name.split('+')[-1].lstrip('/').startswith(expected) for expected in names)
               and item['embedded'] and item['unicode_map'] for name, item in fonts.items())
