"""Fallback extractor: used when no extractor_<extension>.py exists, hence the item stays unidentified '-'
- the file type comes from the shipped shared-mime-info database (Resources/mime): name first, then content
- images: preview; text: beginning of the text; other files: type and size
"""
import base64
import codecs
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any
import xdg.BaseDirectory
from PIL import Image
from xdg import Mime

PASTA_ELN_EXTRACTOR_API = 2
MAX_SIZE = 400                                                           # pixels of the preview's longer side
MAX_CONTENT = 192                                                   # characters of text: Pasta-ELN stores 200
DATABASE = Path(__file__).parent.parent/'Resources'
BOMS = {codecs.BOM_UTF8:'utf-8-sig', codecs.BOM_UTF16_LE:'utf-16', codecs.BOM_UTF16_BE:'utf-16'}   # byte-order marks

# only the shipped database, not the system's: the same result on every operating system
xdg.BaseDirectory.xdg_data_home = str(DATABASE)
xdg.BaseDirectory.xdg_data_dirs = [str(DATABASE)]
Mime._cache_uptodate = False                                                # pylint: disable=protected-access


def isText(mimeType:Mime.MIMEtype) -> bool:
  """Whether the type is text: text/* or a subclass of text/plain, e.g. application/json
  Args:
    mimeType (MIMEtype): type to check
  Returns:
    bool: True if text
  """
  return mimeType.media == 'text' or any(isText(parent) for parent in mimeType.inherits_from())


def bomEncoding(filePath:Path) -> str|None:
  """Encoding of text with a byte-order mark, e.g. UTF-16 of Windows software: magic and pyxdg miss it (NUL bytes)
  Args:
    filePath (Path): full path file name
  Returns:
    str|None: encoding, if the file starts with a byte-order mark and its beginning decodes; else None
  """
  try:
    with open(filePath, 'rb') as fIn:
      head = fIn.read(4096)
  except OSError:
    return None
  encoding = next((encoding for bom, encoding in BOMS.items() if head.startswith(bom)), None)
  if encoding is None:
    return None
  try:
    codecs.getincrementaldecoder(encoding)().decode(head)                     # not final: a cut character is fine
  except UnicodeDecodeError:
    return None
  return encoding


def getType(filePath:Path) -> Mime.MIMEtype:
  """File type: name first, then content; text content wins if neither the name nor magic decides
  - pyxdg alone: the executable bit gives application/executable; a name tie the first type, e.g. '.ts' video
  Args:
    filePath (Path): full path file name
  Returns:
    MIMEtype: file type
  """
  mimeType = Mime.get_type2(str(filePath))                             # loads the database: before Mime.globs
  matches = Mime.globs.all_matches(str(filePath))
  best = max((weight for _, weight in matches), default=0)
  if (sum(weight == best for _, weight in matches) != 1 and not isText(mimeType) and filePath.is_file()
      and Mime.get_type_by_contents(str(filePath)) != mimeType and Mime.is_text_file(str(filePath))):
    return Mime.text
  if mimeType == Mime.octet_stream and filePath.is_file() and bomEncoding(filePath):       # e.g. UTF-16 text
    return Mime.text
  return mimeType


def findExtractor(filePath:Path, addOnPath:Path) -> tuple[Path, str]:
  """Extractor for a file: by its extension, else by the extensions of its file type, else this fallback
  - e.g. 'photo.jpg' -> image/jpeg -> '*.jpeg' -> extractor_jpeg.py; a PNG without extension -> extractor_png.py
  Args:
    filePath (Path): full path file name; the content is read only if the name does not decide the type
    addOnPath (Path): directory with the extractor_*.py add-ons
  Returns:
    tuple: directory and file name of the extractor
  """
  pyFile = f'extractor_{filePath.suffix[1:].lower()}.py'
  if (addOnPath/pyFile).is_file():
    return addOnPath, pyFile
  mimeType = getType(filePath)
  globs = sorted(Mime.globs.allglobs.get(mimeType, ()), key=lambda i: (-i[0], i[1]))
  for _, pattern, _ in globs:
    pyFile = f'extractor_{pattern[2:].lower()}.py'
    if pattern.startswith('*.') and (addOnPath/pyFile).is_file():
      return addOnPath, pyFile
  return Path(__file__).parent, 'extractor_fallback.py'


def use(filePath:Path, style:dict[str,Any], saveFigure:Any) -> dict[str,Any]:
  """
  Args:
    filePath (Path): full path file name
    style    (dict): style, not used: the fallback has no recipes
    saveFigure (Any): callback used to save an extracted figure
  Returns:
    dict: containing image or content, metaVendor, metaUser, style
  """
  filePath = Path(filePath)
  # ponytail: pyxdg's checking order skips the longest-glob rule and checks low-priority magic first;
  #   modama's mime.py fixes both, if wrong types show up
  mimeType = getType(filePath)
  with open(DATABASE/'mime'/'comments', encoding='utf-8') as fIn:
    names = dict(line.rstrip('\n').split('\t', 1) for line in fIn)
  fileStat = filePath.stat()
  metaVendor = {'MIME type':str(mimeType), 'file type':names.get(str(mimeType), 'unknown'),
                'file size [bytes]':fileStat.st_size,
                'modified at':datetime.fromtimestamp(fileStat.st_mtime, tz=timezone.utc).isoformat()}
  try:
    image: Image.Image|None = Image.open(filePath) if mimeType.media == 'image' else None
    if image is not None:
      image.load()                       # Pillow opens lazily: e.g. WMF, EMF open, but load only on Windows
  except OSError:                                        # Pillow cannot read all images, e.g. SVG, camera raw
    image = None
  if image is not None:
    metaVendor |= {'width [px]':image.size[0], 'height [px]':image.size[1], 'mode':image.mode,
                   'frames':getattr(image, 'n_frames', 1)}
    metaVendor |= {k:v for k,v in image.info.items() if isinstance(k, str) and isinstance(v, (str, int, float))}
    image = image.convert('RGBA')
    saveFigure(image.convert('RGB'))                                                       # JPEG has no alpha
    image.thumbnail((MAX_SIZE, MAX_SIZE))
    figfile = BytesIO()
    image.save(figfile, format='PNG')
    return {'image':f'data:image/png;base64,{base64.b64encode(figfile.getvalue()).decode()}',
            'style':{'main':'-/image'}, 'metaVendor':metaVendor, 'metaUser':{}}
  # if text
  if isText(mimeType):
    with open(filePath, encoding=bomEncoding(filePath) or 'utf-8', errors='replace') as fIn:
      content = f'```\n{fIn.read(MAX_CONTENT)}\n```'
    return {'content':content, 'style':{'main':'-/text'}, 'metaVendor':metaVendor, 'metaUser':{}}
  # others
  return {'content':f'{metaVendor["file type"]}, {fileStat.st_size:,} bytes', 'style':{'main':'-/binary'},
          'metaVendor':metaVendor, 'metaUser':{}}
