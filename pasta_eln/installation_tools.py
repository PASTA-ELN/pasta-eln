'''  Methods that check, repair, the local PASTA-ELN installation: no Qt-here '''
import logging
import os
import platform
import shutil
import sys
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from .backend_worker.backend import Backend
from .configuration_file import CONFIGURATION_VERSION, loadConfiguration, saveConfiguration
from .constants import configurationGUI, defaultConfiguration, defaultScanExcludePatterns, defaultUIState
from .text_tools.string_changes import outputString


def createDefaultConfiguration(pathPasta:Path | None=None) -> dict[str,Any]:
  '''
  Create base of configuration file
  - basic project group
  - defaultProjectGroup
  - userID

  Args:
    pathPasta (Path): place to store pasta data

  Returns:
    dict: dictionary of configuration
  '''
  if pathPasta is None:
    if platform.system()=='Windows':
      pathPasta = Path.home()/'Documents'/'PASTA_ELN'
    else:
      pathPasta = Path.home()/'PASTA_ELN'
  addOnDir = Path(__file__).parent/'add_ons'
  conf: dict[str, Any] = {
      'defaultProjectGroup': 'research',
      'GUI': {key: value[1] for section in configurationGUI.values()
              for key, value in section.items() if key != 'scanExcludePatterns'},
      'projectGroups': {
          'research': {
              'local': {'database': 'research', 'path': str(pathPasta)},
              'remote': {},
              'addOnDir': str(addOnDir),
              'addOns': {'project': {}, 'extractors': {}, 'table': {}},
          }
      },
      'version': CONFIGURATION_VERSION,
      'uiState': dict(defaultUIState),
      'scanExcludePatterns': list(defaultScanExcludePatterns),
  }
  try:
    conf['userID']      = os.getlogin()
  except OSError:                                                                               #github action
    conf['userID']      = 'github_user'
  #create pastaDir if it does not exist
  if not pathPasta.is_dir():
    pathPasta.mkdir()
  return conf


def configuration(command:str, pathData:str) -> str:
  '''
  Check configuration file for consistencies

  Args:
    command (str): 'test' or 'repair'
    pathData (Path): path to use for data

  Returns:
    string: ''=success, else error messages
  '''
  logging.info('Configuration starting ...')
  output = ''
  if Path(pathData).is_dir():
    pathPasta = Path(pathData).resolve()
  else:
    pathPasta = Path.home()/pathData
    pathPasta.mkdir(exist_ok=True)
  try:
    conf = loadConfiguration()
  except FileNotFoundError:
    output += '**INFO configuration file does not exist\n'
    conf = createDefaultConfiguration(pathPasta) if command == 'repair' else {}

  #check normal items
  for k,v in defaultConfiguration.items():
    if k not in conf:
      if command == 'repair':
        if isinstance(v,str) and v.startswith('$') and v.startswith('$'):
          v = eval(v[1:-1])                                                        # pylint: disable=eval-used
        conf[k] = v
      else:
        output += outputString('text','error', f'No {k} in config file')
  #GUI items
  if 'GUI' not in conf:
    if command == 'repair':
      conf['GUI'] = {}
    else:
      output += outputString('text','error', 'No GUI in config file')
  for _, items in configurationGUI.items():
    for k,v in items.items():
      if k == 'scanExcludePatterns': # it is in GUI items in configuration, but not in GUI in .json, see below
        continue
      if 'GUI' in conf and k not in conf['GUI']:
        if command == 'repair':
          conf['GUI'][k] = v[1]
        else:
          output += outputString('text','error', f'No {k} in GUI part of config file')
  if 'uiState' not in conf:
    if command == 'repair':
      conf['uiState'] = dict(defaultUIState)
    else:
      output += outputString('text','error', 'No uiState in config file')
  if 'scanExcludePatterns' not in conf:
    if command == 'repair':
      conf['scanExcludePatterns'] = list(defaultScanExcludePatterns)
    else:
      output += outputString('text','error', 'No scanExcludePatterns in config file')
  if command == 'repair':
    saveConfiguration(conf)
  logging.info('Configuration ending')
  return output


def exampleData(force:bool=False, callbackPercent:Callable[[int],None] | None=None, projectGroup:str='research',
                outputFormat:str='print') -> str:
  '''
  Create example project; an existing example project is removed first, as 'Remove project' does

  Args:
    force (bool): force creation by removing content before creation
    callbackPercent (function): callback function given to exampleData, such that exampleData can report progress back
    projectGroup (str): project group to create example data in
    outputFormat (str): output of the example data creation, see string_changes.outputString()

  Returns:
    str: summary text describing success / failure
  '''
  logging.info('Start example data creation')
  if callbackPercent is not None:
    callbackPercent(0)
  # WARNING: force=True recursively deletes the configured project group's storage
  # This destructive reset is intentional for creating a fresh example data set
  if force:
    backend = Backend(projectGroup)
    dirName = backend.basePath
    backend.exit()
    try:
      shutil.rmtree(dirName)
      os.makedirs(dirName)
      if platform.system()=='Windows':
        logging.info('recreate example data: remove folder went as expected')
    except Exception:
      logging.error('recreate example data: remove folder impossible possible', exc_info=True)
  if callbackPercent is not None:
    callbackPercent(1)
  backend = Backend(projectGroup)
  if callbackPercent is not None:
    callbackPercent(2)
  ### CREATE PROJECTS AND SHOW
  outputString(outputFormat,'h2','CREATE EXAMPLE PROJECT AND SHOW')
  dfProj = backend.db.getView('viewDocType/x0All')
  for docID in dfProj[dfProj['name']=='PASTAs Example Project']['id']:          # replace the previous example
    backend.removeItem(docID)
  projID1 = backend.addData('x0', {'name': 'PASTAs Example Project', '.objective': 'Test if everything is working as intended.',
                         '.status': 'active', 'comment': 'Can be used as reference or deleted', 'tags':['Important']})['id']
  if callbackPercent is not None:
    callbackPercent(3)
  outputString(outputFormat,'info', backend.output('x0'))
  if callbackPercent is not None:
    callbackPercent(4)
  logging.info('Finished creating example project')

  ### TEST PROJECT PLANING
  outputString(outputFormat,'h2','TEST PROJECT PLANING')
  if callbackPercent is not None:
    callbackPercent(5)
  backend.changeHierarchy(projID1)
  if callbackPercent is not None:
    callbackPercent(6)
  backend.addData('x1',    {'comment': 'This is hard!', 'name': 'This is an example task', 'tags':['TODO']})
  if callbackPercent is not None:
    callbackPercent(7)
  currentID = backend.addData('x1', {'comment': 'This will take a long time.', 'tags':['WAIT'],
                                     'name': 'This is another example task'})['id']
  if callbackPercent is not None:
    callbackPercent(8)
  backend.changeHierarchy(currentID)
  if backend.cwd is not None:
    data2DirName = backend.basePath/backend.cwd
  else:
    return '**ERROR: backend is incorrect'
  backend.addData('x1',    {'name': 'This is an example subtask',     'comment': 'Random comment 1'})
  if callbackPercent is not None:
    callbackPercent(9)
  backend.addData('x1',    {'name': 'This is another example subtask','comment': 'Random comment 2'})
  if callbackPercent is not None:
    callbackPercent(10)
  backend.changeHierarchy(None)
  semStepID = backend.addData('x1',    {'name': 'Data files'})['id']
  if callbackPercent is not None:
    callbackPercent(11)
  backend.changeHierarchy(semStepID)
  if backend.cwd is not None:
    dataDirName = backend.basePath/backend.cwd
  else:
    return '**ERROR: backend is incorrect'
  backend.changeHierarchy(None)
  outputString(outputFormat,'info',backend.outputHierarchy(addID=True))
  if callbackPercent is not None:
    callbackPercent(12)
  logging.info('Finished project planning')

  ### TEST PROCEDURES
  outputString(outputFormat,'h2','TEST WORKFLOWS')
  sopDir = backend.basePath/'CommonFiles'
  os.makedirs(sopDir, exist_ok=True)
  if not (sopDir/'Example_SOP.md').is_file():                                        # keep the user's changes
    (sopDir/'Example_SOP.md').write_text('# Put sample in instrument\n# Do something\nDo not forget to\n'
                                         '- not do anything wrong\n- **USE BOLD LETTERS**\n', encoding='utf-8')
  if callbackPercent is not None:
    callbackPercent(13)
  procedureID = backend.addData('workflow/procedure', {'name': 'CommonFiles/Example_SOP.md', 'tags':['v1']})['id']
  if callbackPercent is not None:
    callbackPercent(14)
  outputString(outputFormat,'info',backend.output('workflow'))
  if callbackPercent is not None:
    callbackPercent(15)
  dataDirName2 = backend.basePath/backend.cwd
  shutil.copy(Path(__file__).parent/'Resources'/'ExampleWorkflows'/'procedure.md', dataDirName2)
  shutil.copy(Path(__file__).parent/'Resources'/'ExampleWorkflows'/'worklog.log',  dataDirName2)
  shutil.copy(Path(__file__).parent/'Resources'/'ExampleWorkflows'/'workplan.py',  dataDirName2)
  if callbackPercent is not None:
    callbackPercent(19)
  logging.info('Finished copy files')
  backend.scanProject(None, projID1)
  logging.info('Finished scan tree')
  outputString(outputFormat,'info',backend.output('workflow'))
  if callbackPercent is not None:
    callbackPercent(20)
  logging.info('Finished workflow creation')

  ### TEST SAMPLES
  outputString(outputFormat,'h2','TEST SAMPLES')
  backend.changeHierarchy(projID1)
  backend.addData('sample',    {'name': 'Example sample', '.chemistry': 'A2B2C3', 'qrCodes': '13214124 99698708', 'comment':'this sample has multiple groups of metadata',
                                'geometry.height':4, 'geometry.width':2, 'weight.initial':6})
  if callbackPercent is not None:
    callbackPercent(16)
  outputString(outputFormat,'info',backend.output('sample'))
  if callbackPercent is not None:
    callbackPercent(17)
  outputString(outputFormat,'info',backend.outputQR())
  if callbackPercent is not None:
    callbackPercent(18)
  logging.info('Finished samples creating')

  ### ADD DEVICES AND THEIR ATTACHMENTS
  outputString(outputFormat,'h2','ADD DEVICES AND ATTACHMENTS')
  idDevice = backend.addData('device', {'name': 'Big instrument', '.vendor':'Company A', '.model':'ABC-123', 'comment':'Instrument onto which attachments can be added'})['id']
  idSensor = backend.addData('device/extension', {'name': 'Sensor', '.vendor':'Company B', '.model':'org.comp.98765', 'comment':'Attachment that increases functionality of big instrument'})['id']
  backend.db.initAttachment(idDevice, 'Right side of instrument', 'device/extension')
  backend.db.addAttachment(idDevice, 'Right side of instrument',
         {'date':datetime.now().isoformat(),'remark':'Worked well','docID':idSensor,'user':'nobody'})
  backend.db.addAttachment(idDevice, 'Right side of instrument',
         {'date':(datetime.now()+timedelta(hours=1)).isoformat(),'remark':'Service','docID':'','user':'nobody'})
  outputString(outputFormat,'info',backend.output('device'))

  ###  TEST MEASUREMENTS AND SCANNING/CURATION
  outputString(outputFormat,'h2','TEST MEASUREMENTS AND SCANNING')
  shutil.copy(Path(__file__).parent/'Resources'/'ExampleMeasurements'/'simple.png', dataDirName)
  shutil.copy(Path(__file__).parent/'Resources'/'ExampleMeasurements'/'example.tif', dataDirName)
  shutil.copy(Path(__file__).parent/'Resources'/'ExampleMeasurements'/'simple.csv', dataDirName)
  shutil.copy(Path(__file__).parent/'Resources'/'ExampleMeasurements'/'story.odt',  dataDirName)
  if callbackPercent is not None:
    callbackPercent(19)
  logging.info('Finished copy files')
  backend.scanProject(None, projID1)
  logging.info('Finished scan tree')
  if callbackPercent is not None:
    callbackPercent(20)

  ### USE GLOBAL FILES
  outputString(outputFormat,'h2','USE GLOBAL FILES')
  backend.changeHierarchy(semStepID)
  if callbackPercent is not None:
    callbackPercent(21)

  backend.addData('measurement', {
    #'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a4/Misc_pollen.jpg/315px-Misc_pollen.jpg',\
    'name'   :'https://www.fz-juelich.de/en/ibg/ibg-1/images/research_groups/general/fz-juelich-logo/@@images/image-261-9d3b36703de5ad2157c50aa585e7d2bf.jpeg',\
    'comment':'- Remote image from samplelib. Used for testing and reference\n- This item links to a procedure that was used for its creation.'
              '\n- One can link to samples, etc. to create complex metadata\n- This item also has a rating', 'tags':['_3'],
    '.workflow/procedure':procedureID })
  if callbackPercent is not None:
    callbackPercent(22)
  outputString(outputFormat,'info',backend.output('measurement'))
  if callbackPercent is not None:
    callbackPercent(23)
  logging.info('Finished global files additions')

  ###  TEST MEASUREMENTS AND SCANNING/CURATION 2
  outputString(outputFormat,'h2','TEST MEASUREMENTS AND SCANNING 2')
  shutil.copy(Path(__file__).parent/'Resources'/'ExampleMeasurements'/'simple.png', data2DirName)
  logging.info('Finished copy files 2')
  backend.scanProject(None, projID1)
  logging.info('Finished scan tree 2')
  df = backend.db.getView('viewDocType/measurement', startKey=projID1)
  docID = df[df['name']=='simple.png']['id'].values[0]
  doc   = backend.db.getDoc(docID)
  doc['comment'] = doc['comment'] or '# File with two locations\n - The same file can be located in different locations across different projects within one project group.'\
                   '\n - Since it is the same file, they share the same metadata: same comment, same tags, ...'\
                   '\n# These .png files use the data-science concept of schemata and ontology\n - The files have a agreed upon name and a custom convenience name (i.e. in german or french)'\
                   '\n - The also have a PID / PURL to an ontology node.\n - Units are also supported, obviously.'
  backend.editData(doc)
  docID = df[df['name']=='simple.csv']['id'].values[0]
  doc   = backend.db.getDoc(docID)
  doc['comment'] = doc['comment'] or '# These .csv files use the simple concept of units for metadata entries'
  backend.editData(doc)
  outputString(outputFormat,'info',backend.output('measurement'))

  ### VERIFY DATABASE INTEGRITY
  outputString(outputFormat,'h2','VERIFY DATABASE INTEGRITY')
  outputString(outputFormat,'info',backend.checkDB(outputStyle='text'))
  outputString(outputFormat,'h2','DONE WITH VERIFY')
  if callbackPercent is not None:
    callbackPercent(24)
  logging.info('Finished checking database')
  return 'Finished checking database'


def createShortcut() -> list[str]:
  """
  Create alias and shortcut icon depending on operating system

  Returns:
    list[str]: places where the shortcut was created
  """
  logging.info('Create shortcut starting')
  places:list[str] = []
  if platform.system()=='Linux':
    content ='[Desktop Entry]\nName=PASTA-ELN\nComment=PASTA-ELN electronic lab notebook\n'
    if sys.prefix==sys.base_prefix:                                       #normal installation into user-space
      content+='Exec=pastaELN\n'
    else:                                                               #installation in a virtual environment
      logging.info('In virtual environment, create an alias')
      alias = f"alias pastaELN='{sys.prefix}/bin/python3 -m pasta_eln.gui'"
      logging.info(alias)
      with open(Path.home()/'.bashrc','a+', encoding='utf-8') as fOut:
        fOut.seek(0)
        aliases = [line for line in fOut.read().splitlines() if line.startswith('alias pastaELN=')]
        if aliases[-1:] != [alias]:                                         # the last alias is the active one
          fOut.write(f'{alias}\n')
      content += f'Exec={sys.prefix}/bin/python3 -m pasta_eln.gui\n'
    content+='Icon='+ (Path(__file__).parent/'Resources'/'Icons'/'favicon64.png').as_posix() + '\n'
    content+='Terminal=false\nType=Application\nCategories=Science;Application;\n'
    try:
      linkString = (Path.home()/'Desktop'/'pastaELN.desktop').as_posix()
      with open(linkString,'w', encoding='utf-8') as fOut:
        fOut.write(content)
        os.system(f'gio set {linkString} metadata::trusted true')                          #for ubuntu systems
        os.chmod(Path.home()/'Desktop'/'pastaELN.desktop', 0o775)
      places.append('desktop')
    except Exception:
      logging.exception('Could not create desktop shortcut')
    try:
      menuPath = Path.home()/'.local'/'share'/'applications'/'pastaELN.desktop'
      menuPath.parent.mkdir(parents=True, exist_ok=True)
      with open(menuPath,'w', encoding='utf-8') as fOut:
        fOut.write(content)
        os.chmod(menuPath, 0o777)
      places.append('application menu')
    except Exception:
      logging.exception('Could not create application menu entry')
  elif platform.system()=='Windows':
    import winshell
    from win32com.client import Dispatch
    shell = Dispatch('WScript.Shell')
    shortcut = shell.CreateShortCut(os.path.join(winshell.desktop(), 'pastaELN.lnk'))
    if env := os.environ.get('CONDA_PREFIX', ''):
      # create a starter .bat that activates the conda env and runs the app
      envName = env.split('\\')[-1]                                                        # just the env name
      user = os.getlogin()
      batContent = f'cmd.exe /c "C:\\Users\\{user}\\anaconda3\\Scripts\\activate {envName} && "{sys.executable}" -m pasta_eln.gui"'
      batLocation = f"C:\\Users\\{user}\\startPastaELN.bat"
      with open(batLocation, 'w', encoding='utf-8') as fBat:
        fBat.write(batContent)
      shortcut.TargetPath = batLocation
    else:
      shortcut.TargetPath = str(sys.executable)
      shortcut.Arguments = '-m pasta_eln.gui'
    shortcut.WorkingDirectory = str(Path.home())
    shortcut.IconLocation = str(Path(__file__).parent/'Resources'/'Icons'/'favicon64.ico')
    shortcut.save()
    places.append('desktop')
  logging.info('Create shortcut end')
  return places

##############
# Main method for testing and installation without GUI
def main() -> None:
  ''' Main method and entry point for commands '''
  logPath = Path.home()/'pastaELN.log'
  #old versions of basicConfig do not know "encoding='utf-8'"
  logging.basicConfig(filename=logPath, level=logging.INFO, format='%(asctime)s|%(levelname)s:%(message)s',
                      datefmt='%m-%d %H:%M:%S')      #This logging is always info, since for installation only
  for package in ['urllib3', 'requests', 'asyncio', 'PIL', 'matplotlib.font_manager']:
    logging.getLogger(package).setLevel(logging.WARNING)
  logging.info('Start PASTA Install')
  print('---- Test PASTA-ELN installation----')
  print('--   if nothing reported: it is ok.')
  print('getOS        :', getOS())
  res = configuration('test','.')
  flagConfiguration = 'ERROR' in res
  print(res)

  print('Add "install" argument to install PASTA-ELN.')
  if len(sys.argv)>2 and 'install' in sys.argv:
    print('---- Create PASTA-ELN installation ----')
    print(sys.argv)
    if flagConfiguration:
      print('repair  configuration:', configuration('repair', sys.argv[2] ))
  print('Add "example" argument to create example data.')
  if len(sys.argv)>1 and 'example' in sys.argv:
    print('---- Create Example data ----')
    print('create example data  :', exampleData(projectGroup='research'))
  print('Add "shortcut" argument to create a desktop shortcut.')
  if len(sys.argv)>1 and 'shortcut' in sys.argv:
    print('---- Create Shortcut ----')
    print('created in           :', ', '.join(createShortcut()) or 'could not be created')

  logging.info('End PASTA Install')
  return


def getOS() -> str:
  '''
  Get operating system and python environment

  Returns:
    string: os + pythonEnvironment
  '''
  operatingSys = platform.system()
  # Get base/real prefix, or sys.prefix if there is none
  getBasePrefixCompat = getattr(sys, 'base_prefix', None) or getattr(sys, 'real_prefix', None) or sys.prefix
  inVirtualenv = getBasePrefixCompat != sys.prefix
  environment = sys.prefix if inVirtualenv else '_system_'
  return f'{operatingSys} {environment}'


def testDataFolder(basePath:Path) -> list[str]:
  """ Test if data folder is writable and not on a network mount that breaks SQLite
  - does not open the database: a second open handle breaks SQLite on GVFS mounts

  Args:
    basePath (Path): data folder of the project group

  Returns:
    list: description of problems; empty if none found
  """
  problems = []
  dbFile = basePath/'pastaELN.db'
  if not os.access(basePath, os.W_OK) or (dbFile.exists() and not os.access(dbFile, os.W_OK)):
    problems.append(f'No write permission for {dbFile}.')
  mounts = Path('/proc/self/mounts')                                     # Linux only, others will have a None
  if mounts.is_file():
    realPath = basePath.resolve()
    mountPoint, fsType, options = Path('/'), '', ['']
    for line in mounts.read_text(encoding='utf-8').splitlines():
      _, point, fType, opts = line.split()[:4]
      pointPath = Path(point.replace('\\040', ' '))
      if realPath.is_relative_to(pointPath) and len(pointPath.parts) >= len(mountPoint.parts):
        mountPoint, fsType, options = pointPath, fType, opts.split(',')                   # deepest mount wins
    if fsType == 'fuse.gvfsd-fuse':
      problems.append('The data folder is on a network share opened by the file manager (GVFS). Mount it as CIFS instead.')
    elif fsType in ('cifs', 'smb3') and 'nobrl' not in options:
      problems.append('The data folder is on a CIFS network share that is mounted without the "nobrl" option.')
  return problems


def hardRestart() -> None:
  """Restart the installed or development application"""
  os.execv(sys.executable, [sys.executable, '-m', 'pasta_eln.gui'])


# called by python3 -m pasta_eln.installTools
if __name__ == '__main__':
  main()
