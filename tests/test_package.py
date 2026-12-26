import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
pytestmark = pytest.mark.skipif(not shutil.which("dpkg-deb"), reason="no dpkg-deb")


def sh(*cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw).stdout


@pytest.fixture(scope="module")
def package(tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    sh("sh", str(ROOT / "scripts" / "build_deb.sh"), str(out))
    (deb,) = out.glob("chutki_*_all.deb")
    root = out / "root"
    sh("dpkg-deb", "-x", str(deb), str(root))
    return deb, root


def test_declares_what_it_needs(package):
    depends = sh("dpkg-deb", "-f", str(package[0]), "Depends")
    for name in ("python3 (>= 3.12)", "python3-gi", "python3-numpy",
                 "gir1.2-adw-1 (>= 1.4)", "pulseaudio-utils"):
        assert name in depends


def test_installs_command_menu_entry_and_icon(package):
    root = package[1]
    command = root / "usr/bin/chutki"
    assert command.stat().st_mode & 0o777 == 0o755
    assert "/usr/lib/chutki/run.py" in command.read_text()
    assert "Exec=chutki\n" in (root / "usr/share/applications/io.github.chutki.desktop").read_text()
    assert (root / "usr/share/icons/hicolor/scalable/apps/io.github.chutki.svg").exists()


def test_installed_code_imports_on_its_own(package):
    lib = package[1] / "usr/lib/chutki"
    assert not list(lib.rglob("__pycache__"))
    sh(sys.executable, "-c",
       f"import sys; sys.path.insert(0, {str(lib)!r}); import chutki.ui; "
       f"assert chutki.ui.__file__.startswith({str(lib)!r})", cwd="/")


def test_ships_the_licence(package):
    text = (package[1] / "usr/share/doc/chutki/copyright").read_text()
    assert "MIT License" in text
