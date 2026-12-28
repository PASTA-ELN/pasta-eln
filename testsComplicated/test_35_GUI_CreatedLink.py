#!/usr/bin/python3
"""An extractor links a Nextcloud file to its sample: after test 20 (sample) and test 21 (Nextcloud link)"""
import logging
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from PySide6.QtWidgets import QLabel
import pasta_eln
from pasta_eln.backend_worker.worker import Task
from pasta_eln.configuration_file import loadConfiguration, saveConfiguration
from pasta_eln.ui.details.context import DetailContext, DetailOrigin
from pasta_eln.ui.details.details import Details
from pasta_eln.ui.gui_communicate import Communicate
from tests.helpers import waitForBackend, waitForWorker

RETURN = "  return {'image':imageB64, "


def test_simple(qtbot, caplog, request, tmp_path):
  """The sample that the extractor returns is saved in the item and shown in Details"""
  original = loadConfiguration()
  database = Path(original['projectGroups']['research']['local']['path'])/'pastaELN.db'
  assert database.is_file(), 'No database: run testsComplicated/test_20 and test_21 first'
  def sql(command, *values):
    with closing(sqlite3.connect(database)) as connection:
      return connection.execute(command, values).fetchall()
  samples = sql("SELECT id FROM main WHERE name='Example sample'")
  links   = sql("SELECT id FROM branches WHERE path LIKE '%/scratch.png.nclink'")
  assert samples and links, 'No sample or Nextcloud link: run testsComplicated/test_20 and test_21 first'
  sampleID, linkID = samples[0][0], links[0][0]

  # change extractor in a copy of the add-ons: it also returns the sample
  addOnPath = tmp_path/'add_ons'
  shutil.copytree(Path(pasta_eln.__file__).parent/'add_ons', addOnPath, ignore=shutil.ignore_patterns('__pycache__'))
  content = (addOnPath/'extractor_png.py').read_text(encoding='utf-8')
  assert content.count(RETURN) == 1
  (addOnPath/'extractor_png.py').write_text(content.replace(RETURN, f"{RETURN}'general':[('.sample','{sampleID}')], "),
                                            encoding='utf-8')
  configuration = loadConfiguration()
  configuration['projectGroups']['research']['addOnDir'] = str(addOnPath)
  request.addfinalizer(lambda: saveConfiguration(original))
  saveConfiguration(configuration)

  # rerun extractor: gets the file from the server
  comm = Communicate('research')
  request.addfinalizer(comm.shutdownBackendThread)
  waitForBackend(qtbot, comm)
  task, report, *_ = waitForWorker(qtbot, comm.backendThread.worker.beSendTaskReport,
                                   lambda: comm.uiRequestTask.emit(Task.EXTRACTOR_RERUN, {'docIDs':[linkID], 'recipe':''}),
                                   timeout=120_000)
  assert task is Task.EXTRACTOR_RERUN and 'updated 1 of 1' in report, report
  assert sql("SELECT value FROM properties WHERE id=? AND key='.sample'", linkID) == [(sampleID,)]

  # Details show the sample
  window = Details(comm)
  qtbot.addWidget(window)
  window.show()
  comm.changeDetails.emit(DetailContext(linkID, origin=DetailOrigin.TABLE))
  link = f'<a href="pasta-eln://{sampleID}">\u260D Example sample</a>'
  qtbot.waitUntil(lambda: any(link in label.text() for label in window.findChildren(QLabel)), timeout=10_000)

  errors = [record for record in caplog.records if record.levelno >= logging.ERROR]
  assert not errors, f"Logging errors found: {[record.getMessage() for record in errors]}"
