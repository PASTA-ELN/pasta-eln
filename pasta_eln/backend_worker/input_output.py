"""Input and output functions towards the ELN file format"""
import copy
import json
import logging
import shutil
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile
import requests
from anytree import Node, PreOrderIter
from pasta_eln import __version__, minisign
from ..constants import DIR_META_FILE
from ..text_tools.handle_dictionaries import flatten, isDocID
from ..text_tools.html2markdown import html2markdown
from ..text_tools.string_changes import camelCase
from .backend import Backend
from .extractor import sha256File
from .html_string import htmlEnd, htmlStart, importantKeys

# ELN file: common between all ELNs
# - can be exported / imported generally; not a 1:1 backup (just zip it)
# - should be able to recreate the exported -> imported data (using the common addDoc)
# - externalID is the only content that cannot be recreated
#   - not sure how important this information is: different groups have different externalIDs
#   - if every it becomes important: just add json (that maps identifier to externalID) as additional file

# Idea: ELN from other vendor -> import -> export: should be the same
# - not because some information is added (pasta's identifier)
# - some information is changed (what I understand as measurement is not the same as elab's experiment which is more a folder in pasta
# - some information is deleted (data privacy related)

# GENERAL TERMS IN ro-crate-metadata.json (None: this entry is not saved and will be recreated upon import)
pasta2json:dict[str,Any] = {
  'id'          : 'identifier',
  'branch'      : None,
  'client'      : None,
  'dateModified': 'dateModified',
  'dateCreated' : 'dateCreated',
  'name'        : 'name',
  'tags'        : 'keywords',
  'type'        : 'genre',
  'image'       : None,
  'comment'     : 'description',
  'content'     : 'text',
  '.links'      : 'mentions',
  'dataHash'    : None,
  'user'        : None,
  'externalId'  : None,
  'gui'         : None,
  'dateSync'    : None
}
json2pasta:dict[str,Any] = {v:k for k,v in pasta2json.items() if v is not None}

metadataFile = 'ro-crate-metadata.json'
PASTA_NAMES  = ('PASTA-ELN', 'PASTA ELN')                  # publisher of own ELN files; second: before v3.3.0


##########################################
###           VALIDATIONS              ###
##########################################
def validate(elnFile:ZipFile) -> bool:
  """Validate the archive structure needed by :func:`importELN`

  This is deliberately a preflight check.  Once it succeeds, the importer can
  operate on the archive and graph without repeating structural checks while
  processing individual documents
  Args:
    elnFile (ZipFile): ELN archive to validate

  Returns:
    bool: Whether the archive has the required ELN structure
  """
  maxArchiveMembers = 10_000
  maxArchiveBytes = 4 * 1024**3
  archiveInfo = elnFile.infolist()
  if len(archiveInfo) > maxArchiveMembers:
    logging.error('eln file contains more than %s archive members. Cannot process',
                  maxArchiveMembers)
    return False
  archiveBytes = sum(info.file_size for info in archiveInfo)
  if archiveBytes > maxArchiveBytes:
    logging.error('eln file expands beyond %s bytes. Cannot process', maxArchiveBytes)
    return False

  def fail(message:str) -> bool:
    """Log an archive validation error and report that validation failed

    Args:
      message (str): Human-readable explanation of the invalid archive condition

    Returns:
      bool: Always ``False``, allowing the caller to return the failure directly
    """
    logging.error(message)
    return False

  entriesOutsideRoot:set[str] = set()
  rootFolders:set[str] = set()
  for entry in elnFile.infolist():
    path = PurePosixPath(entry.filename)
    if (not path.parts or path.is_absolute() or '..' in path.parts or
        (len(path.parts) == 1 and not entry.is_dir())):
      entriesOutsideRoot.add(entry.filename)
    else:
      rootFolders.add(path.parts[0])
  if entriesOutsideRoot:
    return fail(f'ELN archive entries are outside the root folder: {sorted(entriesOutsideRoot)}')
  if len(rootFolders) != 1:
    return fail(f'ELN archive must contain exactly one root folder: {sorted(rootFolders)}')

  dirName = next(iter(rootFolders))
  metadataPath = f'{dirName}/{metadataFile}'
  if metadataPath not in elnFile.namelist():
    return fail('The RO-Crate metadata file is missing.')
  try:
    graph = json.loads(elnFile.read(metadataPath))['@graph']
  except (KeyError, TypeError, ValueError):
    logging.error('Cannot read RO-Crate metadata', exc_info=True)
    return False
  if (not isinstance(graph, list) or
      not all(isinstance(node, dict) and isinstance(node.get('@id'), str) and
              (isinstance(node.get('@type'), str) or
               (isinstance(node.get('@type'), list) and node['@type'] and
                all(isinstance(nodeType, str) for nodeType in node['@type'])))
              for node in graph)):
    return fail('RO-Crate metadata contains an invalid graph')

  nodeIDs = [node['@id'] for node in graph]
  if len(nodeIDs) != len(set(nodeIDs)):
    return fail('RO-Crate metadata contains duplicate node IDs')
  metadataNodes = [node for node in graph if node['@id'].endswith(metadataFile)]
  rootNodes = [node for node in graph if node['@id'] == './']
  if len(metadataNodes) != 1 or len(rootNodes) != 1:
    return fail('RO-Crate metadata node or root node is missing or ambiguous')
  if not isinstance(rootNodes[0].get('hasPart', []), list):
    return fail('RO-Crate root node has an invalid hasPart value')
  for node in graph:
    children = node.get('hasPart', [])
    if not isinstance(children, list) or any(
        not isinstance(child, dict) or not isinstance(child.get('@id'), str) or
        child['@id'] not in nodeIDs for child in children):
      return fail(f"RO-Crate node {node['@id']} has invalid child references")

  publisher = metadataNodes[0].get('sdPublisher')
  if publisher is not None:
    if not isinstance(publisher, dict):
      return fail('RO-Crate publisher metadata is not an object')
    if 'name' not in publisher and publisher.get('@id') not in nodeIDs:
      return fail('RO-Crate publisher metadata references a missing node')
  return True


##########################################
###               IMPORT               ###
##########################################

def importELN(backend:Backend, elnFileName:str, projID:str) -> tuple[str,dict[str,Any]]:
  '''
  import ELN file from other ELN or from PASTA

  Args:
    backend (backend): backend
    elnFileName (str): name of file
    projID (str): project to import data into

  Returns:
    str: success message, statistics
  '''
  elnName = ''
  statistics:dict[str,Any] = {}
  try:
    elnFile = ZipFile(elnFileName, 'r', compression=ZIP_DEFLATED)
  except Exception as error:
    logging.error('Cannot open import archive %s', elnFileName, exc_info=True)
    return f'Cannot open ELN archive: {error}', statistics
  with elnFile:
    if not validate(elnFile):
      return 'RO-Crate is invalid and cannot be processed.', {}
    files = elnFile.namelist()
    dirName=Path(files[0]).parts[0]
    statistics['num. files'] = len([i for i in files if Path(i).parent!=Path(dirName)])
    graph = json.loads(elnFile.read(f'{dirName}/{metadataFile}'))['@graph']
    listAllTypes = [i['@type'] for i in graph if isinstance(i['@type'],str)]
    statistics['types'] = {i:listAllTypes.count(i) for i in listAllTypes}

    #find information from master node
    rocrateNode = [i for i in graph if i['@id'].endswith(metadataFile)][0]
    if 'sdPublisher' in rocrateNode:
      publisherNode = rocrateNode['sdPublisher']
      if 'name' not in publisherNode:
        publisherNode = [i for i in graph if i['@id'] == publisherNode['@id']][0]
      elnName = publisherNode['name']
    logging.info('Import %s', elnName)
    if not projID:
      return 'Cannot import a non-PASTA-ELN file as a project.',{}
    try:
      backend.changeHierarchy(projID)
    except Exception as error:
      logging.error('Cannot open import destination %s', projID, exc_info=True)
      return f'Cannot open import destination: {error}', {}
    childrenStack = [0]
    mainNode = [i for i in graph if i['@id']=='./'][0]
    # clean subchildren from mainNode: see https://github.com/TheELNConsortium/TheELNFileFormat/issues/98
    parentNodes = {i['@id'] for i in mainNode['hasPart']}
    for nodeAny in graph:
      if nodeAny['@id']=='./':
        continue
      children = {i['@id'] for i in nodeAny.get('hasPart',[])}
      parentNodes = parentNodes.difference(children)
    mainNode['hasPart'] = [{'@id':i} for i in parentNodes]

    ################
    # subfunctions #
    ################
    def json2pastaFunction(inputData:dict[str,Any]) -> tuple[dict[str,Any], str, list[Any], str]:
      """
      convert json data to pastaStyle
        - clean all the @id, @type

      Args:
        inputData (dict): input data in document

      Returns:
        dict: output data as document
        str: id in eln=path in zip file
        list: list of children
        str: data or dataset
      """
      doc = {}
      elnID = inputData['@id'][2:] if inputData['@id'][:2]=='./' else inputData['@id']
      children = inputData.pop('hasPart') if 'hasPart' in inputData else []
      rawDataType = inputData['@type']
      dataType = rawDataType if isinstance(rawDataType, str) else rawDataType[0]
      encodingFormat = ''
      for key, value in inputData.items():
        if key in ['@id','@type','hasPart','author','contentSize', 'sha256']:
          continue
        if key in json2pasta:                                                           #use known translation
          doc[json2pasta[key]] = value
        elif key == 'encodingFormat':
          encodingFormat = inputData[key]
        elif value:                                                 #keep name, only prevent causes for errors
          doc[f'.{key}'] = value
      # change into Pasta's native format
      if 'comment' in doc and doc['comment'] in (doc.get('name'), inputData['@id']):
        del doc['comment']
      if isinstance(doc.get('comment',''), (dict,list)):
        if isinstance(doc['comment'], dict):
          doc['comment'] = [doc['comment']]
        doc['comment'] = '\n\n'.join([i['text'] for i in doc['comment']])
      if '.comment' in doc:
        doc['comment'] = doc.get('comment','') + \
                         '\n\n'.join(['']+[f'{i["dateCreated"]}:\n{i["text"]}' for i in doc.pop('.comment')])
      if encodingFormat=='text/html':
        if 'comment' in doc:
          doc['comment'] = html2markdown(doc['comment'])
        if 'content' in doc:
          doc['content'] = html2markdown(doc['content'])
      if 'tags' in doc:
        doc['tags'] = [i.strip() for i in doc['tags'].split(',')]
      else:
        doc['tags'] = []
      if 'id' in doc:
        doc['.oldIdentifier'] = doc.pop('id')
      doc['.elnIdentifier'] = elnID
      if (children and ('type' not in doc or doc['type']!='x1')):
        doc['type'] = 'x1'
      if 'type' not in doc:
        doc['type'] = ''
      if doc['type']=='folder':
        doc['type'] = 'x1'
      # change .variable measured into pastaSystem
      variableMeasured = doc.pop('.variableMeasured',[])
      if variableMeasured is not None:
        for data in variableMeasured:
          propertyID = data['propertyID'] if '.' in data['propertyID'] and ' ' not in data['propertyID'] else f"imported.{camelCase(data['propertyID'])}"
          # print('propertyID', propertyID, elnName)
          doc[propertyID] = (data['value'], data.get('unitText',''), data.get('description',''), data.get('identifier',''))
      # final cleaning
      for key, value in doc.items():
        if isinstance(value, list) and len(value)>0 and isinstance(value[0], dict):
          newValue = []
          for item in copy.deepcopy(value):
            del item['@id']
            del item['@type']
            newValue.append(item)
          if len(newValue)==1:
            newValue = newValue[0]
          doc[key] = newValue
        elif isinstance(value, dict):
          for keyI in list(value.keys()):
            if keyI.startswith('@'):
              newKey = keyI[1:]
              newKey = 'imported_'+newKey if newKey in ['id','type','branch'] else newKey
              value[newKey] = value.pop(keyI)
      # print(f'Node becomes: {json.dumps(doc, indent=2)}')
      return doc, elnID, children, dataType


    def processPart(part:dict[str,str]) -> int:
      """
      recursive function call to process this node

      Args:
        part (dict): dictionary containing this data content

      Returns:
        int: number of documents added
      """
      addedDocs = 1
      # print('\nProcess: '+part['@id'])
      # find next node to process
      docS = [i for i in graph if i['@id']==part['@id']]
      # pull all subentries (variableMeasured, comments, ...) into this dict: do not pull hasPart-entries in
      keys = [k for k,v in docS[0].items() if k!='hasPart' and (isinstance(v,dict) or (isinstance(v,list) and len(v)>0 and isinstance(v[0], dict)))]
      for key in keys:
        value = docS[0].get(key, [])
        if isinstance(value, list):
          items = [i['@id'] for i in value]
        else:
          items = [value['@id']]
        # print(f'Replace {key} -entries using ids: {items}')
        try:
          docS[0][key] = [ [j for j in graph if j['@id']==i][0] for i in items]
        except IndexError:
          # Causes for exception
          # - @id is a link to external IRI (http...). Hence it is not in the file
          # - the graph is not fully flattened: @id is in a leaf of a node but not a separate note
          docS[0][key] = value
          logging.warning('Could not replace %s-entries using ids: %s', key, items)
      # convert to Pasta's style
      doc, elnID, children, dataType = json2pastaFunction(docS[0])
      if (elnName in PASTA_NAMES and elnID.startswith('http') and ':/' in elnID) or backend.cwd is None:
        fullPath = None
      else:
        fullPath = backend.basePath/backend.cwd/elnID.split('/')[-1]
      # Copy file onto hard disk
      archivePath = f'{dirName}/{elnID}'
      if fullPath is not None and dataType.lower() == 'file' and archivePath in elnFile.namelist() and \
                                  not [i for i in elnFile.infolist() if archivePath == i.filename][0].is_dir():
        idx = 1
        while fullPath.exists():                                                      # never overwrite a file
          fullPath = fullPath.with_name(f'{PurePosixPath(elnID).stem}_{idx}{PurePosixPath(elnID).suffix}')
          idx += 1
        if doc['name'] == PurePosixPath(elnID).name:
          doc['name'] = fullPath.name
        doc['branch'] = [{'path':fullPath.relative_to(backend.basePath).as_posix(), 'show':[]}]# item can have other name
        with elnFile.open(archivePath) as source, open(fullPath, 'wb') as target:
          shutil.copyfileobj(source, target)
      # FOR ALL ELNs
      if elnName in PASTA_NAMES:
        docType = doc['type']
      else:
        if dataType.lower()=='dataset':
          docType = 'x0' if not projID and len(elnID.split('/'))==0 else 'x1'
        else:
          docType = ''
      if docType=='x0':
        backend.hierStack = []
      childrenStack[-1] += 1
      doc['childNum'] = childrenStack[-1]
      qrCodes = [v[0] for k,v in doc.items() if 'qrCodes.' in k]
      doc = {k:v for k,v in doc.items() if 'qrCodes.' not in k}
      doc['qrCodes'] = qrCodes
      # print(f'Want to add doc:{doc} with type:{docType} and cwd:{backend.cwd}')
      docID = backend.addData(docType, doc)['id']
      if docID[0]=='x' and backend.cwd is not None:
        backend.changeHierarchy(docID)
        childrenStack.append(0)
        (backend.basePath/backend.cwd/DIR_META_FILE).write_text(
          json.dumps(backend.db.getDoc(docID), ensure_ascii=False), encoding='utf-8')
        # children, aka recursive part
        for child in children:
          if child['@id'].endswith('/metadata.json') or child['@id'].endswith('_metadata.json'):#skip own metadata
            continue
          addedDocs += processPart(child)
        backend.changeHierarchy(None)
        childrenStack.pop()
      return addedDocs

    ######################
    #main function
    #iteratively go through list
    addedDocuments = 0
    for part in mainNode['hasPart']:
      addedDocuments += processPart(part)
  #return to home stack and path
  backend.cwd = Path(backend.basePath)
  backend.hierStack = []
  return f'Success: imported {str(addedDocuments)} items from file {elnFileName} from ELN {elnName}', statistics




def docTypesToGraph(cursor:Any, docTypes:set[str]) -> list[dict[str,Any]]:
  """ DocTypes as contextual entities of an ELN file: not in hasPart, hence not imported as items

  Args:
    cursor (sqlite3.Cursor): cursor of the database
    docTypes (set): docTypes of the exported items; their parent types are added since subtypes inherit fields

  Returns:
    list: DefinedTermSet node per docType, DefinedTerm node per field, PropertyValue nodes for the settings
  """
  nodes:list[dict[str,Any]] = []
  knownDocTypes = {row[0]:row[1:] for row in
                cursor.execute('SELECT docType, PURL, title, icon, shortcut, view FROM docTypes').fetchall()}
  definitions = {row[0]:row[1:] for row in
                 cursor.execute('SELECT key, long, PURL FROM definitions').fetchall()}
  # settings without schema.org property (icon, shortcut, view, list) are PropertyValue nodes
  allDocTypes = {'/'.join(i.split('/')[:depth]) for i in docTypes for depth in range(1, i.count('/')+2)}
  for docType in sorted(i for i in allDocTypes.intersection(knownDocTypes) if not i.startswith('x')):
    purl, title, icon, shortcut, view = knownDocTypes[docType]
    typeID = f'#itemtype-{docType}'
    fieldRefs = []
    for group, name, unit, mandatory, choices in cursor.execute('SELECT class, name, unit, mandatory, list '
        'FROM docTypeSchema WHERE docType=? ORDER BY class, CAST(idx AS INTEGER)', (docType,)).fetchall():
      longText, fieldPURL = definitions.get(f'{group}.{name}', ('', ''))
      fieldID = f'{typeID}/{group}.{name}'.replace(' ','_')
      fieldSettings = {'list':choices} if choices else {}
      nodes += [{'@id':f'{fieldID}#{k}', '@type':'PropertyValue', 'propertyID':k, 'name':k, 'value':v}
                for k, v in fieldSettings.items()]
      field = {'@id':fieldID, '@type':'DefinedTerm', 'termCode':f'{group}.{name}', 'name':name,
               'description':longText, 'unitText':unit, 'valueRequired':mandatory=='T', 'sameAs':fieldPURL,
               'inDefinedTermSet':{'@id':typeID},
               'additionalProperty':[{'@id':f'{fieldID}#{k}'} for k in fieldSettings]}
      nodes.append({k:v for k,v in field.items() if v})
      fieldRefs.append({'@id':fieldID})
    typeSettings = {k:v for k, v in {'icon':icon, 'shortcut':shortcut, 'view':view}.items() if v}
    nodes += [{'@id':f'{typeID}#{k}', '@type':'PropertyValue', 'propertyID':k, 'name':k, 'value':v}
              for k, v in typeSettings.items()]
    docTypeNode = {'@id':typeID, '@type':'DefinedTermSet', 'identifier':docType, 'name':title, 'sameAs':purl,
                'hasDefinedTerm':fieldRefs, 'additionalProperty':[{'@id':f'{typeID}#{k}'} for k in typeSettings]}
    nodes.append({k:v for k,v in docTypeNode.items() if v})
  return nodes


##########################################
###               EXPORT               ###
##########################################

def exportELN(backend:Backend, projectIDs:list[str], fileName:str, dTypes:list[str], verbose:bool=False,
              docIDs:list[str] | None=None, extraDocTypes:list[str] | None=None) -> str:
  """
  export eln to file; it includes the docTypes of the exported items

  Args:
    backend (backend): PASTA backend instance
    projectIDs (list): list of docIds of projects
    fileName (str): fileName which to use for saving
    dTypes (list): list of strings which should be included in the output, alongside folders x0 & x1
    verbose (bool): verbose
    docIDs (list): items that are exported directly, without their project
    extraDocTypes (list): docTypes that are exported in addition to those of the exported items

  Returns:
    str: report of exportation
  """
  # Initialize variables
  fileName = fileName if fileName.endswith('.eln') else f'{fileName}.eln'
  logging.info('Create eln file %s',fileName)
  dirNameGlobal = fileName.split('/')[-1][:-4]
  with ZipFile(fileName, 'w', compression=ZIP_DEFLATED) as elnFile:
    graph: list[dict[str,Any]] = []
    exportedDocTypes = set(extraDocTypes or [])
    dirNameProject = ''                                       # items exported without project are at the root

    def mkDirectory(path:str) -> None:
      """ create directory in zip file

      Args:
        path (str): path to create
      """
      if path.startswith('./'):
        fullPath = f'{dirNameGlobal}/{path[2:]}'
      else:
        fullPath = f'{dirNameGlobal}/{path}'
      elnFile.mkdir(fullPath)

    def processNode(node:Node) -> str:
      """
      Recursive function to translate the hierarchical node into a tree-node

      Args:
        node (Anytree.Node): anytree node with properties
      Returns:
        str: tree node id
      """
      # create node properties
      docDB = backend.db.getDoc(node.id)
      docELN:dict[str,Any] = {'encodingFormat': 'text/markdown'}
      docSupp = {}
      for key, value in docDB.items():
        if key in pasta2json:
          if pasta2json[key] is not None:
            docELN[pasta2json[key]] = value
        else:
          docSupp[key] = value
      # clean individual entries of docELN
      if 'keywords' in docELN:
        docELN['keywords'] = ','.join(docELN['keywords'])
      if docELN['genre'][0] == '-':
        del docELN['genre']
      elif docELN['genre'][0][0]=='x':
        docELN['genre'] = 'folder'
      else:
        docELN['genre'] = '/'.join(docELN['genre'])
      docELN = {k:v for k,v in docELN.items() if v}
      # include children, hasPart
      hasPart = []
      if (node.docType[0] not in dTypes) and node.docType[0][0]!='x':
        return ''
      exportedDocTypes.add('/'.join(docDB['type']))
      for child in node.children:
        res = processNode(child)
        if res:
          hasPart.append(res)
      if node.docType[0][0]=='x' and hasPart:
        docELN['hasPart'] = [{'@id':i} for i in hasPart]
      # include path and @id
      if docDB['type'][0] == 'x0' or node.parent is None:
        branch   = docDB['branch'][0]
      else:
        branch   = [i for i in docDB['branch'] if node.parent.id in i['stack']][0]
      path =  f"{branch['path']}/" if docDB['type'][0][0]=='x' else branch['path']
      if path is None:
        path = f"{dirNameProject}/{docDB['id']}".lstrip('/')
      if path.startswith('http'):
        docELN['@id'] = path
        docELN['url'] = path
      else:
        docELN['@id'] = f'./{path}'
      # include content size, etc
      fullPath = backend.basePath/path
      if path is not None and fullPath.exists() and fullPath.is_file():
        docELN['sha256'], size = sha256File(fullPath)
        docELN['contentSize'] = str(size)
        # copy data-files
        elnFile.write(str(fullPath), f'{dirNameGlobal}/{path}')
        docELN['@type'] = 'File'
      elif path is not None and fullPath.exists() and fullPath.is_dir():
        mkDirectory(docELN['@id'][:-1])
        docELN['@type'] = 'Dataset'
      elif path.startswith('http'):
        dataHash, size = sha256File(Path(path))
        if dataHash:
          docELN['sdDatePublished'] = datetime.now().isoformat()
          docELN['contentSize'] = str(size)
          docELN['sha256']      = dataHash
        else:
          logging.info('Could not get file %s', path)
        docELN['@type'] = 'File'
      elif '@type' not in docELN:                                                        #samples will be here
        docELN['@type'] = 'Dataset'
        docELN['@id'] = docELN['@id'] if docELN['@id'].endswith('/') else f"{docELN['@id']}/"
        mkDirectory(docELN['@id'][:-1])
      if docELN['@type'] == 'Dataset':                                           #list contents, even if empty
        docELN.setdefault('hasPart', [])
      # move docSupp into separate nodes
      variableMeasuredIDs = []
      for kObject, v in flatten(docSupp).items():
        propertyValueID = f"#{docELN['@id'].removeprefix('./')}_{kObject}".replace(' ','_')
        name = ' \u2192 '.join([i.replace('_','').replace('-','').capitalize() for i in str(kObject).split('.')])
        varMeasured = {'value':v, 'propertyID':kObject, 'name':name, '@type': 'PropertyValue','@id':propertyValueID}
        if isinstance(v, tuple):
          varMeasured['value'] = v[0]
          if v[1]:
            varMeasured['unitText'] = v[1]
          if v[2]:
            varMeasured['description'] = v[2]
          if v[3]:
            varMeasured['identifier'] = v[3]
        graph.append(varMeasured)
        variableMeasuredIDs.append({'@id':propertyValueID})
      if variableMeasuredIDs:
        docELN['variableMeasured'] = variableMeasuredIDs
      graph.append(docELN)
      return docELN['@id']


    def createNodeHTML(node:dict[str,Any]) -> str:
      """
      create HTML representation of a node
      Args:
        node (dict): node to represent

      Returns:
        str: HTML representation
      """
      output = '<h3 id="{i}">{n} ({t})</h3>\n'.format(i=node['@id'],n=node.get('name',node['@id']),# pylint: disable=consider-using-f-string
                                                      t=node['@type'])
      output += '<table>\n<colgroup><col style="width: 300px;"><col></colgroup>\n<tbody>'
      for key in importantKeys:
        if key not in node:
          continue
        value = node[key]
        if key == 'hasPart':
          value = ', <br>'.join(['<a href="#{i}">{n}</a>'.format(i=node['@id'],n=node.get('name',node['@id']))# pylint: disable=consider-using-f-string
                                 for i in value])
        if key == 'identifier':
          if isinstance(value, str) and value.startswith('http'):
            value = f'<a href="{value}">{value}</a>'
          else:
            continue
        output += f'<tr><td>{key}</td><td>{value}</td></tr>\n'
      output += '</tbody></table>\n'
      output += '<details><summary>Details</summary>\n'
      output += '<table>\n<colgroup><col style="width: 300px;"><col></colgroup>\n<tbody>'
      for key, value in node.items():
        if key in importantKeys and key != 'identifier':
          continue
        output += f'<tr><td>{key}</td><td>{value}</td></tr>\n'
      output += '</tbody></table>\n'
      output += '</details>'
      output += '<hr>\n'
      return output


    def createHTML(graph:list[dict[str,Any]]) -> str:
      """ create HTML representation of the graph
      Args:
        graph (list): list of nodes

      Returns:
        str: HTML representation
      """
      output = createNodeHTML([i for i in graph if i['@id']=='./'][0])
      for node in graph:
        if node['@id']=='./' or node['@id'].endswith('ro-crate-metadata.json'):
          continue
        output += createNodeHTML(node)
      return htmlStart + output + htmlEnd.replace('___VERSION___', __version__).replace('___DATE___', str(datetime.now()))


    # for each project, append to graph
    masterParts = []
    hidden:set[str]       = set()
    unidentified:set[str] = set()
    for projectID in projectIDs:
      docProject = backend.db.getDoc(projectID)
      dirNameProject = docProject['branch'][0]['path']
      allHier, _  = backend.db.getHierarchy(projectID, allItems=True)#error not handled since should not occur during export
      listHier, _ = backend.db.getHierarchy(projectID, allItems=False)
      listHier = listHier or allHier                                        # hidden project: export all items
      hidden      |= {i.id for i in PreOrderIter(allHier)} - {i.id for i in PreOrderIter(listHier)}
      unidentified|= {i.id for i in PreOrderIter(listHier) if i.docType[0]=='-' and '-' not in dTypes}
      processNode(listHier)
      masterParts.append(f'./{dirNameProject}/')
    dirNameProject = ''
    for docID in docIDs or []:
      masterParts.append(processNode(Node(docID, id=docID, docType=backend.db.getDoc(docID)['type'])))

    # all items have to appear in hasPart of ./ -> masterParts are changed
    # https://github.com/TheELNConsortium/TheELNFileFormat/issues/98
    somethingChanged = True                                                                #starting condition
    nodesProcessed = set()
    while somethingChanged:
      somethingChanged = False
      for node in copy.deepcopy(masterParts):
        if node in nodesProcessed:
          continue
        nodesProcessed.add(node)
        possNodes = [i for i in graph if i['@id']==node]
        if len(possNodes)==1:
          idx = masterParts.index(node)
          variables:list[str] = []
          # variables = [i['@id'] for i in possNodes[0].get('variableMeasured',[])] #variables go not into ./
          children            = [i['@id'] for i in possNodes[0].get('hasPart',[])]
          masterParts = masterParts[:idx+1] + variables + children + masterParts[idx+1:]
          if variables or children:
            somethingChanged = True

    # FOR ALL PROJECTS
    # ------------------- create ro-crate-metadata.json header -----------------------
    index:dict[str,Any] = {}
    index['@context']= 'https://w3id.org/ro/crate/1.2/context'
    # master node ro-crate-metadata.json
    graphMaster:list[dict[str,Any]] = []
    graphMisc:list[dict[str,Any]] = [{'@id': 'https://w3id.org/ro/crate/1.2', '@type': ['CreativeWork','Profile'],
      'name': 'RO-Crate 1.2 Specification'},{'@id': 'https://purl.archive.org/purl/elnconsortium/eln-spec/1.2+20260923',
      '@type': ['CreativeWork','Profile'],'name': 'ELN-File Format 1.2+20260923 Specification'},
      {'@id': 'https://creativecommons.org/licenses/by-nc-sa/4.0/', '@type': 'CreativeWork', 'name': 'CC BY-NC-SA 4.0',
      'description': 'Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International'}]
    masterNodeInfo = {'@id': 'ro-crate-metadata.json', '@type': 'CreativeWork', 'about': {'@id': './'},
        'name': 'RO-Crate metadata descriptor',
        'conformsTo': { '@id': 'https://w3id.org/ro/crate/1.2'}, 'version': '1.0',
        'datePublished':datetime.now().isoformat(), 'dateCreated': datetime.now().isoformat(),
        'sdPublisher': {'@id': '#PASTA-ELN'}}
    graphMaster.append(masterNodeInfo)
    masterNodeInfo2 = {'@id':'#PASTA-ELN','@type': 'Organization', 'name': 'PASTA-ELN',
            'logo': 'https://raw.githubusercontent.com/PASTA-ELN/desktop/main/pasta.png',
            'slogan': 'The favorite ELN for experimental scientists',
            'url': 'https://github.com/PASTA-ELN/', 'version': __version__
    }
    graphMaster.append(masterNodeInfo2)
    authorNodes = []
    for author in backend.configuration['authors']:
      affiliationNodes = []
      for affiliation in author['organizations']:
        if affiliation.get('rorid'):
          affiliationId  = f"https://ror.org/{affiliation['rorid']}"
        else:
          affiliationId  = f"#affiliation_{affiliation['organization']}".replace(' ','_')
        if affiliationId not in [i['@id'] for i in graphMaster]:
          graphMaster.append({'@id':affiliationId, '@type':'Organization', 'name':affiliation['organization']})
        affiliationNodes.append({'@id':affiliationId})
      authorID = f"https://orcid.org/{author['orcid']}" if author['orcid'] else \
                 f"#author_{author['first']}_{author['last']}".replace(' ','_')
      person = {'@id':authorID, '@type':'Person', 'name': f"{author['first']} {author['last']}",
                'givenName': author['first'], 'familyName': author['last'], 'honorificPrefix': author['title'],
                'email': author['email'], 'worksFor': affiliationNodes}
      graphMaster.append({k:v for k,v in person.items() if v})
      authorNodes.append({'@id':authorID})
    masterNodeRoot:dict[str,Any] = {'@id': './', '@type': 'Dataset', 'hasPart': [{'@id':i} for i in masterParts],
        'name': 'Exported from PASTA-ELN', 'description': 'Exported content from PASTA-ELN',
        'conformsTo': [{'@id': 'https://w3id.org/ro/crate/1.2'},{'@id':'https://purl.archive.org/purl/elnconsortium/eln-spec/1.2+20260923'}],
        'license':{'@id': 'https://creativecommons.org/licenses/by-nc-sa/4.0/'}, 'datePublished':datetime.now().isoformat()}
    if authorNodes:
      masterNodeRoot = masterNodeRoot | {'creator': authorNodes, 'publisher': authorNodes[0]}
    graphMaster.append(masterNodeRoot)
    graphMisc += docTypesToGraph(backend.db.cursor, exportedDocTypes)                           # add docTypes

    #finalize file
    index['@graph'] = graphMaster+graph+graphMisc
    metadataJson = json.dumps(index, indent=2, ensure_ascii=False)
    elnFile.writestr(f'{dirNameGlobal}/ro-crate-metadata.json', metadataJson)
    elnFile.writestr(f'{dirNameGlobal}/ro-crate-preview.html',  createHTML(index['@graph']))
    # find nodes that could be defined
    possDefined = [(i['@id'], i['@type'],i.get('identifier','')) for i in index['@graph'] if not isDocID(i.get('identifier',''))]
    definedStr = '  -'+'\n  -'.join([str(i) for i in possDefined if i[2]!=''])
    logging.info('Defined identifiers:\n%s',definedStr)
    undefinedProperty = '  -'+'\n  -'.join([i[0] for i in possDefined if i[2]=='' and i[1]=='PropertyValue'])
    logging.info('Undefined PropertyValue identifiers:\n%s',undefinedProperty)
    undefinedNonProperty = '  -'+'\n  -'.join([i[0] for i in possDefined if i[2]=='' and i[1]!='PropertyValue' and i[0] not in ('./','ro-crate-metadata.json')])
    logging.info('Undefined NON-PropertyValue identifiers:\n%s',undefinedNonProperty)

    #sign file: optional
    if keyPair := backend.configuration.get('signingKeyPair'):
      secretKey = minisign.SecretKey.from_bytes(keyPair['secret'].encode())
      comment   = {'pubkey_url':f'https://raw.githubusercontent.com/PASTA-ELN/Signatures/main/{keyPair["id"]}.pub',
                   'name': f"{backend.configuration['authors'][0]['title']} {backend.configuration['authors'][0]['first']} {backend.configuration['authors'][0]['last']}",
                   'email': backend.configuration['authors'][0]['email'],
                   'orcid': backend.configuration['authors'][0]['orcid']}
      signature = secretKey.sign(metadataJson.encode(), trusted_comment=json.dumps(comment, ensure_ascii=False))
      elnFile.writestr(f'{dirNameGlobal}/ro-crate-metadata.json.minisig', bytes(signature).decode())
      elnFile.writestr(f'{dirNameGlobal}/ro-crate.pubkey', keyPair['public'])
  # end writing zip file

  # temporary json output
  if verbose:
    with open(f'{fileName[:-3]}json', 'w', encoding='utf-8') as fOut:
      fOut.write(metadataJson)
  omitted = ' and '.join(f'{len(ids)} {label} item(s)' for ids, label in
                         ((hidden, 'hidden'), (unidentified, 'unidentified')) if ids)
  numDocTypes = sum(i['@type']=='DefinedTermSet' for i in graphMisc)
  return f'Success: exported {len(graph)} nodes and {numDocTypes} item types into file {fileName}. '\
    'Count of defined nodes: {n1}, count of undefined properties: {n2}, count of undefined others: {n3}'.format(
    n1=len(definedStr.split('\n')),
    n2=len(undefinedProperty.split('\n')),
    n3=len(undefinedNonProperty.split('\n'))) + (f'\n\n{omitted} were not exported.' if omitted else '')


def validateSignature(fileName:str) -> bool:
  """ Test if signature is valid

  Args:
    fileName (str): file name to test against

  Returns:
    bool: success / failure of test
  """
  logging.info('Test signature of %s', fileName)
  with ZipFile(fileName, 'r', compression=ZIP_DEFLATED) as elnFile:
    metadataJsonFile = [i for i in elnFile.namelist() if i.endswith(metadataFile)][0]
    with elnFile.open(metadataJsonFile) as fIn:
      metadataData = fIn.read()
    dirName          = metadataJsonFile.split('/')[0]
    signatureFile    = f'{dirName}/{metadataFile}.minisig'
    with elnFile.open(signatureFile) as fIn:
      signature = minisign.Signature.from_bytes(fIn.read())
    publicKeyFile    = f'{dirName}/ro-crate.pubkey'
    with elnFile.open(publicKeyFile) as fIn:
      publicKey = minisign.PublicKey.from_bytes(fIn.read())
    try:
      publicKey.verify(metadataData, signature)
      if 'pubkey_url' in signature.trusted_comment:
        path = json.loads(signature.trusted_comment)['pubkey_url']
        response = requests.get(path, timeout=10)
        if response.ok:
          pubKeyRemote = response.content.strip()
          if pubKeyRemote.decode() == str(bytes(publicKey))[2:-1]:
            logging.info('Success: remote and local key match')
          else:
            logging.error('remote and local key differ', exc_info=True)
            raise minisign.VerifyError
      logging.info('Signature is acceptable:\n%s',
            json.dumps(json.loads(signature.trusted_comment), indent=2, ensure_ascii=False))
      return True
    except minisign.VerifyError:
      logging.error('VERIFICATION', exc_info=True)
    return False
