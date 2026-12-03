import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from core.contracts import ROOT


class StartupScriptTests(unittest.TestCase):
    def run_script(self, code):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'scripts').mkdir()
            shutil.copyfile(ROOT / 'scripts/start-local.sh', root / 'scripts/start-local.sh')
            python = root / 'python'
            python.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$TEST_LOG"\nexit ' + str(code) + '\n')
            python.chmod(0o755)
            log = root / 'calls'
            result = subprocess.run(['/bin/sh', str(root / 'scripts/start-local.sh'),
                                     '--offline', '--port', '8791'],
                env=os.environ | {'PYTHON': str(python), 'TEST_LOG': str(log)}, capture_output=True)
            self.assertEqual(log.read_text().splitlines(),
                             ['scripts/bootstrap.py', '--offline', '--port', '8791'])
            return result

    def test_bootstrap_failure_is_propagated(self):
        self.assertEqual(self.run_script(42).returncode, 42)

    def test_bootstrap_success_is_propagated(self):
        self.assertEqual(self.run_script(0).returncode, 0)


if __name__ == '__main__':
    unittest.main()
