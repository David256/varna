"""Helpers to access the documentation shipped with Varna.

Other packages can use :func:`docs_path`, :func:`list_docs` and
:func:`read_doc` to consult the documentation files without knowing where
they are installed.
"""

from __future__ import annotations

import sysconfig
from pathlib import Path
from types import ModuleType

site: ModuleType | None
try:
    import site
except ImportError:  # pragma: no cover
    site = None

_DOC_EXTENSION = '.md'


def docs_path() -> Path:
    """Return the directory containing Varna's documentation.

    The function looks first for the ``docs`` directory in the source
    checkout and then for the documentation installed with the package.

    Returns:
        Path of the documentation directory.

    Raises:
        FileNotFoundError: If the documentation directory cannot be found.
    """
    package_root = Path(__file__).resolve().parent
    project_root = package_root.parent.parent

    candidates: list[Path] = [project_root / 'docs']

    data_path = sysconfig.get_path('data')
    if data_path is not None:
        candidates.append(Path(data_path) / 'share' / 'doc' / 'varna')

    if site is not None:
        candidates.append(Path(site.USER_BASE) / 'share' / 'doc' / 'varna')

    for candidate in candidates:
        if candidate.is_dir():
            return candidate

    raise FileNotFoundError('Varna documentation directory not found')


def list_docs() -> tuple[Path, ...]:
    """Return every Markdown documentation file, sorted by name."""
    return tuple(sorted(docs_path().glob(f'*{_DOC_EXTENSION}')))


def read_doc(name: str) -> str:
    """Read a documentation file by name.

    Args:
        name: Documentation file name, e.g. ``index.md``.

    Returns:
        The documentation file contents.

    Raises:
        FileNotFoundError: If the requested documentation file does not
            exist.
    """
    path = docs_path() / name
    if not path.is_file():
        raise FileNotFoundError(f'documentation file not found: {name}')

    return path.read_text(encoding='utf-8')
