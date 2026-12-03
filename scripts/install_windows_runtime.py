"""Install the local Windows TeX runtime."""

import json

from core.contracts import ROOT
from core.managed_runtime import verify_runtime
from core.runtime_install import install_release
from scripts.light_runtime import download, finish_setup, prepare_support, unpack_engine


def install(prefix, cache, offline=False, *, no_sandbox=False):
    from platform_adapters import windows
    from platform_adapters import windows_native as native

    lock = json.loads((ROOT / 'runtime/locks/windows-x64.json').read_text(encoding='utf-8'))
    support = json.loads((ROOT / 'runtime/tex.lock.json').read_text(encoding='utf-8'))['support']
    version = lock['version'] + ('-local' if no_sandbox else '')

    def build(stage):
        if not no_sandbox:
            with native.app_container(stage='安装前检查'):
                pass
        prepare_support(stage, support)
        for package in lock['packages']:
            unpack_engine(download(package, cache, offline), package['files'], stage)
        finish_setup(stage, version, windows, no_sandbox=no_sandbox)

    return install_release(prefix, version, windows.KEY, windows, build, verify_runtime)
