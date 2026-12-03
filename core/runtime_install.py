"""Install versioned runtimes and activate them after successful setup."""

import json
import os
from pathlib import Path
import tempfile

from core.runtime_manifest import plain_path, safe_relative


replace = os.replace


def current_release(prefix, platform):
    prefix = plain_path(prefix)
    pointer = plain_path(prefix / 'current.json')
    data = json.loads(pointer.read_text(encoding='utf-8'))
    if data.get('schema') != 1 or data.get('platform') != platform:
        raise ValueError('运行环境与当前系统不匹配。')
    relative = safe_relative(data['release'])
    if len(relative.parts) != 2 or relative.parts[0] != 'releases':
        raise ValueError('运行环境目录不正确。')
    root = plain_path(prefix / relative)
    if not root.is_dir():
        raise ValueError('运行环境尚未安装，请先运行启动脚本。')
    return root


def install_release(prefix, version, platform, adapter, build, verify):
    name = safe_relative(version)
    if len(name.parts) != 1:
        raise ValueError('运行环境版本必须是目录名。')
    prefix = plain_path(prefix)
    if prefix == Path(prefix.anchor):
        raise ValueError('不能安装到磁盘根目录。')
    adapter.private_directory(prefix)
    with adapter.acquire_lock(prefix, '.install.lock'):
        releases = plain_path(prefix / 'releases')
        adapter.private_directory(releases)
        destination = plain_path(releases / name)
        current = plain_path(prefix / 'current.json')
        if current.exists():
            current_release(prefix, platform)
        if destination.exists():
            verify(destination)
        else:
            with tempfile.TemporaryDirectory(prefix='.setup-', dir=prefix) as temporary:
                stage = Path(temporary) / 'runtime'
                adapter.private_directory(stage, exist_ok=False)
                build(stage)
                verify(stage)
                replace(stage, destination)
        with tempfile.TemporaryDirectory(prefix='.activate-', dir=prefix) as temporary:
            pointer = Path(temporary) / 'current.json'
            payload = {'schema': 1, 'platform': platform, 'release': 'releases/' + version}
            pointer.write_text(json.dumps(payload) + '\n', encoding='utf-8')
            adapter.private_file(pointer)
            replace(pointer, current)
        return destination
