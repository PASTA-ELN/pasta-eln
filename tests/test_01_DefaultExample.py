#!/usr/bin/python3
"""TEST using the FULL set of python-requirements: create the default example that all installations create and verify it thoroughly """
import logging
import unittest
from pathlib import Path
from pasta_eln.backend_worker.backend import Backend
from pasta_eln.configuration_file import getConfiguration
from pasta_eln.installation_tools import exampleData

class TestStringMethods(unittest.TestCase):
  """
  derived class for this test
  """
  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    self.be = None
    self.dirName = ''

  def test_main(self):
    """
    main function
    """
    logging.info('Start 01 test')

    log_records = []
    class ErrorHandler(logging.Handler):
      def emit(self, record):
        if record.levelno >= logging.ERROR:
          log_records.append(record)
    handler = ErrorHandler()
    logging.getLogger().addHandler(handler)

    # Intended: ``research`` is the temporary, hard-coded test project-group label
    # force=True intentionally replaces that group's storage; it must be configured as
    # disposable test data for this checkout
    configuration, _ = getConfiguration()  # remove DB first: an outdated one makes exampleData() fail
    (Path(configuration['projectGroups']['research']['local']['path'])/'pastaELN.db').unlink(missing_ok=True)
    exampleData(True, None, 'research', '')
    self.be = Backend('research')
    output = self.be.output('x0')
    self.assertEqual(output.split('\n')[0][:129],
                      'name                   | tags      | status | objective                                | comment                             | id')
    self.assertEqual(output.split('\n')[2][:126],
                      'PASTAs Example Project | Important | active | Test if everything is working as inte... | Can be used as reference or deleted |')
    projID = output.split('|')[-2].strip()
    self.be.changeHierarchy(projID)

    output = self.be.outputHierarchy(False, False)
    refOutput = """PASTAs Example Project | x0
  This is an example task | x1
  This is another example task | x1
    This is an example subtask | x1
    This is another example subtask | x1
    simple.png | measurement/image
  Data files | x1
    story.odt | -/binary
    simple.png | measurement/image
    example.tif | -/image
    https://www.fz-juelich.de/en/ibg/ibg-1/images/research_groups/general/fz-juelich-logo/@@images/image-261-9d3b36703de5ad2157c50aa585e7d2bf.jpeg | measurement/image
    simple.csv | measurement/csv/linesAndDots
  procedure.md | workflow/procedure/markdown
  workplan.py | workflow/workplan
  Example_SOP.md | workflow/procedure/markdown
  worklog.log | workflow/worklog
"""
    for line in refOutput.split('\n'):
      self.assertIn(line, output.split('\n'))

    output = self.be.output('workflow')
    self.assertIn('name           | tags | comment | id', output)
    self.assertIn('Example_SOP.md | v1   |         |'   , output)
    self.assertIn('procedure.md |      |         |', output)
    self.assertIn('workplan.py |      |         |', output)
    self.assertIn('worklog.log |      |         |', output)

    output = self.be.output('sample')
    self.assertEqual(output.split('\n')[0][:102], 'name           | tags | chemistry | comment                                  | qrCodes            | id')
    self.assertEqual(output.split('\n')[2][:102], 'Example sample |      | A2B2C3    | this sample has multiple groups of me... | 13214124, 99698708 | s-')

    output = self.be.output('device')
    self.assertEqual(output.split('\n')[0][:82], 'name           | tags | comment                                  | vendor    | id ')
    self.assertIn('Big instrument |      | Instrument onto which attachments can... | Company A | d-', output)
    self.assertIn('        Sensor |      | Attachment that increases functionali... | Company B | d-', output)
    deviceID = self.be.db.getView('viewDocType/device').query("name == 'Big instrument'").iloc[0]['id']
    attachments = self.be.db.getDoc(deviceID)['_attachments']
    self.assertEqual(attachments[0]['location'], 'Right side of instrument')
    self.assertEqual(attachments[0]['history'][0]['remark'], 'Service')
    self.assertEqual(attachments[0]['candidates'][0]['name'], 'Sensor')

    output = self.be.output('measurement')
    self.assertIn('https://www.fz-juelich.de/en/ibg/ibg-... | _3   | - Remote image from samplelib. Used f... |            measurement/image | Y     |        ', output)
    self.assertIn('simple.csv |      | # These .csv files use the simple con... | measurement/csv/linesAndDots | Y     |        |                    | m-', output)
    self.assertIn('simple.png |      | # File with two locations', output)
    self.assertIn('- The sam... |            measurement/image | Y     |        |                    | m-', output)

    #Verify DB
    output = self.be.checkDB(outputStyle='text')
    print(output)
    output = '\n'.join(output.split('\n')[8:])
    self.assertNotIn('**ERROR', output, 'Error in checkDB')
    self.assertEqual(len(output.split('\n')), 8, 'Check db should have 8 more-less empty lines')

    logging.getLogger().removeHandler(handler)
    self.assertEqual(len(log_records), 0, f"Logging errors found: {[r.getMessage() for r in log_records]}")
    return


  def tearDown(self):
    logging.info('End 3Projects test')
    return

if __name__ == '__main__':
  unittest.main()
