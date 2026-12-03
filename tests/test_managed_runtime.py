import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.managed_runtime import verify_runtime, compiler_manifest
from platform_adapters.detect import platform_key


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        manifest = {'schema': 1, 'platform': platform_key(), 'version': 'test'}
        (self.root / 'runtime.json').write_text(json.dumps(manifest))
        paths = compiler_manifest(self.root)
        for name in (paths['engine'], paths['driver'], self.root / 'tex/formats/xelatex.fmt',
                     self.root / 'tex/cmaps/Adobe-GB1-UCS2'):
            path = Path(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'test runtime file')

    def test_installed_runtime_does_not_scan_file_contents(self):
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('unneeded scan')):
            self.assertEqual(verify_runtime(self.root)['version'], 'test')

    def test_missing_engine_is_reported(self):
        Path(compiler_manifest(self.root)['engine']).unlink()
        with self.assertRaisesRegex(ValueError, '文件缺失'):
            verify_runtime(self.root)

    def test_wrong_platform_is_reported(self):
        (self.root / 'runtime.json').write_text(json.dumps({'schema': 1, 'platform': 'other'}))
        with self.assertRaisesRegex(ValueError, '系统不匹配'):
            verify_runtime(self.root)


if __name__ == '__main__':
    unittest.main()
