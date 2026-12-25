""" Python Backend: all operations with the filesystem are here """
import fnmatch
import json
import logging
import os
import re
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib import request
from ..configuration_file import getConfiguration
from ..constants import DIR_META_FILE
from ..text_tools.handle_dictionaries import diffDicts, fillDocBeforeCreate
from ..text_tools.string_changes import camelCase, createDirName, outputString
from .extractor import ExtractorManager, isPastaExport, sha256File
from .mixin_cli import CliMixin
from .sqlite import SqlLiteDB


class Backend(CliMixin):
  """
  PYTHON BACKEND
  """

  def __init__(self, projectGroupName:str|None='') -> None:
    """
    open server and define database

    Args:
      projectGroupName (str | None): project group to load; ``None`` creates an uninitialized backend for
        ``BackendWorker`` to initialize with GUI-supplied configuration
    """
    #initialize basic values
    self.configuration: dict[str, Any] = {}
    self.projectGroup           = ''
    self.hierStack:list[str]    = []
    self.basePath               = Path()
    self.cwd:Path | None        = Path('.')
    self.addOnPath              = Path()
    self.userID                 = ''
    self.dbRaw: SqlLiteDB|None  = None
    if projectGroupName is not None:
      configuration, projectGroupName = getConfiguration(projectGroupName)       # get configuration from file
      self.initialize(configuration, projectGroupName)


  @property
  def db(self) -> SqlLiteDB:
    """ Allow default access while allowing for dbRaw = None
      Returns:
        SqlLiteDB: Initialized SQLite database instance
    """
    if self.dbRaw is None:
      raise RuntimeError('Backend is not initialized')
    return self.dbRaw


  def initialize(self, configuration:dict[str,Any]={}, projectGroupName:str='', allowMigration:bool=False) -> None:
    """
    initialize or reinitialize server and define database

    Args:
        configuration (dict): configuration dictionary with database and other settings
        projectGroupName (string): name of configuration / project-group used; if not given, use the one defined by 'defaultProjectGroup' in config file
        allowMigration (bool): the user agreed to upgrade an old database
    """
    self.configuration = configuration
    self.projectGroup = projectGroupName
    confProjectGroup = self.configuration['projectGroups'][self.projectGroup]
    # directories
    #    self.basePath (root of directory tree) is root of all projects
    #    self.cwd changes during program but is similarly the full path from root
    self.basePath   = Path(confProjectGroup['local']['path'])
    self.cwd        = Path(confProjectGroup['local']['path'])
    self.addOnPath  = Path(confProjectGroup['addOnDir'])
    if str(self.addOnPath) not in sys.path:
      sys.path.insert(0, str(self.addOnPath))                                       # allow add-ons to backend
    # decipher miscellaneous configuration and store
    self.userID   = self.configuration['userID']
    # start database
    self.dbRaw = SqlLiteDB(basePath=self.basePath, allowMigration=allowMigration)
    self.extractors = ExtractorManager(self.basePath, self.addOnPath, self.configuration['GUI']['maxExtractionDuration'],
                                       self.configuration['GUI']['maxExtractionMetadataSize'], self.db.dataHierarchy)
    # internal hierarchy structure
    self.hierStack = []
    return


  def exit(self) -> None:
    """
    Shutting down things
    """
    self.db.exit()
    self.dbRaw = None
    return


  ######################################################
  ### Change in database
  ######################################################
  def editData(self, doc:dict[str,Any]) -> None:
    """
    Edit data from Form by wrapping addData

    Args:
      doc (dict): dict to save
    """
    if doc['branch'][0]['path'] is None:
      self.cwd     = None
    else:
      self.cwd     = self.basePath/doc['branch'][0]['path']
    self.hierStack = doc['branch'][0]['stack']+[doc['id']]
    doc['childNum']= doc['branch'][0]['child']
    doc = self.addData('-edit-', doc, runExtractors=False)
    if doc['id'].startswith('x'):
      pathStr = '' if self.cwd is None else self.cwd.relative_to(self.basePath).as_posix()
      self.db.updateChildrenOfParentsChanges(pathStr, doc['branch'][0]['path'], '/'.join(self.hierStack),'')
    self.cwd = self.basePath                                              #reset to sensible before continuing
    self.hierStack = []
    return


  def addData(self, docType:str, doc:dict[str,Any], hierStack:list[str]=[], localCopy:bool=False,
              forceNewImage:bool=False, runExtractors:bool=True) -> dict[str,Any]:
    """
    Save doc to database, also after edit

    Args:
        docType (string): docType to be stored, subtypes are / separated; or '-edit-'
        doc (dict): to be stored
        hierStack (list): hierStack from external functions
        localCopy (bool): copy a remote file to local version
        forceNewImage (bool): create new image in any case
        runExtractors (bool): run extractor unless doc already contains extractor output

    Returns:
        str: docID, empty string if failure
    """
    doc['user']  = self.userID
    childNum     = doc.pop('childNum',None)
    path         = None
    oldPath      = None
    operation    = 'c'                                                               #operation of branch/path
    if docType == '-edit-':
      edit = True
      if 'type' not in doc:
        doc['type'] = [f'x{len(self.hierStack)}']
      if not hierStack:
        hierStack = self.hierStack
      if 'id' not in doc:
        doc['id'] = hierStack[-1]
      if len(hierStack)>0 and doc['type'][0][0]=='x':
        hierStack  = hierStack[:-1]
        oldPath    =  doc['branch'][0]['path']
      elif 'branch' in doc:
        hierStack   = doc['branch'][0]['stack']
    else:                                                                                             #new doc
      edit = False
      doc['type'] = docType.split('/')
      if len(hierStack) == 0 or any(s == '' for s in hierStack):
        hierStack = self.hierStack
    logging.debug('Add/edit data in cwd:%s with stack:%s and name: %s and type: %s and edit: %s',self.cwd, hierStack, doc['name'], doc['type'], edit)
    # collect structure-doc and prepare
    if doc['type'][0] and doc['type'][0][0]=='x' and doc['type'][0]!='x0' and childNum is None:
      #should not have childnumber in other cases
      view = self.db.getView('viewHierarchy/viewHierarchyAll', startKey='/'.join(hierStack)+'/')# incl. hidden folders
      childNum = max((item['value'][0] for item in view if item['value'][1][0][0]=='x' and
                      item['key'].split('/')[:-1]==hierStack), default=-1) + 1

    # find path name on local file system; name can be anything
    if self.cwd is not None and 'name' in doc:
      if doc['type'][0] and doc['type'][0][0]=='x':
        #project, step, task
        if doc['type'][0]=='x0':
          childNum = 0
        #parentDir
        #  edit: cwd of the project/step/task: remove last directory from cwd (since cwd contains a / at end: remove two)
        #  new: below the current project/step/task
        parentDirectory = self.cwd.parent if edit else self.cwd
        operation = 'u'
        path = parentDirectory/createDirName(doc, childNum, parentDirectory, self.basePath)#update,or create (if new doc, update ignored anyhow)
      else:
        #measurement, sample, procedure
        dataHash = '' if edit else doc.get('dataHash', '')          # new doc: reuse hash from scan, no rehash
        if '://' in doc['name']:                                                                 #make up name
          if localCopy:
            baseName  = Path(doc['name']).stem
            extension = Path(doc['name']).suffix
            path = self.cwd/(camelCase(baseName)+extension)
            try:
              request.urlretrieve(doc['name'], path)
              doc['name'] = camelCase(baseName)+extension
            except OSError:                                                       # download failed: keep link
              path = Path(doc['name'])
          else:
            path = Path(doc['name'])
            dataHash = sha256File(path)[0]
            if not dataHash:
              logging.error('bad01: fetch remote content failed. Data not added: %s', doc['name'])
              return {'id':''}
        elif doc['name']!='' and (self.basePath/doc['name']).is_file():                          # file exists
          path = self.basePath/doc['name']
          doc['name'] = Path(doc['name']).name
        elif doc['name']!='' and (self.cwd/doc['name']).is_file():                               # file exists
          path = self.cwd/doc['name']
        elif 'branch' in doc:
          if len(doc['branch'])==1:
            if doc['branch'][0]['path'] is not None and (self.basePath/doc['branch'][0]['path']).is_file():
              path = self.basePath/doc['branch'][0]['path']
          else:
            logging.warning('backend - known issue: add/edit document with multiple branches %s.', doc['id'])
            # I might change the wrong one if I change the branch, but there is nothing in table that can distinguish which branch to change
        else:                                                                                   # make up name
          dataHash = '-'
        if dataHash!='-' and path is not None:
          if dataHash == '':
            dataHash = sha256File(path)[0]
          view = self.db.getView('viewIdentify/viewDataHash', dataHash)
          if (len(view)==0 or forceNewImage) and runExtractors:       #measurement not in database: create doc
            self.extractors.use(path, dataHash, doc)                                     #create image/content
            # All files should appear in database
            # if not 'image' in doc and not 'content' in doc and not 'otherELNName' in doc:  #did not get valuable data: extractor does not exit
            #   return ''
          else:
            doc['dataHash'] = dataHash
          if len(view)==1:                                                 #measurement is already in database
            doc['id'] = view[0]['id']
            doc['dataHash'] = dataHash
            edit = True
    # assemble branch information
    if childNum is None:
      childNum=9999
    if path is not None and path.is_absolute():
      path = path.relative_to(self.basePath)
    pathStr = None if path is None else path.as_posix().replace(':/','://') if path.as_posix().startswith('http') else path.as_posix()
    show = [True]*(len(hierStack)+1)
    if 'branch' in doc and len(hierStack)+1==len(doc['branch'][0]['show']):
      show = doc['branch'][0]['show']
    doc['branch'] = {'stack':hierStack,'child':childNum,'path':pathStr, 'show':show, 'op':operation}
    if edit:
      #update document
      keysNone = [key for key in doc if doc[key] is None]
      doc = fillDocBeforeCreate(doc, ['--'])
      for key in keysNone:
        doc[key]=None
      doc = self.db.updateDoc(doc, doc['id'])
    else:
      # add doc to database
      doc = fillDocBeforeCreate(doc, doc['type'])
      doc = self.db.saveDoc(doc)
    ## adaptation of directory tree, information on disk: documentID is required
    if self.cwd is not None and doc['type'][0][0]=='x':
      #project, step, task
      path = Path(doc['branch'][0]['path'])
      if edit and oldPath is not None:
        if not (self.basePath/oldPath).is_dir():
          logging.warning('AddData edit of folder should have oldPath and that should exist: %s\n This can be '\
            'triggered if user moved the folder.',oldPath)
          return  {'id':''}
        if oldPath != path.as_posix():
          (self.basePath/oldPath).rename(self.basePath/path)
      else:
        (self.basePath/path).mkdir(exist_ok=True)#if exist, create again; moving not necessary since directory moved in changeHierarchy
      (self.basePath/path/DIR_META_FILE).write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
    return doc


  def moveItem(self, docID:str, stackOld:list[str], stackNew:list[str], childNew:int, showAll:bool=True,
               fileName:str='') -> None:
    """
    Move an item or folder incl. its children to another position or parent, in the database and on disk

    Args:
      docID (str): id of the item to move
      stackOld (list): ids of the present parents
      stackNew (list): ids of the new parents; empty to not assign it to a project
      childNew (int): row in the new parent where the item is inserted, before it is taken from its old row
      showAll (bool): childNew counts all items; if false, only those that are not hidden
      fileName (str): name of its file, to identify it if the same file is several times in the old parent

    Raises:
      ValueError: item is not at this location
    """
    def getSiblings(stack:list[str], allItems:bool) -> list[tuple[str,int,int]]:
      """ Items in a parent, in their order

      Args:
        stack (list): ids of the parent and its parents
        allItems (bool): include hidden items

      Returns:
        list: docID, index of branch, child-number
      """
      if not stack:                                                         # not assigned items have no order
        return []
      view = self.db.getView('viewHierarchy/viewHierarchy'+('All' if allItems else ''), startKey='/'.join(stack))
      siblings = [(i['id'], i['value'][4], i['value'][0]) for i in view if i['key'].split('/')[:-1]==stack]
      return sorted(siblings, key=lambda i: (i[2], i[0]))

    self.db.cursor.execute('SELECT idx, path FROM branches WHERE id=? AND stack=? ORDER BY idx',
                           (docID, '/'.join(stackOld+[docID])))
    branches = self.db.cursor.fetchall()
    if not branches:
      raise ValueError('The item is not at this location any more. Open the project again.')
    idx = next((i for i, path in branches if Path(path).name==fileName), branches[0][0])
    # new order in the new parent; None = moved item
    siblings = getSiblings(stackNew, True)
    shown    = siblings if showAll else getSiblings(stackNew, False)
    row      = siblings.index(shown[childNew]) if childNew<len(shown) else len(siblings)
    order    = [i for i in [*siblings[:row], None, *siblings[row:]] if i is None or i[:2]!=(docID, idx)]
    # last one first: next number is free, folder names include the number
    for child, sibling in reversed(list(enumerate(order))):
      if sibling is not None and sibling[2]<child:
        self.db.updateBranch(sibling[0], sibling[1], child)
    # item in question: its path could have changed in the previous step
    doc  = self.db.getDoc(docID)
    self.db.cursor.execute('SELECT path FROM branches WHERE id=? AND idx=?', (docID, idx))
    path = self.db.cursor.fetchone()[0]
    if path!='*' and not path.startswith('http') and (stackNew!=stackOld or docID[0]=='x'):
      parentDir = Path(self.db.getDoc(stackNew[-1])['branch'][0]['path'])
      if docID[0]=='x':
        target = parentDir/createDirName(doc, order.index(None), parentDir, self.basePath)
      else:
        source = Path(path)
        target = parentDir/source.name
        number = 1
        while target!=source and (self.basePath/target).exists():                     # never overwrite a file
          target = parentDir/f'{source.stem}_{number}{source.suffix}'
          number += 1
      path = target.as_posix()
    self.db.updateBranch(docID, idx, order.index(None), stackNew, path)
    # close the gaps
    for child, sibling in enumerate(order):
      if sibling is not None and sibling[2]>child:
        self.db.updateBranch(sibling[0], sibling[1], child)
    if stackNew!=stackOld:
      for child, sibling in enumerate(getSiblings(stackOld, True)):
        if sibling[2]!=child:
          self.db.updateBranch(sibling[0], sibling[1], child)
    return


  def removeItem(self, docID:str, stack:str='') -> dict[str,Any]:
    """
    Remove an item, folder or project incl. its children from the database, and rename its file/folder to trash_...

    Args:
      docID (str): id of the item to remove
      stack (str): only remove this location, / separated and including the docID; if empty, remove everywhere

    Returns:
      dict: document that was removed

    Raises:
      ValueError: item is not at this location
    """
    doc = self.db.getDoc(docID)
    if len(doc['branch'])==1 or not stack:
      branches = doc['branch']
      doc = self.db.remove(docID)
    else:
      branches = [i for i in doc['branch'] if '/'.join(i['stack']+[docID])==stack]
      if len(branches)!=1:
        raise ValueError(f'Cannot find location {stack} for item.')
      self.db.remove(docID, stack)
    # rename on disk
    renamedPaths = set()
    for branch in branches:
      if branch.get('path', None) is None or branch['path'] in renamedPaths:
        continue
      oldPath = self.basePath/branch['path']
      if not oldPath.exists():
        continue
      if oldPath.is_dir() and {i.name for i in oldPath.iterdir()} <= {'.id_pastaELN.json'}:# empty folder: remove
        (oldPath/'.id_pastaELN.json').unlink(missing_ok=True)
        oldPath.rmdir()
        renamedPaths.add(branch['path'])
        continue
      newPath = oldPath.parent/f'trash_{oldPath.name}'
      nextIteration = 1
      while newPath.exists():
        newPath = oldPath.parent/f'trash_{oldPath.name}_{nextIteration}'
        nextIteration += 1
      if oldPath != newPath:
        oldPath.rename(newPath)
        renamedPaths.add(branch['path'])
    # go through children, remove from DB: include hidden children
    for branch in branches:        # only remove branches inside deleted subtree; keep those in other projects
      prefix = '/'.join(branch['stack']+[docID])
      children = self.db.getView('viewHierarchy/viewHierarchyAll', startKey=prefix)
      for childID in {line['id'] for line in children if line['id']!=docID}:
        self.db.remove(childID, prefix)
    return doc


  ######################################################
  ### Disk directory/folder methods
  ######################################################
  def changeHierarchy(self, docID:str | None, dirName:Path | None=None) -> None:
    """
    Change through text hierarchy structure
    change hierarchyStack, change directory, change stored cwd

    Args:
        docID (string): information on how to change
        dirName (string): change into this directory (absolute path given). For if data is moved
    """
    logging.debug('changeHierarchy should only be used in CLI mode')
    if self.cwd is None:
      return
    if docID is None or (docID[0]=='x' and docID[1]!='-'):               #cd ..: none. close 'project', 'task'
      self.hierStack.pop()
      self.cwd = self.cwd.parent
    elif dirName is None:                                                    # existing ID is given: open that
      doc = self.db.getDoc(docID)
      self.cwd = self.basePath/doc['branch'][0]['path']
      self.hierStack = doc['branch'][0]['stack']+[docID]
    else:
      self.cwd = dirName
      self.hierStack.append(docID)
    return


  def scanProject(self, progressBar:Callable[...,None]|None, projID:str, projPath:Path|None=None) -> str:
    """ Scan directory tree recursively from project/... or project/task/
    - find changes on file system and move those changes to DB
    - use .id_pastaELN.json to track changes of directories, aka projects/steps/tasks
    - use dataHash to track changes of measurements (one file=one hash=one entry in DB)
    - create database entries for measurements in directory
    - move/copy/delete allowed as the doc['path'] = list of all copies
      doc['path'] is adopted once changes are observed

    Args:
      progressBar (func): progress bar
      projID (str): project's docID
      projPath (str): project's path from basePath; if not given, will be determined

    Returns:
      str: statement if item was found in database and link was created. Default new item added

    Raises:
      ValueError: could not add new measurement to database
    """
    rerunScanTree = False
    reply = ''
    self.hierStack = [projID]
    if projPath is None:
      pathPosix:str = self.db.getDoc(projID)['branch'][0]['path']
      self.cwd      = self.basePath/pathPosix
      projPath      = self.cwd.relative_to(self.basePath)
    else:
      self.cwd = self.basePath/projPath
    #prepare lists and start iterating
    inDbAll = self.db.getView('viewHierarchy/viewPathsAll', startKey=projPath.as_posix())
    pathsInDbX    = [i['key'] for i in inDbAll if i['value'][1][0][0]=='x']   #all structure elements: folders
    pathsInDbData = [i['key'] for i in inDbAll if i['value'][1][0][0]!='x']
    filesCountSum = sum(len(files) for (_, _, files) in os.walk(self.cwd))
    filesCount = 0
    ignoredFolders = []
    excludePatterns = [i.lower() for i in self.configuration.get('scanExcludePatterns', [])]
    extractorJobs:list[dict[str,Any]] = []
    for root, dirs, files in os.walk(self.cwd, topdown=True):
      #find parent-document
      self.cwd = Path(root).relative_to(self.basePath)
      if self.cwd.name.startswith('trash_') or (Path(root)/'.pastaELN_ignore').is_file():
        if (Path(root)/'.pastaELN_ignore').is_file():
          ignoredFolders.append(self.cwd.as_posix())
        dirs[:] = []
        continue
      parentIDs = [i for i in inDbAll if i['key']==self.cwd.as_posix()]                 #parent of this folder
      if not parentIDs:                             #skip newly moved folder, will be scanned upon re-scanning
        continue
      parentID = parentIDs[0]['id']
      parentDoc = self.db.getDoc(parentID)
      hierStack = parentDoc['branch'][0]['stack']+[parentID]
      # handle directories and prevent going into them if they should be ignored
      excludedDirs = [i for i in dirs if any(fnmatch.fnmatchcase(i.lower(), pattern) for pattern in excludePatterns)]
      dirs[:] = [i for i in dirs if i not in excludedDirs]
      ignoredFolders += [(Path(root)/i).relative_to(self.basePath).as_posix() for i in excludedDirs]
      ignoredFolders += [(Path(root)/i).relative_to(self.basePath).as_posix()
                         for i in dirs if (Path(root)/i/'.pastaELN_ignore').is_file()]
      for dirName in dirs[::-1]:                                                     # sorted forward in Linux
        path = (Path(root)/dirName).relative_to(self.basePath).as_posix()
        if path in pathsInDbX:                                                      # path already in database
          pathsInDbX.remove(path)
          continue
        if (self.basePath/path/DIR_META_FILE).is_file():                       # update branch: path and stack
          docID = readIdFile(self.basePath/path/DIR_META_FILE).get('id', '')
          doc = self.db.getDoc(docID) if docID else {}
          if len(doc)==0:                             # unknown or invalid id file: drop it, rerun adds folder
            (self.basePath/path/DIR_META_FILE).unlink()
            rerunScanTree = True
            continue
          if (self.basePath/doc['branch'][0]['path']).parent == Path(root) and \
               doc['branch'][0]['stack']==hierStack:
            # special case: user wants to have a different directory name in same folder: then the child-number should not change
            childNum = doc['branch'][0]['child']
            newPath = path
          else:
            # next free number in the new parent, incl. hidden folders
            view = self.db.getView('viewHierarchy/viewHierarchyAll', startKey='/'.join(hierStack)+'/')
            childNum = max((item['value'][0] for item in view if item['value'][1][0][0]=='x' and
                            item['key'].split('/')[:-1]==hierStack), default=-1) + 1
            parentPath = Path(path).parent
            newPath = (parentPath/createDirName(doc|{'branch':[{'path':path}]}, childNum, parentPath, self.basePath)).as_posix()#update,or create (if new doc, update ignored anyhow)
            if path == newPath:
              pass
            elif (self.basePath/newPath).exists():                           # can be either file or directory
              logging.error('New path should not exist %s',newPath, exc_info=True)
            else:
              (self.basePath/path).rename(self.basePath/newPath)
          self.db.updateBranch(doc['id'], 0, childNum, hierStack, newPath)
        else:
          currentID = self.addData('x1', {'name': dirName}, hierStack)['id']
          newDir = self.basePath/self.db.getDoc(currentID)['branch'][0]['path']
          (newDir/DIR_META_FILE).rename(self.basePath/root/dirName/DIR_META_FILE)#move index file into old folder
          newDir.rmdir()                                                                  #remove created path
          (self.basePath/root/dirName).rename(newDir)                                    #move old to new path
        rerunScanTree = True
      # handle files
      for fileName in files:
        filesCount += 1
        if progressBar is not None:
          progressBar(int(100*filesCount/filesCountSum))
        path = (Path(root).relative_to(self.basePath) /fileName).as_posix()
        if (any(fnmatch.fnmatchcase(fileName.lower(), pattern) for pattern in excludePatterns)
            or isPastaExport(Path(root)/fileName)):
          if path in pathsInDbData:                                       # keep the item that was once linked
            pathsInDbData.remove(path)
          continue
        if path in pathsInDbData:
          logging.info('Scan: file already in DB: %s',path)
          pathsInDbData.remove(path)
        else:
          logging.info('Scan: add file to DB: %s',path)
          dataHash = sha256File(self.basePath/path)[0]
          if not dataHash:
            raise NameError(f'Filepath does not exist {self.basePath/path}')
          view = self.db.getView('viewIdentify/viewDataHash', dataHash)
          if len(view)==0:                                                        #not in database: create doc
            job = self.extractors.prepareJob(self.basePath/path, jobID=len(extractorJobs))
            if job is None:                                                # if no suitable extractor is there
              self.addData('', {'name':path, 'type':[''], 'dataHash':dataHash}, hierStack, runExtractors=False)
            else:
              job |= {'path':path, 'hierStack':hierStack, 'dataHash':dataHash}
              extractorJobs.append(job)
          else:
            self.db.updateBranch(view[0]['id'], -1, 9999, hierStack, path)
            reply = 'Create a link to the existing item instead of a new item.'
    for job, doc in self.extractors.applyResults(self.extractors.runJobs(extractorJobs), extractorJobs):
      view = self.db.getView('viewIdentify/viewDataHash', job['dataHash'])
      if len(view)==0:
        doc['branch'] = [{'stack':job['hierStack'], 'child':9999, 'path':job['path'], 'show':[True]*(len(job['hierStack'])+1)}]
        self.addData('/'.join(doc['type']), doc, job['hierStack'], runExtractors=False)
      else:
        self.db.updateBranch(view[0]['id'], -1, 9999, job['hierStack'], job['path'])
        reply = 'Create a link to the existing item instead of a new item.'
    #finish method
    self.cwd = self.basePath/projPath
    pathsInDbData = [i for i in pathsInDbData
                         if not any(i == j or i.startswith(f'{j}/') for j in ignoredFolders)]
    pathsInDbX = [i for i in pathsInDbX
                      if not any(i == j or i.startswith(f'{j}/') for j in ignoredFolders)]
    orphans = [
        i for i in pathsInDbData
        if i.startswith(f'{self.cwd.relative_to(self.basePath).as_posix()}/')
    ]
    logging.info('Scan: these files are on DB but not hard disk\n%s','\n  '.join(orphans))
    orphanDirs = [
        i for i in pathsInDbX
        if i.startswith(f'{self.cwd.relative_to(self.basePath).as_posix()}/')
        and i != projPath
    ]
    logging.info('Scan: these directories are on DB but not hard disk\n%s','\n  '.join(orphanDirs))
    for orphan in orphans+orphanDirs:
      docID = [i for i in inDbAll if i['key']==orphan][0]['id']
      self.db.updateBranch(docID, -2, 9999, [], orphan)
    #reset to initial values
    self.hierStack = []
    self.cwd = Path(self.basePath)
    if rerunScanTree:
      reply += self.scanProject(progressBar, projID, projPath)
    return reply


  ######################################################
  ### Wrapper for database functions
  ######################################################
  def checkDB(self, outputStyle:str='text', repair:None |Callable[[str],bool]=None,
              minimal:bool=False) -> str:
    """
    Wrapper of check database for consistencies by iterating through all documents

    Args:
        outputStyle (str): output using a given style: see outputString
        repair (function): repair errors automatically; function that has user interaction
        minimal (bool): true=only show warnings and errors; else=also show information

    Returns:
        string: output incl \n
    """
    jsonOutput = outputStyle == 'json'
    if jsonOutput:
      outputStyle = 'text'
    # check database itself for consistency
    output = self.db.checkDB(outputStyle=outputStyle, minimal=minimal, repair=repair)
    # compare with file system
    if not minimal:
      output += outputString(outputStyle,'h2','File status')
    viewProjects   = self.db.getView('viewDocType/x0All')
    inDbAll = self.db.getView('viewHierarchy/viewPathsAll')
    pathsInDbData = [i['key'] for i in inDbAll if i['value'][1][0][0]!='x']
    pathsInDbFolder = [i['key'] for i in inDbAll if i['value'][1][0][0]=='x']
    excludePatterns = [i.lower() for i in self.configuration.get('scanExcludePatterns', [])]    # same as scan
    count = 0
    ignoredFolders:list[str] = []
    for projI in viewProjects['id']:
      projDoc = self.db.getDoc(projI)
      if len(projDoc['branch'])==0:
        output += outputString(outputStyle,'error',f'Project "{projDoc["name"]}" ({projI}) has no folder in '
                               'the database')
        continue
      for root, dirs, files in os.walk(self.basePath/projDoc['branch'][0]['path']):
        lowerNames = Counter(i.lower() for i in dirs+files)
        if collisions := sorted(i for i in dirs+files if lowerNames[i.lower()]>1):
          output += outputString(outputStyle, 'warning', f'Names in "{Path(root).relative_to(self.basePath).as_posix()}"'
                                 f' differ only in case: {", ".join(collisions)}. Windows and macOS keep only one of '
                                 'them, which can lose data when syncing. Rename them.')
        ignoreFolder = (Path(root)/'.pastaELN_ignore').is_file()
        if Path(root).name.startswith('trash_') or ignoreFolder:
          if ignoreFolder:
            ignoredFolders.append(Path(root).relative_to(self.basePath).as_posix())
          dirs[:] = []
          continue
        for fileName in files:
          if any(fnmatch.fnmatchcase(fileName.lower(), pattern) for pattern in excludePatterns) or \
             isPastaExport(Path(root)/fileName):
            continue
          path = (Path(root).relative_to(self.basePath) /fileName).as_posix()
          if path not in pathsInDbData:
            output += outputString(outputStyle, 'error', f'File "{path}" is on disk but not in the database. '
                                   'Scan the project to add it')
            count += 1
          else:
            pathsInDbData.remove(path)
        ignoredFolders.extend((Path(root)/i).relative_to(self.basePath).as_posix()
                              for i in dirs if (Path(root)/i/'.pastaELN_ignore').is_file())
        dirs[:] = [i for i in dirs if not any(fnmatch.fnmatchcase(i.lower(), pattern) for pattern in excludePatterns)
                  and not (Path(root)/i/'.pastaELN_ignore').is_file()]
        for dirName in dirs:
          path = (Path(root).relative_to(self.basePath) /dirName).as_posix()
          if path not in pathsInDbFolder:
            output += outputString(outputStyle, 'error', f'Folder "{path}" is on disk but not in the database')
            count += 1
          else:
            pathsInDbFolder.remove(path)
            listDocs = self.db.getView('viewHierarchy/viewPathsAll', preciseKey=path)
            if len(listDocs)!=1:
              output += outputString(outputStyle, 'error', f'Folder "{path}" is used by several items: '
                                      f'{", ".join([i["id"] for i in listDocs])}')
            docDB   = self.db.getDoc(listDocs[0]['id'])
            if docDisk:= readIdFile(self.basePath/root/dirName/DIR_META_FILE):
              difference = diffDicts(docDisk,docDB)
              if len(difference)>1:
                errorStr = outputString(outputStyle,'error',
                  f'Content of "{path}/.id_pastaELN.json" (1) differs from database (2) for "{docDB["name"]}" '
                  f'({docDB["id"]}):\n    {difference.replace("\n", "\n    ")}\n    '
                  'Repair: overwrite the file on disk with the database content')
                if repair is None:
                  output += errorStr
                elif repair(errorStr):
                  (self.basePath/root/dirName/DIR_META_FILE).write_text(json.dumps(docDB, ensure_ascii=False),
                                                                        encoding='utf-8')
                #use only for resetting the content in the .id_pastaELN.json
            else:
              count += 1
              errorStr = outputString(outputStyle, 'error', f'Folder "{path}" of "{docDB["name"]}" ({docDB["id"]}) '
                                      'has no valid .id_pastaELN.json file\n    Repair: create this file with the '
                                      'ID of the item')
              if repair is None:
                output += errorStr
              elif repair(errorStr):
                (self.basePath/root/dirName/DIR_META_FILE).write_text(json.dumps({'id':docDB['id']},
                                                                      ensure_ascii=False), encoding='utf-8')
    pathsInDbData =   [path for path in pathsInDbData if not any(path == folder or path.startswith(f'{folder}/')
                                                                for folder in ignoredFolders)]
    pathsInDbFolder = [path for path in pathsInDbFolder if not any(path == folder or path.startswith(f'{folder}/')
                                                                    for folder in ignoredFolders)]
    orphans = [i for i in pathsInDbData   if not (self.basePath/i).exists() and ':/' not in i and i!='*']#paths can be files or directories
    orphans+= [i for i in pathsInDbFolder if not (self.basePath/i).exists() ]
    if orphans:
      if repair is None:
        output += outputString(outputStyle,'error','Paths in the database that do not exist on disk [bch01]:\n'
                               '  - ' + '\n  - '.join(orphans))
      else:
        for orphan in sorted(orphans):
          self.db.cursor.execute('SELECT main.name, main.type, branches.path, main.id, main.comment '
                                 'FROM main JOIN branches USING(id) WHERE branches.path=?', (orphan,))
          res = self.db.cursor.fetchall()
          if not res:
            continue
          name, docType, _, docID, _ = res[0]
          repairText = 'create the folder and its .id_pastaELN.json file' if docType.startswith('x') else \
                       'remove the link to the missing file; the item stays in the database'
          if repair(outputString(outputStyle, 'error', f'"{name}" ({docType}, {docID}) points to "{orphan}", '
                                 f'which does not exist on disk\n    Repair: {repairText}')):
            if docType.startswith('x'):
              (self.basePath/orphan).mkdir(parents=True)
              (self.basePath/orphan/DIR_META_FILE).write_text(json.dumps({'id':docID}, ensure_ascii=False),
                                                              encoding='utf-8')
            else:
              self.db.cursor.execute("UPDATE branches SET path='*' WHERE id=? AND path=?", (docID, orphan))
              self.db.connection.commit()
    # identify trash_ files and trash_folders
    projLevelFolders = os.listdir(self.basePath)
    self.db.cursor.execute("SELECT branches.path FROM main JOIN branches USING(id) WHERE type=='x0'")
    projFolders = self.db.cursor.fetchall()
    if nonUsedFolders := set(projLevelFolders).difference([i[0] for i in projFolders]+['pastaELN.db']):
      output += outputString(outputStyle,'warning','These files/folders in the data folder do not belong to '
                             'any project:'+'\n  - '.join(['']+list(nonUsedFolders)) )
    numTrash = 0
    for projFolder in projFolders:
      for _, dirs, files in os.walk(self.basePath/projFolder[0]):
        for item in dirs + files:
          if item.startswith('trash_'):
            numTrash += 1
    if numTrash>0:
      output += outputString(outputStyle,'warning',f'There are {numTrash} trash files/folders (names start with '
                             '"trash_")')
    # final summary
    if not minimal:
      output += outputString(outputStyle,'h2','File summary')
    if outputStyle == 'text':
      output += 'Success: no problems found\n' if not orphans and count==0 else \
                'Failure: problems found. Problems that list "Repair:" can be fixed with the repair command\n'
    if not jsonOutput:
      return output
    report: dict[str, list[str]] = {'critical': [], 'warning': [], 'information': []}
    category = 'information'
    for line in output.splitlines():
      text = re.sub(r'\x1b\[[0-9;]*m', '', line).strip()                                        #remove colors
      if not text or text.startswith('***') or text.startswith(('Green:', 'Blue:')):
        continue
      if text.startswith('**ERROR'):
        category, text = 'critical', text.removeprefix('**ERROR').strip()
      elif text.startswith(('**Warning', '**Unsure')):
        category, text = 'warning', text.removeprefix('**Warning').removeprefix('**Unsure').strip()
      elif not line[:1].isspace():                                   #indented lines continue previous message
        category = 'information'
      report[category].append(text)
    return json.dumps(report, ensure_ascii=False)


def readIdFile(fileName:Path) -> dict[str,Any]:
  """Read a folder's .id_pastaELN.json
  Args:
    fileName (Path): path of the file
  Returns:
    dict: content; empty if the file is missing, empty or invalid
  """
  try:
    content = json.loads(fileName.read_text(encoding='utf-8'))
  except (OSError, ValueError):                                      # missing, unreadable, not UTF-8, no JSON
    return {}
  return content if isinstance(content, dict) else {}
