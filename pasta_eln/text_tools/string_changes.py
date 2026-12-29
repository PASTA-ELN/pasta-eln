""" Functions that modify strings into the appropriate format """
import logging
import platform
import re
import traceback
from pathlib import Path
from typing import Any


class Bcolors:
  """ANSI colors used by command-line output (disabled on Windows)"""
  if platform.system() == 'Windows':
    HEADER = OKBLUE = OKGREEN = WARNING = FAIL = ENDC = BOLD = UNDERLINE = ''
  else:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def isDocID(value: str) -> bool:
  """Return whether a value has the PASTA-ELN document-ID format
    Args:
      value (str): value to process
    Returns:
      bool: Whether the value has the PASTA-ELN document-ID format
  """
  return re.match(r'^[a-z\-]-[a-z0-9]{32}$', value) is not None


def outputString(fmt:str='print', level:str='info', message:str='') -> str:
  """ Output a message into different formats:
    - print: print to stdout
    - logging; log to file
    - text: return text string (supersedes html)
    - html: return html string https://doc.qt.io/qtforpython/overviews/richtext-html-subset.html#supported-html-subset
    - else: no output
    - formats can be union ('print,text')
  Args:
    fmt (str): requested output format
    level (str): message severity level
    message (str): message text to format

  Returns:
    str: Message formatted for the requested output target
  """
  prefixes = {'h2':f'{Bcolors.UNDERLINE}\n*** ','bold':f'{Bcolors.BOLD}\n*** ', \
              'perfect':f'{Bcolors.OKGREEN}', 'ok':f'{Bcolors.OKBLUE}', 'unsure':f'{Bcolors.HEADER}**Unsure',\
              'warning':f'{Bcolors.WARNING}**Warning','error':f'{Bcolors.FAIL}**ERROR '}
  if level=='info':
    txtOutput = message.strip()+'\n'
  elif level in prefixes:
    txtOutput = f'{prefixes[level]} {message}'
    txtOutput+= ' ***' if '***' in prefixes[level] else ''
    txtOutput+= f'{Bcolors.ENDC}\n'
  else:
    logging.error('Level not in prefixes %s',level, exc_info=True)
  # depend on format
  if 'print' in fmt:
    print(txtOutput)
  if 'logging' in fmt and level in {'info', 'warning', 'error'}:
    getattr(logging,level)(message)
  if 'text' in fmt:
    return txtOutput
  if fmt=='html':
    colors = {'info':'black','error':'red','warning':'orangered','perfect':'green','ok':'blue','unsure':'magenta'}
    if level[0]=='h':
      return f'<{level}>{message}</{level}>'
    if level not in colors:
      logging.error('Wrong level %s', level, exc_info=True)
      return ''
    return f'<font color="{colors[level]}">' + message.replace('\n', '<br>') + '</font><br>'
  return ''


def tracebackString(log:bool=False, docID:str='') -> str:
  """ Create a formatted string of traceback

  Args:
    log (bool): write to logging
    docID (str): docID used in comment

  Returns:
    str: | separated string of call functions
  """
  tracebackList = [i.split('\n')[0] for i in traceback.format_stack() if 'pasta_eln' in i]#skip first and last and then filter only things with pasta_eln
  reply = '|'.join([item.split('/')[-1].strip() for item in tracebackList])#| separated list of stack excluding last
  reply = reply.replace('",','')
  if log:
    logging.info(' traceback %s | %s', docID, reply)
  return reply


def markdownEqualizer(text:str) -> str:
  """
  Create a markdown that well balanced with regard to font size, etc

  Args:
    text (str): input string

  Returns:
    str: output str
  """
  if isinstance(text, tuple):
    text=text[0]
  return re.sub(r'(^|\n)(#+)', r'\1##\2', text.strip())


def tuple2text(key:str, value:tuple[str,str,str,str], fmt:str='html') -> tuple[str,str]:
  """
  Convert a property tuple to HTML or Markdown display text

  Args:
    key   (str): key/label to add
    value (tuple): tuple to convert
    fmt (str): output format, either ``html`` or ``markdown``

  Returns:
    str,str: key, html string
  """
  label = value[2] or key
  valueString = f'{value[0]} {value[1]}'.strip()
  if value[3] and fmt == 'html':
    valueString += f'&nbsp;<b><a href="{value[3]}">&uArr;</a></b>'
  elif value[3] and fmt == 'markdown':
    valueString += f' **[&uArr;]({value[3]})**'
  return label, valueString


def camelCase(text:str) -> str:
  """
  Produce camelCase from normal string
  - file names abcdefg.hij are only replaced spaces

  Args:
     text (str): string

  Returns:
    str: camel case of that string: CamelCaseString
  """
  if re.match(r'^[\w-]+\.[\w]+$', text):
    return text.replace(' ','_')
  return re.sub(r'(_|-)+', ' ', text).title().replace(' ','').replace('*','')


def createDirName(doc:dict[str,Any], thisChildNumber:int, parentDir:Path, basePath:Path) -> str:
  """ create directory-name by using camelCase and a prefix

  Args:
      doc (dict): document with all information
      thisChildNumber (int): number of myself
      parentDir (Path): parent directory where the new directory should be created; relative to basePath or absolute
      basePath (Path): root of the data folder

  Returns:
    string: directory name with leading number
  """
  name = camelCase(doc['name']) if doc['type'][0] == 'x0' else \
         f'{thisChildNumber:03d}_{camelCase(doc["name"])}'
  for branch in doc.get('branch', []):             # keep the present directory, incl. its number to be unique
    path = Path(branch['path'])
    if basePath/path.parent == basePath/parentDir and re.fullmatch(rf'{re.escape(name)}(_\d\d+)?', path.name):
      logging.debug('createDirName: %s used', path.name)
      return path.name
  idx = 0
  nameTest = name
  while (basePath/parentDir/nameTest).exists():
    idx += 1
    nameTest = f'{name}_{idx:02d}'
  logging.debug('createDirName: %s created', nameTest)
  return nameTest


def makeStringWrappable(text: str, string: str = '\u200B', nChars: int = 25) -> str:
  """Insert break opportunities into long unwrappable strings
    Args:
      text (str): text to process
      string (str): string to make wrappable
      nChars (int): maximum unbroken character count
    Returns:
      str: Text with break opportunities inserted
  """
  result = text
  for char in '-._':
    result = result.replace(char, char + string)
  i = 0
  while i < len(result) - nChars:
    textSlice = result[i:i + nChars]
    for char in (' ', '\t', '\n', '\r', '\u00AD', '\u200B'):
      position = textSlice.find(char)
      if position != -1:
        i += position + 1
        break
    else:
      result = string.join([result[:i + nChars], result[i + nChars:]])
      i += nChars + len(string)
  return result
