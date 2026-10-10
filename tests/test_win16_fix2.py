import pathlib
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
W=ROOT/'deployment'/'windows'
class Win16Fix2Tests(unittest.TestCase):
    def test_smoke_http_assembly(self):
        s=(W/'smoke_win16.ps1').read_text()
        self.assertLess(s.index('Add-Type -AssemblyName System.Net.Http'),s.index('[System.Net.Http.HttpClient]::new()'))
        self.assertIn('WIN1.6 SMOKE OK',s)
    def test_python_version(self):
        s=(W/'setup_win16.ps1').read_text()
        self.assertIn('sys.version_info[:2] == (3,13)',s)
        self.assertIn('struct.calcsize("P") == 8',s)
        self.assertIn('Existing .venv is not Python 3.13 x64',s)
    def test_numpy_and_backend(self):
        s=(W/'setup_win16.ps1').read_text()
        self.assertIn('numpy==2.2.6',s)
        self.assertIn('--only-binary=:all:',s)
        self.assertIn('requirements-backend.txt',s)
    def test_launcher_exists(self):
        self.assertTrue((ROOT/'app/windows_portable_launcher.py').is_file())
