"""Install the small TeX runtime used by the local editor."""

import argparse
from contextlib import nullcontext
import http.client
import json
import os
from pathlib import Path
import shutil
import ssl
import tarfile
import tempfile
import urllib.error
import urllib.request

import certifi

from core.contracts import ROOT, json_bytes
from core.fonts import FONT_FILES, FONT_LICENSES
from core.managed_runtime import RUNTIME_ROOT, compiler_manifest, verify_runtime
from core.runtime_install import install_release
from core.runtime_manifest import safe_relative, unpack_support
from core.tex_pipeline import compile_tex, generate_format_at, tex_config
from platform_adapters.contracts import PlatformUnavailable
from platform_adapters.detect import get_adapter


MAX_DOWNLOAD = 64 * 1024**2
CMAP = 'texmf-dist/fonts/cmap/adobemapping/mapping-resources-pdf/pdf2unicode/Adobe-GB1-UCS2'


class HTTPSOnlyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith('https://'):
            raise ValueError('下载地址必须使用 HTTPS。')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(package, cache, offline=False):
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / (package['name'] + '-' + package['revision'] + '.tar.xz')
    if target.is_file():
        return target
    if offline:
        raise ValueError('缺少离线引擎包：' + package['name'] + '，请先联网启动一次。')
    print('下载排版引擎：' + package['name'], flush=True)
    opener = urllib.request.build_opener(HTTPSOnlyRedirect,
        urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where())))
    with tempfile.TemporaryDirectory(prefix='.download-', dir=cache) as temporary:
        partial = Path(temporary) / 'archive.tar.xz'
        for url in package['urls']:
            if not url.startswith('https://'):
                raise ValueError('下载地址必须使用 HTTPS。')
            try:
                with opener.open(url, timeout=30) as response, partial.open('wb') as output:
                    received = 0
                    while chunk := response.read(64 * 1024):
                        received += len(chunk)
                        if received > MAX_DOWNLOAD:
                            raise ValueError('引擎下载文件过大。')
                        output.write(chunk)
                with tarfile.open(partial, 'r:xz') as archive:
                    archive.getmembers()
                os.replace(partial, target)
                return target
            except (OSError, http.client.HTTPException, urllib.error.URLError, tarfile.TarError):
                print('下载源不可用，尝试下一个地址。', flush=True)
    raise ValueError('引擎下载失败，请检查网络后重新启动。')


def unpack_engine(archive, files, stage):
    with tarfile.open(archive, 'r:xz') as stream:
        for item in files:
            member = stream.getmember(item['member'])
            if not member.isfile():
                raise ValueError('引擎包中的可执行文件不正确。')
            target = stage / safe_relative(item['target'])
            target.parent.mkdir(parents=True, exist_ok=True)
            with stream.extractfile(member) as source, target.open('xb') as output:
                shutil.copyfileobj(source, output)
            if os.name != 'nt':
                target.chmod(0o755)


def prepare_support(stage, support):
    unpack_support(ROOT / 'runtime' / support['archive'], stage, support['unpacked_bytes'])
    tex = stage / 'tex'
    for source in (stage / 'format-sources').rglob('*'):
        if source.is_file():
            target = tex / source.relative_to(stage / 'format-sources')
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                shutil.copyfile(source, target)
    for name in ('formats', 'web2c', 'fonts', 'empty', 'cmaps'):
        (tex / name).mkdir(exist_ok=True)
    for name in (*FONT_FILES, *FONT_LICENSES):
        shutil.copyfile(ROOT / 'assets/fonts' / name, tex / 'fonts' / name)
    (tex / 'web2c/texmf.cnf').write_text(tex_config(tex), encoding='utf-8')
    (tex / 'texmf-dist/dvipdfmx').mkdir(exist_ok=True)
    (tex / 'texmf-dist/dvipdfmx/dvipdfmx.cfg').write_text(
        '%% No external conversion.\nV 7\np a4\nI -2\n', encoding='utf-8')
    shutil.copyfile(tex / CMAP, tex / 'cmaps/Adobe-GB1-UCS2')


def finish_setup(stage, version, adapter, *, no_sandbox=False):
    (stage / 'runtime.json').write_bytes(json_bytes(
        {'schema': 1, 'platform': adapter.KEY, 'version': version}))
    manifest = compiler_manifest(stage) | {'no_sandbox': no_sandbox}
    with tempfile.TemporaryDirectory(prefix='.format-', dir=stage.parent) as temporary:
        job = Path(temporary).resolve()
        scope = adapter.compilation(manifest, job) if adapter.KEY == 'windows-x64' else nullcontext(manifest)
        with scope as prepared:
            result = generate_format_at(job, prepared['tex_root'], prepared['engine'],
                                        fonts_root=prepared['fonts_root'], adapter=adapter)
            if result['returncode'] != 0 or not (job / 'xelatex.fmt').is_file():
                raise ValueError('排版引擎初始化失败，请重新运行启动脚本。')
            shutil.copyfile(job / 'xelatex.fmt', stage / 'tex/formats/xelatex.fmt')
    with tempfile.TemporaryDirectory(prefix='.pdf-', dir=stage.parent) as temporary:
        result = compile_tex(
            r'\documentclass{article}\begin{document}Jianmo\end{document}',
            Path(temporary).resolve(), manifest, adapter=adapter)
        if not result['ok']:
            raise ValueError('排版引擎无法生成 PDF，请重新运行启动脚本。')
    shutil.rmtree(stage / 'format-sources')
    print('排版引擎已准备好。', flush=True)


def install(prefix, cache, offline=False):
    adapter = get_adapter()
    if adapter.KEY != 'darwin-arm64':
        raise PlatformUnavailable('Windows 请使用 scripts/bootstrap.py 启动。')
    lock = json.loads((ROOT / 'runtime/tex.lock.json').read_text(encoding='utf-8'))

    def build(stage):
        prepare_support(stage, lock['support'])
        for package in lock['engines']:
            unpack_engine(download(package, cache, offline), [package], stage)
        finish_setup(stage, lock['version'], adapter)

    return install_release(prefix, lock['version'], adapter.KEY, adapter, build, verify_runtime)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', type=Path, default=RUNTIME_ROOT / 'darwin-arm64')
    parser.add_argument('--cache-dir', type=Path, default=RUNTIME_ROOT / 'engine-cache')
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    try:
        install(args.prefix, args.cache_dir, args.offline)
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        parser.exit(1, '运行环境安装失败：' + str(error) + '\n')


if __name__ == '__main__':
    main()
