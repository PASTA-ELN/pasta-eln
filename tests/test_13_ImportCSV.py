import logging, tempfile
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.project.project import Project
from pasta_eln.add_ons.project_import_csv import main
from .test_34_GUI_Form import getTable
from .helpers import waitForBackend

def verify(self):
  #Verify DB
  output = self.be.checkDB(outputStyle='text')
  output = '\n'.join(output.split('\n')[8:])
  print(output)
  self.assertNotIn('**ERROR', output, 'Error in checkDB')
  self.assertLessEqual(len(output.split('\n')), 8, 'Check db should have less than 8 almost empty lines')
  return

def test_simple(qtbot, caplog, request):
  # start and wait to be up
  comm = Communicate('research')
  request.addfinalizer(comm.shutdownBackendThread)
  waitForBackend(qtbot, comm)
  window = Project(comm)
  window.show()

  # main part
  df = getTable(qtbot, comm, 'x0')
  projID = df[df['name']=='PASTAs Example Project']['id'].values[0]
  main(comm, projID, window, {'fileNames':['tests/inputSamples.csv']})

  df2 = getTable(qtbot, comm, 'sample')
  assert 'sample A' in df2['name'].tolist(), 'Sample A incorrect'
  assert 'sample B' in df2['name'].tolist(), 'Sample B incorrect'
  assert 'sample C' in df2['name'].tolist(), 'Sample C incorrect'

  errors = [record for record in caplog.records if record.levelno >= logging.ERROR]
  assert not errors, f"Logging errors found: {[record.getMessage() for record in errors]}"
