"""Shared harness for the UI audit. Import FIRST, before pasta_eln / PySide6. Usage: see selftest.py. Scripts MUST put their work in main() under `if __name__ == '__main__'`
Every process gets a private HOME, TMPDIR and copy of the example project group; outside effects are blocked, recorded in CALLS."""
import atexit, faulthandler, logging, os, shutil, sqlite3, sys, tempfile, time
from pathlib import Path
AUDIT = Path(__file__).parent
CHILD = 'AUDIT_RUN' in os.environ           # extractor subprocess re-importing the script: share the folders
RUN = Path(os.environ.get('AUDIT_RUN') or tempfile.mkdtemp(prefix='run_', dir=AUDIT)); os.environ['AUDIT_RUN'] = str(RUN)
HOME, DATA, TMP = RUN/'home', RUN/'data', RUN/'tmp'
for d in (HOME, DATA, TMP): d.mkdir(exist_ok=True)
os.environ.update(HOME=str(HOME), TMPDIR=str(TMP), QT_QPA_PLATFORM='offscreen', PYTHONPATH=str(AUDIT/'repo'))
for k in ('DISPLAY','WAYLAND_DISPLAY','DBUS_SESSION_BUS_ADDRESS','PYTEST_CURRENT_TEST'): os.environ.pop(k, None)
tempfile.tempdir = None
sys.path.insert(0, str(AUDIT/'repo'))
if not CHILD: faulthandler.dump_traceback_later(int(os.environ.get('AUDIT_TIMEOUT', '60')), exit=True)      # hung modal: traceback, exit
import keyring, keyring.backend
class MemKeyring(keyring.backend.KeyringBackend):
  priority = 1; store = {}
  def get_password(self, s, u): return self.store.get((s, u))
  def set_password(self, s, u, p): self.store[s, u] = p
  def delete_password(self, s, u): self.store.pop((s, u), None)
keyring.set_keyring(MemKeyring())
CALLS = []                     # (name, args) of every blocked outside call
RESPONDER = {'http': None}     # set to f(method, url, **kw) -> requests.Response-like, to fake a server
import subprocess, requests
from urllib import request as _ur
def _block(name, result=0):
  def f(*a, **k): CALLS.append((name, a)); return result
  return f
def _http(self, method, url, **k):
  CALLS.append(('http', (method, url)))
  if RESPONDER['http']: return RESPONDER['http'](method, url, **k)
  raise requests.ConnectionError('audit: network blocked')
requests.Session.request = _http
def _urlopen(u, *a, **k):
  CALLS.append(('urlopen', (getattr(u, 'full_url', u),))); raise OSError('audit: network blocked')
_ur.urlopen = _urlopen
subprocess.call = _block('subprocess.call'); subprocess.check_call = _block('subprocess.check_call')
_run = subprocess.run
def _srun(cmd, *a, **k):
  if 'pip' in cmd or 'xdg-open' in cmd: CALLS.append(('subprocess.run', (cmd,))); return subprocess.CompletedProcess(cmd, 1, '', 'blocked')
  return _run(cmd, *a, **k)
subprocess.run = _srun
os.system = _block('os.system'); os.execv = _block('os.execv')
from PySide6.QtCore import QTimer, Qt, QPoint
from PySide6.QtGui import QDesktopServices, QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QWidget
QDesktopServices.openUrl = staticmethod(lambda u: (CALLS.append(('openUrl', (u.toString(),))), True)[1])
FILES = []                     # answers for upcoming QFileDialog static calls, popped in order; empty -> cancelled
def _fd(name, empty):
  def f(*a, **k):
    CALLS.append((name, a[1:])); return FILES.pop(0) if FILES else empty
  return staticmethod(f)
QFileDialog.getOpenFileName = _fd('getOpenFileName', ('', '')); QFileDialog.getSaveFileName = _fd('getSaveFileName', ('', ''))
QFileDialog.getOpenFileNames = _fd('getOpenFileNames', ([], '')); QFileDialog.getExistingDirectory = _fd('getExistingDirectory', '')
ERRORS = []                    # logged errors and uncaught exceptions (also those inside Qt slots)
class _H(logging.Handler):
  def emit(self, r): ERRORS.append(r.getMessage() + (f' {r.exc_info[1]!r}' if r.exc_info and r.exc_info[1] else ''))
logging.getLogger().addHandler(_H(logging.ERROR))
def _hook(t, v, tb):
  import traceback; ERRORS.append(''.join(traceback.format_exception(t, v, tb))); sys.__excepthook__(t, v, tb)
sys.excepthook = _hook
app = QApplication.instance() or (None if CHILD else QApplication(sys.argv))
if app: app.setQuitOnLastWindowClosed(False)
def wait(cond=None, timeout=15, ms=0):
  """Process events until cond() is true (AssertionError on timeout), or for ms"""
  end = time.time() + (ms/1000 if cond is None else timeout)
  while time.time() < end:
    app.processEvents(); QTest.qWait(10)
    if cond is not None and cond(): return
  assert cond is None, 'wait: timeout'
def settle(comm=None): wait(ms=400)
def on_modal(handler, cls=QWidget, timeout=15):
  """Call BEFORE a blocking trigger: when a modal of type cls opens, run handler(dialog); the handler must close it"""
  end = time.time() + timeout
  def poll():
    d = QApplication.activeModalWidget()
    if isinstance(d, cls):
      if not isinstance(d, QMessageBox): settle()                        # let the dialog load its data, like a human
      try: handler(d)
      except BaseException:                                              # fail fast instead of hanging in the modal
        import traceback; traceback.print_exc(); print('ERRORS:', ERRORS); sys.stdout.flush(); os._exit(1)
    elif time.time() < end: QTimer.singleShot(50, poll)
  QTimer.singleShot(0, poll)
def answer(button=QMessageBox.StandardButton.Yes):
  """Queue an answer for the next real QMessageBox; its text is recorded in CALLS"""
  on_modal(lambda d: (CALLS.append(('QMessageBox', (d.text(),))), d.button(button).click()), QMessageBox)
def click(w, pos=None, button=Qt.LeftButton): QTest.mouseClick(w, button, Qt.NoModifier, pos or w.rect().center())
def click_cell(view, index): click(view.viewport(), view.visualRect(index).center())
def menu(m, text):
  """Trigger the menu action containing text"""
  m.aboutToShow.emit(); a = next(a for a in m.actions() if text in a.text()); assert a.isEnabled(), f'{text} disabled'; a.trigger()
def db(sql, args=()):
  """Independent read-only look into the SQLite database: use this to check persistence, not GUI state"""
  con = sqlite3.connect(f'file:{DATA}/pastaELN.db?mode=ro', uri=True)
  try: return con.execute(sql, args).fetchall()
  finally: con.close()
def shot(w, name): p = AUDIT/'shots'/f'{name}.png'; w.grab().save(str(p)); return p
def start(gui=True):
  """Fresh example project group. Returns (comm, MainWindow or None), ready"""
  from pasta_eln.configuration_file import saveConfiguration
  from pasta_eln.installation_tools import createDefaultConfiguration, exampleData
  saveConfiguration(createDefaultConfiguration(DATA))
  T = AUDIT/'template'
  if T.exists(): shutil.copytree(T, DATA, dirs_exist_ok=True)
  else: exampleData(True, None, 'research', ''); shutil.copytree(DATA, T)
  return open_app(gui)
def open_app(gui=True):
  """Open the application on the current data; call again after close_app() to test persistence over a restart"""
  from pasta_eln.ui.gui_communicate import Communicate
  from pasta_eln.ui.main_window import MainWindow
  comm = Communicate('research'); w = None
  if gui: w = MainWindow(comm); w.resize(1600, 1200); w.show()
  wait(lambda: bool(comm.docTypesTitles) and set(comm.dataHierarchyNodes) >= set(comm.docTypesTitles), 30); settle()
  return comm, w
def close_app(comm, w=None):
  if w: w.close()
  comm.shutdownBackendThread(); wait(ms=100)
def finish(comm=None, w=None):
  """Print the unexpected errors, clean up, and exit"""
  if comm: close_app(comm, w)
  print('ERRORS:', ERRORS if ERRORS else 'none'); print('CALLS:', [(n, str(a)[:200]) for n, a in CALLS])
  sys.stdout.flush(); sys.stderr.flush()
  if not os.environ.get('AUDIT_KEEP'): shutil.rmtree(RUN, ignore_errors=True)
  os._exit(0)
