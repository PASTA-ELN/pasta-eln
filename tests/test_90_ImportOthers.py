#!/usr/bin/python3
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.project.project import Project
from .test_34_GUI_Form import getTable

import logging, os, shutil, tempfile
from urllib.request import urlretrieve
from pasta_eln.backend_worker.backend import Backend
from pasta_eln.backend_worker.worker import Task
from pasta_eln.backend_worker.input_output import importELN
from .helpers import waitForBackend, waitForWorker


def test_simple(qtbot, caplog, request):
  """Verify imports against the upstream ELN-format examples

  This intentionally downloads current upstream fixtures so format compatibility
  is checked against the consortium's published examples
  """

  # remove old data
  backend = Backend('research')
  dirName = backend.basePath
  backend.exit()
  try:
    shutil.rmtree(dirName)
    os.makedirs(dirName)
  except Exception:
    pass

  comm = Communicate('research')
  request.addfinalizer(comm.shutdownBackendThread)
  waitForBackend(qtbot, comm)
  window = Project(comm)
  window.setMinimumSize(1024,800)
  window.show()

  # location of data and temp
  tempDir = tempfile.gettempdir()
  allELNs = {'PASTA_ELN.eln'      : '', #no download, created by test_11_Export.py
             #'Pasta.eln'          :'PASTA/PASTA.eln',  #TEMPORARILY COMMENT OUT BECAUSE OLD wiki-resource
             'elabFTW.eln'        :'elabftw/export.eln',
             'SampleDB.eln'       :'SampleDB/sampledb_export.eln',
             'kadi4mat_1.eln'     :'kadi4mat/collections-example.eln',
             'kadi4mat_2.eln'     :'kadi4mat/records-example.eln',
             'openSemanticLab.eln':'OpenSemanticLab/MinimalExample.osl.eln'
            }
  urlBase = 'https://github.com/TheELNConsortium/TheELNFileFormat/raw/refs/heads/master/examples/'

  for eln, urlSubPath in allELNs.items():
    elnFileName = f'{tempDir}/{eln}'
    if urlSubPath:
      urlretrieve(f'{urlBase}{urlSubPath}', elnFileName)
    print(f'\n\n{"="*30}\nStart with {eln} on {elnFileName}')
    projName = f'{eln[:-4]} Import'
    comm.uiRequestTask.emit(Task.ADD_DOC, {'docType':'x0', 'doc':{'name':projName}, 'hierStack':[]})
    df = getTable(qtbot, comm, 'x0')
    projID = df[df['name']==projName]['id'].values[0]
    waitForWorker(qtbot, comm.backendThread.worker.beSendTaskReport,
                  lambda: comm.uiRequestTask.emit(Task.IMPORT_ELN, {'fileName':elnFileName, 'projID':projID}),
                  lambda task, *_: task is Task.IMPORT_ELN)

    comm.changeProject.emit(projID, '')
    qtbot.addWidget(window)
    qtbot.wait(1000)
    path = qtbot.screenshot(window)
    print(path)




  errors = [record for record in caplog.records if record.levelno >= logging.ERROR]
  assert not errors, f"Logging errors found: {[record.getMessage() for record in errors]}"



  #   reply, statistics = importELN(backend, elnFileName, projID)
  #   print(reply,'\n',statistics)
  #   assert statistics['num. files']<=statistics['types'].get('File',0) ,'Files do not make sense'
  #   #statistics type File can be larger than num.Files because there are remote files which are not Files but in the @type
  #   print(backend.checkDB(minimal=True))

  return
