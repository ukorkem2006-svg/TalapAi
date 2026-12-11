"""Іске қосу көмекшісі: Flask-ты автоматты табады және бос портты таңдайды.

Flask іздеу тәртібі: 1) жүйеде орнатылған; 2) vendor/ папкасындағы дайын көшірме
(интернетсіз, Python 3.10+); 3) жеке .venv жасап, интернеттен орнату.
"""
import importlib
import os
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor"
VENV = ROOT / ".venv"
PACKAGES = ("flask", "werkzeug", "jinja2", "markupsafe", "itsdangerous", "click", "blinker")

HELP = (
    "Flask орнату мүмкін болмады. Тексеріңіз:\n"
    "  1) интернет қосулы ма;\n"
    "  2) Python 3.10 немесе жаңасы орнатылған ба (ұсыныс: 3.12, https://www.python.org/downloads/);\n"
    "  3) macOS-та python.org нұсқасы үшін '/Applications/Python 3.x/Install Certificates.command'\n"
    "     файлын бір рет іске қосыңыз.\n"
    "Қолмен орнату: python3 -m venv .venv && .venv/bin/pip install Flask && .venv/bin/python run_dev.py"
)


def _flask_works() -> bool:
    try:
        import flask  # noqa: F401
        return True
    except Exception:
        return False


def _forget_modules() -> None:
    for name in list(sys.modules):
        if name.split(".")[0] in PACKAGES:
            del sys.modules[name]


def ensure_flask() -> None:
    """Flask импортталатынына көз жеткізеді (қажет болса, өзі дайындайды)."""
    if _flask_works():
        return
    _forget_modules()
    if sys.version_info >= (3, 10) and VENDOR.is_dir():
        sys.path.insert(0, str(VENDOR))
        if _flask_works():
            return
        sys.path.remove(str(VENDOR))
        _forget_modules()
    if _in_virtualenv() and _pip_install_here():
        return
    _relaunch_in_venv()


def _in_virtualenv() -> bool:
    """Қазір виртуал орта (мысалы, PyCharm-ның .venv) ішінде жұмыс істеп тұр ма."""
    return sys.prefix != getattr(sys, "base_prefix", sys.prefix)


def _pip_install_here() -> bool:
    """Flask-ты ағымдағы виртуал ортаға орнатады (Python 3.9 + PyCharm жағдайы)."""
    print("Flask табылмады. Ағымдағы ортаға орнатылады (интернет керек)...")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-q", "Flask>=3.0"]
        )
    except (subprocess.CalledProcessError, OSError):
        return False
    importlib.invalidate_caches()
    _forget_modules()
    return _flask_works()


def _relaunch_in_venv() -> None:
    if Path(sys.prefix).resolve() == VENV.resolve():
        raise SystemExit(HELP)
    bin_dir = VENV / ("Scripts" if os.name == "nt" else "bin")
    python = bin_dir / ("python.exe" if os.name == "nt" else "python")
    print("Flask табылмады. Жеке орта (.venv) жасалып, Flask орнатылады (интернет керек)...")
    try:
        if not python.exists():
            subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
        subprocess.check_call(
            [str(python), "-m", "pip", "install", "--disable-pip-version-check", "-q", "Flask>=3.0"]
        )
    except (subprocess.CalledProcessError, OSError):
        raise SystemExit(HELP) from None
    raise SystemExit(subprocess.call([str(python), os.path.abspath(sys.argv[0])] + sys.argv[1:]))


def find_free_port(start: int = 5050, tries: int = 50) -> int:
    """Бос портты табады (macOS-та 5000 порты AirPlay-ге бос емес, сондықтан 5050-ден бастаймыз)."""
    for port in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise SystemExit(f"{start}–{start + tries - 1} аралығында бос порт табылмады.")
