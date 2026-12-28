"""Make add-on siblings importable by plain name, as in a PASTA add-on folder"""
import contextlib
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent))


def pytest_configure():
    """Read the user's configuration, but write only to a copy in a temporary home"""
    tempHome = Path(tempfile.mkdtemp(prefix='pastaTestHome'))
    for name in ('.pastaELN.json', '.pastaELN_testing.json'):
        if (Path.home()/name).exists():
            shutil.copy2(Path.home()/name, tempHome/name)
    os.environ['HOME'] = os.environ['USERPROFILE'] = str(tempHome)         # Path.home(): Linux/macOS, Windows


def pytest_addoption(parser):
    parser.addoption('--no-skip', action='store_true', default=False, help='also run skipped tests')


def pytest_collection_modifyitems(config, items):
    if config.getoption('--no-skip'):
        for test in items:
            test.own_markers = [marker for marker in test.own_markers if marker.name not in ('skip', 'skipif')]


@pytest.fixture(autouse=True)
def closeDatabases(monkeypatch):
    """Close all databases a test opened, also if it failed: an open one can lock the database for the next test"""
    from pasta_eln.backend_worker.sqlite import SqlLiteDB
    databases = []
    original = SqlLiteDB.__init__
    def init(self, *args, **kwargs):
        if threading.current_thread() is threading.main_thread():            # GUI tests stop their own thread
            databases.append(self)
        original(self, *args, **kwargs)
    monkeypatch.setattr(SqlLiteDB, '__init__', init)
    yield
    for database in databases:
        if hasattr(database, 'connection'):                                           # not closed by the test
            with contextlib.suppress(sqlite3.ProgrammingError):                 # connection is closed already
                database.exit()
