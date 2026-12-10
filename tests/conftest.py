import os
import sys
import tempfile
from pathlib import Path

import pytest

# Tests nie in den echten Datenordner schreiben lassen
os.environ["KORTAN_DATA"] = tempfile.mkdtemp(prefix="kortan-test-daten-")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))


@pytest.fixture(scope="session")
def sample_dir(tmp_path_factory):
    import beispiele_erzeugen

    return beispiele_erzeugen.build(tmp_path_factory.mktemp("docs"))


@pytest.fixture(scope="session")
def embedder():
    from kortan.embedder import Embedder

    return Embedder()
