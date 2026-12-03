import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

from core.contracts import ROOT
from scripts import light_runtime as runtime


class LightRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    def package(self, content=b'engine'):
        archive = self.root / 'archive.tar.xz'
        with tarfile.open(archive, 'w:xz') as stream:
            entry = tarfile.TarInfo('bin/xetex')
            entry.size = len(content)
            stream.addfile(entry, io.BytesIO(content))
        return archive, {'name': 'xetex', 'revision': '1', 'member': 'bin/xetex',
                         'target': 'tex/bin/xelatex', 'urls': ['https://example.com/engine.tar.xz']}

    def test_bundled_support_has_required_format_sources_and_cmap(self):
        lock = json.loads((ROOT / 'runtime/tex.lock.json').read_text())
        runtime.unpack_support(ROOT / 'runtime' / lock['support']['archive'],
                               self.root, lock['support']['unpacked_bytes'])
        self.assertTrue((self.root / 'format-sources/texmf-dist/tex/latex/tex-ini-files/xelatex.ini').is_file())
        self.assertTrue((self.root / 'tex' / runtime.CMAP).is_file())
        self.assertFalse((self.root / 'support-inventory.json').exists())

    def test_selected_engine_is_extracted(self):
        archive, package = self.package()
        runtime.unpack_engine(archive, [package], self.root / 'stage')
        self.assertEqual((self.root / 'stage/tex/bin/xelatex').read_bytes(), b'engine')

    def test_cached_package_is_reused_without_network(self):
        archive, package = self.package()
        target = self.root / 'xetex-1.tar.xz'
        archive.rename(target)
        with patch.object(runtime.urllib.request, 'build_opener', side_effect=AssertionError('network used')):
            self.assertEqual(runtime.download(package, self.root, offline=True), target)

    def test_missing_offline_package_is_reported(self):
        _, package = self.package()
        with self.assertRaisesRegex(ValueError, '缺少离线引擎包'):
            runtime.download(package, self.root, offline=True)

    def test_failed_mirror_uses_next_source(self):
        archive, package = self.package()
        package['urls'].append('https://example.com/second.tar.xz')
        opener = Mock()
        opener.open.side_effect = [OSError('connection lost'), io.BytesIO(archive.read_bytes())]
        with patch.object(runtime.urllib.request, 'build_opener', return_value=opener):
            target = runtime.download(package, self.root)
        with tarfile.open(target, 'r:xz') as stream:
            self.assertTrue(stream.getmember('bin/xetex').isfile())
        self.assertEqual(opener.open.call_count, 2)

    def test_failed_download_leaves_no_partial_cache(self):
        _, package = self.package()
        opener = Mock()
        opener.open.side_effect = OSError('connection lost')
        with patch.object(runtime.urllib.request, 'build_opener', return_value=opener):
            with self.assertRaisesRegex(ValueError, '下载失败'):
                runtime.download(package, self.root)
        self.assertFalse((self.root / 'xetex-1.tar.xz').exists())
        self.assertEqual(list(self.root.glob('.download-*')), [])

    def test_insecure_url_and_redirect_are_rejected(self):
        _, package = self.package()
        package['urls'] = ['http://example.com/engine']
        with self.assertRaisesRegex(ValueError, 'HTTPS'):
            runtime.download(package, self.root)
        with self.assertRaises(ValueError):
            runtime.HTTPSOnlyRedirect().redirect_request(None, None, 302, '', {}, 'http://example.com/')


if __name__ == '__main__':
    unittest.main()
