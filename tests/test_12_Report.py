import logging, tempfile
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.add_ons.project_html_report import main
from .test_34_GUI_Form import getTable
from .helpers import waitForBackend

def test_simple(qtbot, caplog, request):
  # start and wait to be up
  comm = Communicate('research')
  request.addfinalizer(comm.shutdownBackendThread)
  waitForBackend(qtbot, comm)

  # main part
  df = getTable(qtbot, comm, 'x0')
  projID = df[df['name']=='PASTAs Example Project']['id'].values[0]
  tempDir = tempfile.gettempdir()
  fileName = f'{tempDir}/temp.html'
  print(f'Filename {fileName}')
  main(comm, projID, None, {'fileNames':[fileName]})

  errors = [record for record in caplog.records if record.levelno >= logging.ERROR]
  assert not errors, f"Logging errors found: {[record.getMessage() for record in errors]}"
