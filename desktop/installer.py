"""Windows-Installer bauen (seit 1.27.6): dist/DJ Office Studio → DJ-Office-Studio-<Version>-Windows-Setup.exe

    python desktop/installer.py <Ausgabeordner>

Braucht Inno Setup 6 (ISCC.exe im PATH oder am üblichen Ort) und Pillow (Symbol aus rechnungen/icon.png)."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
QUELLE = Path(os.environ.get("DJOS_BUILD_DIR") or ROOT) / "dist" / "DJ Office Studio"   # wie desktop/build.py


def iscc():
    for kandidat in (shutil.which("ISCC"), shutil.which("iscc"),
                     os.path.expandvars(r"%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"),
                     os.path.expandvars(r"%ProgramFiles%\Inno Setup 6\ISCC.exe"),
                     os.path.expandvars(r"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe")):
        if kandidat and Path(kandidat).is_file():
            return kandidat
    sys.exit("Inno Setup 6 (ISCC.exe) nicht gefunden")


def main():
    ausgabe = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = re.search(r'^version:\s*"([^"]+)"', (ROOT / "rechnungen" / "config.yaml").read_text(encoding="utf-8"), re.M).group(1)
    if not (QUELLE / "DJ Office Studio.exe").is_file():
        sys.exit(f"Erst bauen: {QUELLE} fehlt")
    icon = QUELLE.parent.parent / "build" / "installer.ico"
    icon.parent.mkdir(exist_ok=True)
    Image.open(ROOT / "rechnungen" / "icon.png").save(icon, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    subprocess.run([iscc(), f"/DVersion={version}", f"/DQuelle={QUELLE}", f"/DIcon={icon}", f"/O{ausgabe}",
                    str(ROOT / "desktop" / "installer.iss")], check=True)
    print(ausgabe / f"DJ-Office-Studio-{version}-Windows-Setup.exe")


if __name__ == "__main__":
    main()
