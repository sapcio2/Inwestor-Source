from pathlib import Path
import tempfile, unittest
from app.services.debian_package_builder import DebianPackageBuilder
from tests.test_debian_package_builder import DebianPackageBuilderTests
class S7bDebSystemdBackendIntegrationTests(unittest.TestCase):
    def build(self, tmp):
        root = Path(tmp)
        appdir = DebianPackageBuilderTests()._appdir(root)
        return DebianPackageBuilder(
            appdir,
            output_dir=root / "debian",
        ).build_structure()
    def test_unit_and_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=self.build(tmp); root=r.package_root
            unit=(root/'lib/systemd/system/inwestor-backend.service').read_text()
            self.assertIn('User=inwestor',unit); self.assertIn('--lan --port 8000',unit); self.assertIn('WantedBy=multi-user.target',unit)
            post=(root/'DEBIAN/postinst').read_text(); self.assertIn('systemctl enable inwestor-backend.service',post); self.assertIn('systemctl restart inwestor-backend.service',post)
            pre=(root/'DEBIAN/prerm').read_text(); self.assertIn('systemctl stop inwestor-backend.service',pre); self.assertIn('systemctl disable inwestor-backend.service',pre)
            self.assertIn('systemctl daemon-reload',(root/'DEBIAN/postrm').read_text())
if __name__=='__main__': unittest.main()
