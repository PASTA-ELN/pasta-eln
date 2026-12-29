""" Class for interaction with sqlite """
import base64
import copy
import io
import json
import logging
import os
import re
import shutil
import sqlite3
from collections.abc import Callable
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any
import pandas as pd
from anytree import Node
from PIL import Image
from ..constants import DIR_META_FILE, SQLiteTranslation, defaultDefinitions, defaultDocTypes, defaultSchema
from ..text_tools.handle_dictionaries import hierarchy, isDocID
from ..text_tools.string_changes import camelCase, createDirName, outputString, tracebackString
from .extractor import sha256File

DATABASE_VERSION = 1
MAIN_ORDER     =['id'  ,'name','user','type','dateCreated','dateModified','gui',      'client','dataHash','image','content','comment','externalId','dateSync','extractorHash']
MAIN_TYPE      =['TEXT','TEXT','TEXT','TEXT','TEXT',       'TEXT',        'varchar(2)','TEXT',  'TEXT',    'TEXT', 'TEXT',   'TEXT',   'TEXT',     'TEXT',    'TEXT']
DOC_TYPES      =['docType', 'PURL','title','icon','shortcut','view']
DOC_TYPE_SCHEMA=['docType', 'class', 'idx', 'name', 'unit', 'mandatory', 'list']


# saving an item adds missing definitions; empty label/PURL never replace existing ones (#667)
UPSERT_DEFINITION = 'INSERT INTO definitions VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET ' \
                    "long=COALESCE(NULLIF(excluded.long, ''), long), PURL=COALESCE(NULLIF(excluded.PURL, ''), PURL);"


class SqlLiteDB:
  """
  Class for interaction with sqlite
  """


  def __init__(self, resetDataHierarchy:bool=False, basePath:Path=Path(), allowMigration:bool=False):
    """
    Args:
      basePath (Path): path of project group
      resetDataHierarchy (bool): whether to reset the data hierarchy
      allowMigration (bool): the user agreed to upgrade an old database
    """
    isNewDatabaseFile = not (basePath/'pastaELN.db').is_file()
    self.connection = sqlite3.connect(basePath/'pastaELN.db')
    self.basePath   = basePath
    self.cursor     = self.connection.cursor()
    databaseVersion = self.cursor.execute('PRAGMA user_version').fetchone()[0]# V0 predates SQLite version marker
    if isNewDatabaseFile:
      self.cursor.execute(f'PRAGMA user_version={DATABASE_VERSION}')
    elif databaseVersion != DATABASE_VERSION:
      self.migrateDatabase(databaseVersion, allowMigration)
    self.dataHierarchyInit(resetDataHierarchy)
    # main table
    self.createSQLTable('main',            MAIN_ORDER,                                  'id', MAIN_TYPE)
    # branches table
    self.createSQLTable('branches', ['id','idx','stack','child','path','show'],'id, idx', ['TEXT','INTEGER']*2+['TEXT']*2)
    # metadata table
    # - contains metadata of specific item
    # - key is generally not shown to user
    # - flattened key
    # - can be adopted by adv. user
    self.createSQLTable('properties',      ['id','key','value','unit'],                'id, key')
    # tables: each item can have multiple of these: tags, qrCodes
    self.createSQLTable('tags',            ['id','tag'],                               'id, tag')
    self.createSQLTable('qrCodes',         ['id','qrCode'],                            'id, qrCode')
    # list of changes to attachments
    self.createSQLTable('attachments',     ['id','location','date','guest','remark','user'], 'id, location, date')
    # list of changes to all documents: gives history
    self.createSQLTable('changes',         ['id','date','change'],                     'id, date')
    return


  def migrateDatabase(self, databaseVersion:int, allowMigration:bool) -> None:
    """Migrate a version-0 database from Git SHA-1 to raw SHA-256 identities
      Args:
        databaseVersion (int): database version to migrate
        allowMigration (bool): the user agreed to upgrade
    """
    if databaseVersion != 0:
      raise ValueError(f'Database version {databaseVersion} cannot be migrated to {DATABASE_VERSION}.')
    if not allowMigration:
      self.connection.close()
      raise RuntimeError('This database was created by an older PASTA-ELN version. Open its project group in the '
                         'PASTA-ELN GUI to upgrade it.')
    rows = self.cursor.execute("SELECT id FROM main WHERE shasum NOT IN ('', '-')").fetchall()
    hashes:dict[str, str] = {}
    for docID, in rows:
      paths = self.cursor.execute('SELECT path FROM branches WHERE id=? AND path!=\'*\'', (docID,)).fetchall()
      hashes[docID] = ''
      for path, in paths:
        hashes[docID] = sha256File(Path(path) if '://' in path else self.basePath/path)[0]
        if hashes[docID]:
          break
      if not hashes[docID]:
        logging.warning('Cannot migrate %s: data file is not reachable; dataHash was cleared.', docID)
    try:
      databasePath = self.basePath/'pastaELN.db'
      backupPath = databasePath.with_name(
          f'{databasePath.stem}.pre-dataHash-migration-{datetime.now().strftime("%Y%m%d%H%M%S")}{databasePath.suffix}.bak')
      shutil.copy2(databasePath, backupPath)
      self.connection.execute('BEGIN')
      self.cursor.execute('ALTER TABLE main RENAME COLUMN shasum TO dataHash')
      self.cursor.execute("ALTER TABLE main ADD COLUMN extractorHash TEXT NOT NULL DEFAULT ''")
      self.cursor.executemany('UPDATE main SET dataHash=? WHERE id=?', [(digest, docID) for docID, digest in hashes.items()])
      self.cursor.execute(f'PRAGMA user_version={DATABASE_VERSION}')
      self.connection.commit()
    except Exception:
      self.connection.rollback()
      raise


  def dataHierarchyInit(self, resetDataHierarchy:bool=False) -> None:
    """
    create data hierarchy in sqlite database

    Args:
      resetDataHierarchy (bool): recreate the data hierarchy from default state
    """
    self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [i[0] for i in self.cursor.fetchall()]                                               # all tables
    self.connection.commit()
    # check if default documents exist and create
    if 'docTypes' not in tables or resetDataHierarchy:
      if 'docTypes' in tables:
        logging.info('Remove old docTypes')
        self.cursor.execute('DROP TABLE docTypes')
      self.createSQLTable('docTypes',  DOC_TYPES,    'docType')
      command = f"INSERT INTO docTypes ({', '.join(DOC_TYPES)}) VALUES ({', '.join(['?']*len(DOC_TYPES))});"
      self.cursor.executemany(command, defaultDocTypes)
      # docTypeSchema table (see below)
      # - define the key of the metadata table, units, icons,
      if 'docTypeSchema' in tables:
        logging.info('Remove old docTypeSchema')
        self.cursor.execute('DROP TABLE docTypeSchema')
      self.createSQLTable('docTypeSchema', DOC_TYPE_SCHEMA,  'docType, class, idx')
      command = f"INSERT INTO docTypeSchema ({', '.join(DOC_TYPE_SCHEMA)}) VALUES ({', '.join(['?']*len(DOC_TYPE_SCHEMA))});"
      self.cursor.executemany(command, defaultSchema)
      # definitions of all the keys (those from the docTypeSchema and those of the properties table)
      self.createSQLTable('definitions',     ['key','long','PURL'],                       'key')
      command =  'INSERT OR REPLACE INTO definitions VALUES (?, ?, ?);'
      self.cursor.executemany(command, defaultDefinitions)
      self.connection.commit()
    return


  def dataHierarchyChangeView(self, docType:str, columns:list[str]) -> None:
    """ Set different view of docType in data hierarchy

    Args:
      docType (str): docType
      columns (list): list of columns
    """
    self.cursor.execute('UPDATE docTypes SET view=? WHERE docType=?', (','.join(columns), docType))
    self.connection.commit()
    return


  def createSQLTable(self, name:str, columns:list[str], primary:str, colTypes:list[Any] | None=None) -> list[str]:
    """
    Create a table in the sqlite system

    Args:
      name (str): name of table
      columns (list): list of column names
      primary (str): primary keys as comma-separated
      colTypes (list): optional list of data-types of the columns

    Returns:
      list[str]: Names of the created SQL columns
    """
    if colTypes is None:
      colTypes = ['TEXT']*len(columns)
    colText = ', '.join(f'{i} {j}' for i,j in zip(columns, colTypes))
    self.cursor.execute(f"CREATE TABLE IF NOT EXISTS {name} ({colText}, PRIMARY KEY ({primary}))")
    self.cursor.execute(f"SELECT * FROM {name}")
    columnNames = list(map(lambda x: x[0], self.cursor.description))
    if columnNames != columns:
      logging.error('Difference in sqlite table: %s', name, exc_info=True)
      logging.error(columnNames)
      logging.error(columns)
      raise ValueError(f'SQLite table difference: {name}')
    return columnNames


  def dataHierarchy(self, docType:str, column:str, group:str='') -> list[Any]:
    """
    get data hierarchy information, old name 'ontology', from database

    Args:
      docType (str): document typ
      column (str): column name as in meta, title, shortcut, ...
      group (str): group of metadata rows; if group not given: return all
    Returns:
      list: information inquired
    """
    if column and column not in DOC_TYPES + ['meta', 'metaColumns']:
      raise ValueError(f'Invalid docTypes column: {column}')
    ### return column information
    if not docType:                                                                           #if all docTypes
      column = f', {column}' if column else ''
      self.cursor.execute(f"SELECT docType {column} FROM docTypes")
      results = self.cursor.fetchall()
      return [i[0] for i in results] if column=='' else results
    ### if metadata = docTypeSchema of data
    if column == 'meta':
      cursor = self.connection.cursor()
      cursor.row_factory = sqlite3.Row
      if group:
        cursor.execute('SELECT * FROM docTypeSchema WHERE docType=? AND class=?', (docType, group))
      else:
        cursor.execute('SELECT * FROM docTypeSchema WHERE docType=?', (docType,))
      return [dict(i) for i in cursor.fetchall()]
    if column == 'metaColumns':
      self.cursor.execute('SELECT DISTINCT class FROM docTypeSchema WHERE docType=?', (docType,))
      return [i[0] for i in self.cursor.fetchall()]
    # if specific docType
    self.cursor.execute(f"SELECT {column} FROM docTypes WHERE docType=?", (docType,))
    result = self.cursor.fetchone()
    if result is None:
      return []
    return result[0].split(',') if column=='view' else result


  def exit(self) -> None:
    """
    Shutting down things
    """
    self.cursor.close()
    del self.cursor
    self.connection.close()
    del self.connection
    return


  def getDoc(self, docID:str) -> dict[str,Any]:
    """
    Wrapper for get from database function

    Args:
        docID (dict): document id

    Returns:
        dict: json representation of document
    """
    cursor = self.connection.cursor()
    cursor.row_factory = sqlite3.Row
    cursor.execute('SELECT * FROM main WHERE id=?', (docID,))
    res = cursor.fetchone()
    if res is None:
      logging.error('sqlite: could not get docID: %s | %s', docID, tracebackString(False, docID))
      return {}
    doc = dict(res)
    self.cursor.execute('SELECT tag FROM tags WHERE id=?', (docID,))
    doc['tags'] = [i[0] for i in self.cursor.fetchall()]
    self.cursor.execute('SELECT qrCode FROM qrCodes WHERE id=?', (docID,))
    doc['qrCodes'] = [i[0] for i in self.cursor.fetchall()]
    for key in ['image', 'content', 'dataHash', 'extractorHash', 'client', 'qrCodes']:
      if len(doc[key])==0 or doc[key]==['']:
        del doc[key]
    doc['type']= doc['type'].split('/')
    doc['gui'] = [i=='T' for i in doc['gui']]
    doc['branch'] = []
    # data ends with 'id' 'stack', 'child', 'path', 'show', 'dateModified'
    self.cursor.execute('SELECT * FROM branches WHERE id=?', (docID,))
    for dataI in self.cursor.fetchall():
      doc['branch'].append({'stack': dataI[2].split('/')[:-1],
                            'child': dataI[3],
                            'path':  None if dataI[4] == '*' else dataI[4],
                            'show':   [i=='T' for i in dataI[5]]})
    cmd = 'SELECT properties.key, properties.value, properties.unit, definitions.long, definitions.PURL, ' \
          'docTypeSchema.unit FROM properties LEFT JOIN definitions USING(key) '\
          "LEFT JOIN docTypeSchema ON properties.key = (docTypeSchema.class || '.' || docTypeSchema.name) "\
          'WHERE properties.id=?'
    self.cursor.execute(cmd, (docID,))
    res = self.cursor.fetchall()
    metadataFlat:dict[str, tuple[str,str,str,str]]  = {i[0]:(    i[1],                                  #value
                ('' if i[2] is None else i[2]) or ('' if i[5] is None else i[5]),#unit(priority:property.unit)
                ('' if i[3] is None else i[3]),                                                          #long
                ('' if i[4] is None else i[4])                                                           #PURL
                ) for i in res}
    doc |= hierarchy(metadataFlat)
    self.cursor.execute('SELECT location, guest FROM attachments WHERE id=? AND date=? ORDER BY location', (docID, ''))
    if attachmentLocations := self.cursor.fetchall():
      doc['_attachments'] = []
      for location, docType in attachmentLocations:
        self.cursor.execute('SELECT attachments.date, attachments.guest, attachments.remark, attachments.user, main.name '
                            'FROM attachments LEFT JOIN main ON attachments.guest=main.id '
                            'WHERE attachments.id=? AND attachments.location=? AND attachments.date!=? '
                            'ORDER BY attachments.date DESC', (docID, location, ''))
        history = [{'date': row[0], 'id': row[1], 'remark': row[2], 'user': row[3], 'name': row[4]}
                   for row in self.cursor.fetchall()]
        self.cursor.execute('SELECT id, name, type FROM main WHERE type=? OR type LIKE ? ORDER BY name',
                            (docType, f'{docType}/%'))
        candidates = [{'id': row[0], 'name': row[1], 'type': row[2]} for row in self.cursor.fetchall()]
        doc['_attachments'].append({'location': location, 'docType': docType, 'history': history, 'candidates': candidates})
    return doc


  def getRelationships(self) -> dict[str, Any]:
    """Return the project-group documents and their relationship edges
      Returns:
        dict[str, Any]: Documents and relationship edges for the active project group
    """
    cursor = self.connection.cursor()
    cursor.row_factory = sqlite3.Row
    cursor.execute('SELECT id, name, type FROM main')
    nodes = [{'id': row['id'], 'name': row['name'], 'type': row['type'].split('/')[0]} for row in cursor.fetchall()]
    nodeIDs = {node['id'] for node in nodes}
    edges: set[tuple[str, str, str]] = set()
    cursor.execute('SELECT stack FROM branches')
    for row in cursor.fetchall():
      chain = row['stack'].split('/')                                      # stack ends with the item's own id
      if len(chain) > 1 and chain[-2] in nodeIDs and chain[-1] in nodeIDs:
        edges.add((chain[-2], chain[-1], 'hierarchy'))
    cursor.execute('SELECT id, value FROM properties')
    edges.update((row['id'], row['value'], 'link') for row in cursor.fetchall()
                 if isDocID(row['value']) and row['value'] in nodeIDs and row['value'] != row['id'])
    return {'nodes': nodes, 'edges': [{'source': source, 'target': target, 'kind': kind}
                                      for source, target, kind in sorted(edges)]}


  def saveDoc(self, doc:dict[str,Any]) -> dict[str,Any]:
    """
    Save to database
    - not helpful to convert _id to int since sqlite does not digest such long integer
      doc['id']  = int(doc['id'][2:], 16)
    - **metaUser, metaVendor and branch as dict, everything else flattened**
    - Example{
        name: PASTAs Example Project
        type: ['measurement', 'image']
        type: ['-']
        tags: ['_3']
        comment: Can be used as reference or deleted
        user: sb-0bacab30726e181fe1e34d82e59a8ce9
        branch: {'stack': [], 'child': 0, 'path': 'PastasExampleProject', 'show': [True], 'op': 'u'}
        id: x-3cb1932eb3c4440cb5ca22cf57a6083f
        externalId:
        dateCreated: 2025-05-18T22:19:57.051393
        dateModified: 2025-05-18T22:19:57.051415
        gui: [True, True]
        content:# Put sample in instrument
        shasum: 74fd0aea706e0c51d1fd92e9c8e731f83cf92009
        qrCodes: ['13214124', '99698708']
        image: data:image/jpg;base64

        .objective: Test if everything is working as intended
        .status: active
        .chemistry: A2B2C3
        geometry.height: 4
        geometry.width: 2
        .workflow/procedure: w-e1ae41142b38416bb9332b3e01bf10a5

        metaVendor: {'fileExtension': 'md'}
        metaUser: {'Sample frequency [Hz]': 2.5, 'Maximum y-data [m]': 0.9996}
        metaUser: [{'key': 'imageWidth', 'value': 800, 'unit': 'mm', 'label': 'Largeur de l`image', 'PURL': '...'},
                   {'key': 'imageHeight', 'value': '600+/- 3', 'unit': 'mm', 'label': 'Höhe des Bildes', 'PURL': '...'}]

    Discussion on branch['path']:
    - full path (from basePath) allows to easily create a view of all paths and search through them
      during each scan, which happens rather often
    - just the incremental path (file-name, folder-name) allows to easily change that if the user wants
      and not change all the children paths, too. However, the renaming of the folder is likely occurring
      less often

    Args:
        doc (dict): document to save

    Returns:
        dict: json representation of submitted document
    """
    # print('\nsave\n'+'\n'.join([f'{k}: {v}' for k,v in doc.items() if k not in ['image']]))
    # for k,v in doc.items():
    #   if isinstance(v, dict) and k not in ['metaUser','metaVendor','branch']:
    #     print('ERROR',k,v)
    # end initial testing
    docOrg = copy.deepcopy(doc)
    # save into branch table
    self.cursor.execute(f"INSERT INTO branches VALUES ({', '.join(['?']*6)})",
                        [doc['id'],
                         0,
                         '/'.join(doc['branch']['stack']+[doc['id']]),
                         str(doc['branch']['child']),
                         '*' if doc['branch']['path'] is None else doc['branch']['path'],
                         ''.join(['T' if j else 'F' for j in doc['branch']['show']])])
    del doc['branch']
    # save into tags table
    self.cursor.executemany('INSERT INTO tags VALUES (?, ?);', zip([doc['id']]*len(doc['tags']), doc['tags']))
    del doc['tags']
    if 'qrCodes' in doc:
      cmd = 'INSERT INTO qrCodes VALUES (?, ?);'
      self.cursor.executemany(cmd, zip([doc['id']]*len(doc['qrCodes']), doc['qrCodes']))
      del doc['qrCodes']
    if 'content' in doc and len(doc['content'])>200:
      doc['content'] = doc['content'][:200]
    doc['type'] = '/'.join(doc['type'])
    doc['gui']  = ''.join(['T' if i else 'F' for i in doc['gui']])
    doc['client'] = tracebackString(False, 'save:'+doc['id'])
    docList = [doc.get(x, doc.get(f'.{x}','')) for x in MAIN_ORDER]
    self.cursor.execute(f"INSERT INTO main VALUES ({', '.join(['?']*len(docList))})", docList)
    doc = {k:v for k,v in doc.items() if (k not in MAIN_ORDER and k[1:] not in MAIN_ORDER) or k == 'id'}

    # properties
    metaDoc = {k:v for k,v in doc.items() if k not in MAIN_ORDER}
    flat = self._flattenMetadata(metaDoc, skipEmpty=True)
    self._insertMetadata(doc['id'], flat)
    # save changes
    self.connection.commit()
    branch = copy.deepcopy(docOrg['branch'])
    del branch['op']
    docOrg['branch'] = [branch]
    return docOrg


  def _insertMetadata(self, docID:str, flat:dict[str, tuple[Any, str, str, str]]) -> None:
    """ Insert metadata during creation / saving of document
    Args:
      docID (str): document id
      flat (dict): metadata flattened
    """
    if not flat:
      return
    cmd = 'INSERT OR REPLACE INTO properties VALUES (?, ?, ?, ?);'
    self.cursor.executemany(cmd, [(docID, k, v, u) for k, (v, u, _, _) in flat.items()])
    self.cursor.executemany(UPSERT_DEFINITION, [(k, l, p) for k, (_, _, l, p) in flat.items()])
    self.connection.commit()
    return


  def updateDoc(self, dataNew:dict[str,Any], docID:str) -> dict[str,Any]:
    """
    Update document by
    - saving changes to oldDoc (revision document)
    - updating new-document concurrently
    - create a docID for oldDoc

    Key:Value
    - if value is None: do not change it;
    - if key does not exist: change it to empty, aka remove it

    Args:
        dataNew (dict): item to update
        docID (string):  id of document to change

    Returns:
        dict: json representation of updated document
    """
    if set(dataNew.keys()) == {'type','image'}:        #if only type and image in update = change of extractor
      self.cursor.execute('UPDATE main SET type=?, image=? WHERE id=?',
                          ('/'.join(dataNew['type']), dataNew['image'], docID))
      self.connection.commit()
      return {'id':docID}
    dataNew['client'] = tracebackString(False, f'updateDoc:{docID}')
    if 'edit' in dataNew:                                                                           #if delete
      dataNew = {'id':dataNew['id'], 'branch':dataNew['branch'], 'user':dataNew['user'], 'externalId':dataNew['externalId'], 'name':''}
    dataNew.pop('_attachments', None)                                                   # have their own table
    changesDict:dict[str,Any]         = {}
    cursor = self.connection.cursor()
    cursor.row_factory = sqlite3.Row

    # tags and qrCodes
    tagsNew= set(dataNew.pop('tags'))
    self.cursor.execute('SELECT tag FROM tags WHERE id=?', (docID,))
    tagsOld= {i[0] for i in self.cursor.fetchall()}
    if tagsOld.difference(tagsNew):
      self.cursor.executemany('DELETE FROM tags WHERE id=? AND tag=?',
                              [(docID, tag) for tag in tagsOld.difference(tagsNew)])
      changesDict['tags'] = ','.join(tagsOld)
    if tagsNew.difference(tagsOld):
      change = tagsNew.difference(tagsOld)
      self.cursor.executemany('INSERT INTO tags VALUES (?, ?);', zip([docID]*len(change), change))
      changesDict['tags'] = ','.join(tagsOld)
    qrCodesNew= set(dataNew.pop('qrCodes', []))
    self.cursor.execute('SELECT qrCode FROM qrCodes WHERE id=?', (docID,))
    qrCodesOld= {i[0] for i in self.cursor.fetchall()}
    if qrCodesOld.difference(qrCodesNew):
      self.cursor.executemany('DELETE FROM qrCodes WHERE id=? AND qrCode=?',
                              [(docID, qr_code) for qr_code in qrCodesOld.difference(qrCodesNew)])
      changesDict['qrCodes'] = ','.join(qrCodesOld)
    if qrCodesNew.difference(qrCodesOld):
      change = qrCodesNew.difference(qrCodesOld)
      self.cursor.executemany('INSERT INTO qrCodes VALUES (?, ?);', zip([docID]*len(change), change))
      changesDict['qrCodes'] = ','.join(qrCodesOld)
    # separate into main and properties
    mainNew    = {key: dataNew.pop(key) for key in MAIN_ORDER if key in dataNew}
    branchNew  = dataNew.pop('branch',{})
    # read branches and identify changes
    cursor.execute('SELECT stack, child, path, show FROM branches WHERE id=?', (docID,))
    branchOld = [dict(i) for i in cursor.fetchall()]
    branchOld[0]['show'] = [i=='T' for i in branchOld[0]['show']]
    branchOld[0]['stack'] = branchOld[0]['stack'].split('/')[:-1]
    # print(f'do something with branch: \nnew {branchNew} \nold: {branchOld}')
    if branchNew:
      op      = branchNew.pop('op')                                                                 #operation
      oldPath = branchNew.pop('oldPath',None)
      if not branchNew['path']:
        branchNew['path'] = branchOld[0]['path']
      if branchNew not in branchOld:              #only do things if the newBranch is not already in oldBranch
        changesDict['branch'] = branchOld.copy()
        idx = None
        for branch in branchOld:                #check if the path is already exist, then it is only an update
          if op=='c' and branch['path']==branchNew['path']:
            op='u'
        if op=='c':                                                                            #create, append
          if isinstance(branchNew['stack'], str):
            raise ValueError('Should be list')
          branchNew['show'] = self.createShowFromStack(branchNew['stack'])
          self.cursor.execute(f"INSERT INTO branches VALUES ({', '.join(['?']*6)})",
                        [docID,
                         len(branchOld),
                         '/'.join(branchNew['stack']+[docID]),
                         branchNew['child'],
                         '*' if branchNew['path'] is None else branchNew['path'],
                         ''.join(['T' if j else 'F' for j in branchNew['show']])])
        elif op=='u':                                                                                  #update
          if oldPath is not None:                                                   # search by using old path
            for branch in branchOld:
              if branch['path'].startswith(oldPath):
                if   os.path.basename(branch['path']) == mainNew['name'] and \
                     os.path.basename(str(branchNew['path']))!='':
                  mainNew['name'] = os.path.basename(str(branchNew['path']))
                branch['path'] = branch['path'].replace(oldPath ,branchNew['path'])
                branch['stack']= branchNew['stack']
                branch['show'] = self.createShowFromStack(branchNew['stack'], branch['show'][-1])
                break
          else:
            idx = 0
            branchOld[idx] = branchNew                                        #change branch 0 aka the default
          if idx is None:                                          # create new branch: should not happen here
            raise ValueError(f'sqlite.2: idx unset: {mainNew["id"]} {mainNew["name"]}')
          self.cursor.execute('UPDATE branches SET stack=?, path=?, child=?, show=? WHERE id=? AND idx=?',
                              ('/'.join(branchOld[idx]['stack']+[docID]), branchOld[idx]['path'],
                               branchOld[idx]['child'], ''.join('T' if v else 'F' for v in branchOld[idx]['show']),
                               docID, idx))
        elif op=='d':                                                                                  #delete
          branchOld = [branch for branch in branchOld if branch['path']!=branchNew['path']]
        else:
          raise ValueError(f'sqlite.1: unknown branch op: {mainNew["id"]} {mainNew["name"]}: {branchNew} of doc {dataNew}')

    # read properties and identify changes
    flat = self._flattenMetadata(dataNew, skipEmpty=False)
    changesDict |= self._updateMetadata(docID, flat)
    # read main and identify if something changed
    cursor.execute('SELECT * FROM main WHERE id=?', (docID,))
    mainOld = dict(cursor.fetchone())
    mainOld['type']= mainOld['type'].split('/')
    changesDB: dict[str,dict[str,str]] = {'main': {}}
    for key in ('name','user','type','dateModified','dateSync','client','image','content','comment'):
      if key in mainNew and mainOld[key]!=mainNew[key]:
        changesDB['main'][key] = '/'.join(mainNew[key]) if key=='type' else mainNew[key].translate(SQLiteTranslation)
        changesDict[key] = mainOld[key]
    # save change content in database: main and changes are updated
    if set(changesDict.keys()).difference(('dateModified','client','user')):
      if changesDB['main']:
        assignments = ', '.join(f'{key}=?' for key in changesDB['main'])
        self.cursor.execute(f'UPDATE main SET {assignments} WHERE id=?',
                            (*changesDB['main'].values(), docID))
      if 'name' not in changesDict or changesDict['name']!='new item':#don't save initial change from new item
        self.cursor.execute('INSERT INTO changes VALUES (?,?,?)',
                            [docID, datetime.now().isoformat(), json.dumps(changesDict, ensure_ascii=False)])
    self.connection.commit()
    return mainOld | mainNew | {'branch':branchOld, '__version__':'short'}


  def _updateMetadata(self, docID:str, flat:dict[str, tuple[Any, str, str, str]]) -> dict[str,Any]:
    """ Update metadata
    Args:
      docID (str): document id
      flat (dict): metadata flattened
    Returns:
      dict: dictionary of changes: updated here
    """
    changesDict:dict[str,Any] = {}
    self.cursor.execute('SELECT key, value, unit FROM properties WHERE id=?', (docID,))
    dataOld = {i[0]:(i[1], '' if i[2] is None else i[2]) for i in self.cursor.fetchall()}
    if not flat and not dataOld:
      return changesDict
    cmdInsert = 'INSERT OR REPLACE INTO properties VALUES (?, ?, ?, ?);'
    for key, (value, unit, label, purl) in flat.items():
      if key in dataOld:
        oldValue, oldUnit = dataOld[key]
        if value != oldValue or unit != oldUnit:
          self.cursor.execute('UPDATE properties SET value=?, unit=? WHERE id=? AND key=?',
                              (value, unit, docID, key))
          changesDict[key] = oldValue
      else:
        self.cursor.execute(cmdInsert, [docID, key, value, unit])
      self.cursor.execute(UPSERT_DEFINITION, [key, label, purl])
      if key in dataOld:
        del dataOld[key]
    if dataOld:
      self.cursor.executemany('DELETE FROM properties WHERE id=? AND key=?',
                              [(docID, key) for key in dataOld])
      changesDict |= {k:v for k,(v,_) in dataOld.items()}
    return changesDict


  def updateBranch(self, docID:str, branch:int, child:int, stack:list[str] | None=None,
                   path:str | None='') -> tuple[str | None, str | None]:
    """
    Update document by updating the branch

    Args:
      docID (string):  id of document to change
      branch (int):  index of branch to change. If -1, then append to end. If -2, then delete
      child (int):  new number of child
      stack (list):  new list of ids; None = keep it
      path (str): new path; None is acceptable; '' = keep it, but folder names include the child-number

    Returns:
      str, str: old path, new path
    """
    #convert into db style
    path = '*' if path is None else path
    if branch == -2:                                                                         #delete this path
      self.cursor.execute('DELETE FROM branches WHERE id=? AND path=?', (docID, path))
      self.connection.commit()
      # test if there is a branch remaining, if not delete document
      self.cursor.execute('SELECT id FROM branches WHERE id=?', (docID,))
      res = self.cursor.fetchall()
      if len(res)==0:
        self.remove(docID)
      return (path, None)

    if branch == -1:                                                                      #append a new branch
      self.cursor.execute('SELECT idx FROM branches WHERE id=?', (docID,))
      idxOld = [i[0] for i in self.cursor.fetchall()]
      idxNew  = min(set(range(max(idxOld)+2)).difference(idxOld))
      stack = stack or []
      show  = self.createShowFromStack(stack)
      self.cursor.execute(f"INSERT INTO branches VALUES ({', '.join(['?']*6)})",
                  [docID, idxNew, '/'.join(stack+[docID]), str(child), path, show])
      self.connection.commit()
      return (None, None if path=='*' else path)

    # modify existing branch
    self.cursor.execute('SELECT path, stack, show FROM branches WHERE id=? AND idx=?', (docID, branch))
    reply = self.cursor.fetchone()
    if reply is None:
      raise ValueError(f'Item {docID} has no branch {branch}')
    pathOld, stackOld, showOld = reply
    stack = stackOld.split('/')[:-1] if stack is None else stack                    # stack without current id
    if pathOld=='*':
      path = '*'
    elif path=='':
      path = pathOld
      if docID[0]=='x':
        parentDir = Path(pathOld).parent
        path = (parentDir/createDirName(self.getDoc(docID), child, parentDir, self.basePath)).as_posix()
    show  = self.createShowFromStack(stack, showOld[-1])
    self.cursor.execute('UPDATE branches SET stack=?, child=?, path=?, show=? WHERE id=? AND idx=?',
                        ('/'.join(stack+[docID]), child, path, show, docID, branch))
    self.connection.commit()
    # move content: folder and data and write .json to disk
    if path not in (pathOld, '*', None) and pathOld!='*' and ':/' not in pathOld:
      if not (self.basePath/pathOld).exists() and (self.basePath/path).exists():
        logging.debug('sqlite:updateBranch: dont move since already good')
      elif not (self.basePath/pathOld).exists():
        logging.critical('sqlite:updateBranch: pathOld does not exist')
      else:
        shutil.move(self.basePath/pathOld, self.basePath/path)
    if docID[0]=='x' and path is not None:
      (self.basePath/path/DIR_META_FILE).write_text(
        json.dumps(self.getDoc(docID), ensure_ascii=False), encoding='utf-8')
      self.updateChildrenOfParentsChanges(pathOld, path,  stackOld,'/'.join(stack+[docID]))
    return (None if pathOld=='*' else pathOld, None if path=='*' else path)


  def updateChildrenOfParentsChanges(self, pathOld:str, pathNew:str, stackOld:str, stackNew:str) -> None:
    """
    update children's paths

    Args:
      pathOld (str): old path of parent
      pathNew (str): new path of parent
      stackOld (str): old stack of parent
      stackNew (str): new stack of parent
    """
    self.cursor.execute('SELECT path, stack, show, id, idx FROM branches WHERE stack LIKE ?',
                        (f'{stackOld}/%',))
    children = self.cursor.fetchall()
    updatedInfo = []
    for (pathIOld, stackIOld, showIOld, docID, idx) in children:
      pathINew  = pathNew+pathIOld[len(pathOld):] if pathIOld!='*' and pathIOld.startswith(pathOld) else pathIOld
      stackINew = stackNew+stackIOld[len(stackOld):]                           if stackNew else stackIOld
      showINew  = self.createShowFromStack(stackINew.split('/')[:-1], showIOld[-1]) if stackNew else showIOld
      updatedInfo.append((pathINew, stackINew, showINew, docID, idx))
    cmd = 'UPDATE branches SET path=?, stack=?, show=? WHERE id == ? and idx == ?'
    self.cursor.executemany(cmd, updatedInfo)
    self.connection.commit()
    return


  def createShowFromStack(self, stack:list[str], currentShow:str='T') -> str:
    """
    For branches: create show entry in the branches by using the stack
    - should be 1 longer than stack
    - check parents if hidden, then this child is hidden too

    Args:
      stack (list): list of ancestor docIDs '/' separated
      currentShow (str): current show-indicator of this item

    Returns:
      str: string of show = list of bool
    """
    show = len(stack)*['T'] + [currentShow]
    for idx, docID in enumerate(stack):
      self.cursor.execute('SELECT show FROM branches WHERE id=?', (docID,))
      if self.cursor.fetchone()[0][-1] == 'F':
        show[idx] = 'F'
    return ''.join(show)

  def remove(self, docID:str, stack:str='') -> dict[str,Any]:
    """
    remove doc from database: temporary for development and testing

    Args:
      docID (string): id of document to remove
      stack (str): only remove branches at or below this stack; remove doc if no branch remains

    Returns:
      dict: document that was removed
    """
    doc = self.getDoc(docID)
    stack = stack.removesuffix('/')
    if stack:
      self.cursor.execute('DELETE FROM branches WHERE id=? AND (stack=? OR stack LIKE ?)',
                          (docID, stack, f'{stack}/%'))
      self.cursor.execute('SELECT idx FROM branches WHERE id=? ORDER BY idx', (docID,))
      for idxNew, (idxOld,) in enumerate(self.cursor.fetchall()):               # keep idx contiguous: 0,1,...
        self.cursor.execute('UPDATE branches SET idx=? WHERE id=? AND idx=?', (idxNew, docID, idxOld))
    self.cursor.execute('SELECT 1 FROM branches WHERE id=?', (docID,))
    if not stack or self.cursor.fetchone() is None:                                         #remove everything
      doc.pop('image','')
      doc.pop('content','')
      for table in ('main', 'branches', 'properties', 'tags', 'qrCodes', 'attachments'):
        self.cursor.execute(f'DELETE FROM {table} WHERE id=?', (docID,))
      self.cursor.execute('INSERT INTO changes VALUES (?,?,?)',
                          [docID, datetime.now().isoformat(), json.dumps(doc, ensure_ascii=False)])
    self.connection.commit()
    return doc


  def initAttachment(self, docID:str, name:str, docType:str) -> None:
    """ initialize an attachment by defining its name and type

    Args:
      docID (str): document / instrument on which attachments are installed
      name (str): description of attachment location
      docType (str): document type what can be attached. Use empty string if these are remarks, i.e. no items are attached
    """
    cmd = 'INSERT OR REPLACE INTO attachments VALUES (?,?,?,?,?,?)'
    self.cursor.execute(cmd, [docID, name, '', docType, '', ''])
    self.connection.commit()
    return


  def addAttachment(self, docID:str, name:str, content:dict[str,Any]) -> None:
    """
    Update document by adding attachment (no new revision)

    Args:
        docID (string):  id of document to change
        name (string): attachment name to add to
        content (dict): dictionary of content to be added (should include user,date,docID,remark)

    """
    cmd = 'INSERT INTO attachments VALUES (?,?,?,?,?,?)'
    self.cursor.execute(cmd, [docID, name, content['date'], content['docID'], content['remark'], content['user']])
    self.connection.commit()
    return


  def stacksToLocations(self, stacks:pd.Series) -> pd.Series:
    """Convert hierarchy stacks into human-readable locations of parent names

    Args:
      stacks (pd.Series): '/'-separated stacks that end with the item itself

    Returns:
      pd.Series: locations like 'Project / Folder'; empty for top-level items
    """
    parents = stacks.str.split('/').str[:-1]                                        # stack ends with the item
    stackIDs = list({docID for stack in parents for docID in stack})
    names = dict(self.cursor.execute(f"SELECT id, name FROM main WHERE id IN ({', '.join('?'*len(stackIDs))})",
                                     stackIDs).fetchall())
    return parents.map(lambda stack: ' / '.join(names.get(docID, docID) for docID in stack))


  def getView(self, thePath:str, startKey:str | None=None, preciseKey:str | None=None) -> pd.DataFrame:
    """
    Wrapper for getting view function

    Args:
        thePath (string): path to view; e.g. 'viewDocType/x0'
        startKey (string): / separated; if given, use to filter output, everything that starts with this key
        preciseKey (string): if given, use to filter output. Match precisely

    Returns:
        df: data-frame with human-readable column names
    """
    if (startKey is not None and ' ' in startKey) or (preciseKey is not None and ' ' in preciseKey):
      raise ValueError(f'key cannot have a space inside |{startKey}|{preciseKey}|')#TODO: remove this safeguard in 2026
    allFlag = False
    if thePath.endswith('All'):
      thePath = thePath.removesuffix('All')
      allFlag = True
    viewType, docType = thePath.split('/', 1)
    if viewType=='viewDocType':
      viewColumns = self.dataHierarchy(docType, 'view')
      viewColumns = viewColumns+['id'] if viewColumns and viewColumns != [''] else ['name','tags','comment','id']
      textSelect = ', '.join([f"main.{i.removeprefix('.')}" for i in viewColumns
                              if i in MAIN_ORDER or i[1:] in MAIN_ORDER])
      cmd = f'SELECT {textSelect}, branches.show FROM main INNER JOIN branches USING(id) WHERE main.type LIKE ?'
      params: list[str] = [f'{docType}%']
      if not allFlag:
        cmd += r" and NOT branches.show LIKE '%F%'"
      if startKey:
        cmd += ' AND branches.stack LIKE ?'
        params.append(f'{startKey}%')
      df      = pd.read_sql_query(cmd, self.connection, params=params, index_col='id').fillna('')
      #clean main df
      df      = df.loc[~df.index.duplicated(keep='first')].copy()
      if 'image' in viewColumns:
        df.loc[:, 'image'] = df['image'].apply(lambda x: 'Y' if len(str(x)) > 1 else 'N')
      # add: tags, qrCodes, parameters
      cmd = 'SELECT main.id, tags.tag FROM main INNER JOIN tags USING(id) INNER JOIN branches USING(id) '\
            'WHERE main.type LIKE ?'
      params = [f'{docType}%']
      if not allFlag:
        cmd += r" and NOT branches.show LIKE '%F%'"
      if startKey:
        cmd += ' AND branches.stack LIKE ?'
        params.append(f'{startKey}%')
      dfTags = pd.read_sql_query(cmd, self.connection, params=params, index_col='id').fillna('')
      dfTags = dfTags.groupby(['id'])['tag'].apply(lambda x: ', '.join(set(x))).reset_index().set_index('id')
      dfTags = dfTags.rename(columns={'tag':'tags' if 'tags' in viewColumns else '_tags'})
      df = df.join(dfTags)
      if 'qrCodes' in viewColumns:
        cmd = 'SELECT main.id, qrCodes.qrCode FROM main INNER JOIN qrCodes USING(id) INNER JOIN branches '\
              'USING(id) WHERE main.type LIKE ?'
        params = [f'{docType}%']
        if not allFlag:
          cmd += r" and NOT branches.show LIKE '%F%'"
        if startKey:
          cmd += ' AND branches.stack LIKE ?'
          params.append(f'{startKey}%')
        dfQrCodes = pd.read_sql_query(cmd, self.connection, params=params, index_col='id').fillna('')
        dfQrCodes = dfQrCodes.groupby(['id'])['qrCode'].apply(', '.join).reset_index().set_index('id')
        dfQrCodes = dfQrCodes.rename(columns={'qrCode':'qrCodes'})
        df = df.join(dfQrCodes)
      if 'location' in viewColumns:
        # several branches: comma-join like tags
        cmd = 'SELECT main.id, branches.stack FROM main INNER JOIN branches USING(id) '\
              'WHERE main.type LIKE ?'
        params = [f'{docType}%']
        if not allFlag:
          cmd += r" and NOT branches.show LIKE '%F%'"
        if startKey:
          cmd += ' AND branches.stack LIKE ?'
          params.append(f'{startKey}%')
        dfBranches = pd.read_sql_query(cmd, self.connection, params=params).fillna('')
        dfBranches['location'] = self.stacksToLocations(dfBranches['stack'])
        df = df.join(dfBranches.groupby('id')[['location']].agg(lambda x: ', '.join(i for i in x if i)))
      if metadataKeys := [column for column in viewColumns if column not in MAIN_ORDER+['tags', 'location']]:
        # links to other items show the name of the linked item
        cmd = "SELECT main.id, properties.key, COALESCE('\u260D ' || linked.name, properties.value) AS value "\
              'FROM main INNER JOIN properties USING(id) INNER JOIN branches USING(id) '\
              'LEFT JOIN main AS linked ON linked.id = properties.value '\
              f"WHERE main.type LIKE ? AND ({' OR '.join('properties.key=?' for _ in metadataKeys)})"
        params = [f'{docType}%', *metadataKeys]
        if not allFlag:
          cmd += r" and NOT branches.show LIKE '%F%'"
        if startKey:
          cmd += ' AND branches.stack LIKE ?'
          params.append(f'{startKey}%')
        dfParams = pd.read_sql_query(cmd, self.connection, params=params).fillna('')
        dfParams = dfParams.drop_duplicates(subset=['key', 'id'], keep='first').set_index('id')# drop duplicates if there are multiple branches
        dfParams = dfParams.pivot(columns='key', values='value')                         # Pivot the DataFrame
        #dfParams.columns.name = None                               # Flatten the columns; seems not necessary
        df = df.join(dfParams)
      # final sorting of columns
      columnOrder = [i[1:] if i.startswith('.') and i[1:] in MAIN_ORDER else i for i in viewColumns]
      if 'tags' not in viewColumns:
        columnOrder.append('_tags')
      columnOrder += ['show']
      df = df.reset_index().reindex(columnOrder, axis=1)
      df = df.rename(columns={i:i[1:] for i in columnOrder if i.startswith('.') })
      df = df.astype(object).fillna('').astype('str')
      return df
    if thePath=='viewHierarchy/viewHierarchy':
      cmd = 'SELECT branches.id, branches.stack, branches.child, main.type, main.name, main.gui, branches.idx, branches.path '\
            'FROM branches INNER JOIN main USING(id) WHERE branches.stack LIKE ?'
      if not allFlag:
        cmd += r" and NOT branches.show LIKE '%F%'"
      cmd += ' ORDER BY branches.stack'
      self.cursor.execute(cmd, (f'{startKey}%',))
      results = self.cursor.fetchall()
      # value: [child, doc['type'], doc['name'], doc['gui'], branches.idx]
      results = [{'id':i[0], 'key':i[1],
                  'value':[i[2], i[3].split('/'), i[4], [j=='T' for j in i[5]], i[6], i[7]]} for i in results]
    elif thePath=='viewHierarchy/viewPaths':
      cmd = 'SELECT branches.id, branches.path, branches.stack, main.type, branches.child, main.dataHash, branches.idx '\
            'FROM branches INNER JOIN main USING(id)'
      # JOIN and get type
      if startKey is not None:
        if startKey.endswith('/'):
          startKey = startKey.removesuffix('/')
        cmd += ' WHERE branches.path LIKE ?'
        params = [f'{startKey}%']
      elif preciseKey is not None:
        cmd += ' WHERE branches.path LIKE ?'
        params = [preciseKey]
      if not allFlag:
        if 'WHERE' in cmd:
          cmd += r" AND NOT branches.show LIKE '%F%'"
        else:
          cmd += r" WHERE NOT branches.show LIKE '%F%'"
      self.cursor.execute(cmd, params if startKey is not None or preciseKey is not None else ())
      results = self.cursor.fetchall()
      # value: [branch.stack, doc['-type'], branch.child, doc.dataHash, idx]
      results = [{'id':i[0], 'key':i[1],
                  'value':[i[2], i[3].split('/')]+list(i[4:])} for i in results if i[1] is not None]
    elif viewType=='viewIdentify' and docType=='viewTags':
      cmd = 'SELECT tags.tag, main.name, main.type, tags.id, branches.show, branches.stack '\
            'FROM tags INNER JOIN main USING(id) INNER JOIN branches USING(id)'
      if not allFlag:
        cmd += r" WHERE NOT branches.show LIKE '%F%'"
      df = pd.read_sql_query(cmd, self.connection).fillna('')
      df['stack'] = self.stacksToLocations(df['stack'])
      return df.rename(columns={'stack':'location'})
    elif viewType=='viewIdentify':
      if docType=='viewQR':
        if startKey is not None:
          raise ValueError('Not implemented sqlite l 599')
        cmd = 'SELECT qrCodes.id, qrCodes.qrCode, main.name FROM qrCodes INNER JOIN main USING(id)'
        if not allFlag:
          cmd += r" INNER JOIN branches USING(id) WHERE NOT branches.show LIKE '%F%'"
      elif docType=='viewDataHash':
        if startKey is None:
          cmd = 'SELECT main.id, main.dataHash, main.name FROM main'
          if not allFlag:
            cmd += r" INNER JOIN branches USING(id) WHERE NOT branches.show LIKE '%F%'"
        else:
          cmd = 'SELECT main.id, main.dataHash, main.name FROM main INNER JOIN branches USING(id) WHERE dataHash=?'
          if not allFlag:
            cmd += r" and NOT branches.show LIKE '%F%'"
      else:
        raise ValueError('Invalid docType')
      self.cursor.execute(cmd, (startKey,) if docType=='viewDataHash' and startKey is not None else ())
      results = self.cursor.fetchall()
      results = [{'id':i[0], 'key':i[1].replace('/',' '), 'value':i[2]} for i in results if i[1] is not None]
    else:
      raise ValueError(f'Not implemented view {thePath} {startKey} {preciseKey}')
    return results


  def getHierarchy(self, start:str, allItems:bool=False) -> tuple[Node,bool]:
    """
    get hierarchy tree for projects

    Args:
      start (str): start of the hierarchy (most parent)
      allItems (bool):  true=show all items, false=only non-hidden

    Returns:
      Node: hierarchy in an anytree; children sorted by childNum (primary) and docID (secondary)
      bool: error occurred
    """
    path = 'viewHierarchy/viewHierarchyAll' if allItems else 'viewHierarchy/viewHierarchy'
    view = self.getView(path,    startKey=start)
    # create tree of folders: these are the only ones that have children
    dataTree = None
    nonFolders = []
    id2Node = {}
    error = False
    for item in view:
      docType = item['value'][1]
      if docType[0][0] != 'x':
        nonFolders.append(item)
        continue
      _id     = item['id']
      childNum, docType, name, gui, _childNum, path = item['value']
      if dataTree is None:
        dataTree = Node(id=_id, docType=docType, name=name, gui=gui, childNum=childNum)
        id2Node[_id] = dataTree
      else:
        parent = item['key'].split('/')[-2]
        if parent in id2Node:
          parentNode = id2Node[parent]
        else:
          parentNode, error = (dataTree, True)
          logging.error('Error in the hierarchy tree with parent %s missing', parent, exc_info=True)
        subNode = Node(id=_id, parent=parentNode, docType=docType, name=name, gui=gui, childNum=childNum, fPath=path)
        id2Node[_id] = subNode
    # add non-folders into tree
    # print(len(nonFolders),'length: crop if too long')
    for item in nonFolders:
      _id     = item['id']
      childNum, docType, name, gui, _childNum, path = item['value']
      parentId = item['key'].split('/')[-2]
      if parentId in id2Node:
        parentNode = id2Node[parentId]
      else:
        outputString('print','error',f'repair branch table as parentID {parentId} is missing')
        parentNode, error = (dataTree,True)
      Node(id=_id, parent=parentNode, docType=docType, name=name, gui=gui, childNum=childNum, fPath=path)
    # sort children
    for parentNode in id2Node.values():
      children = parentNode.children
      childNums= [f'{i.childNum:05d}{i.id}{idx}' for idx,i in enumerate(children)]
      parentNode.children = [x for _, x in sorted(zip(childNums, children))]
    # for debugging / checking
    # from anytree import RenderTree
    # for pre, _, node in RenderTree(dataTree, maxlevel=2):
    #   print(f'{pre}{node.childNum:03d} {node.name} {node.id}')
    return dataTree, error


  def hideShow(self, docID:str) -> None:
    """
    Toggle hide/show indicator of branch

    Args:
      docID (str): document id
    """
    def adoptShow(item:tuple[str,str,str,str]) -> tuple[str,str,str]:
      """ Adopt show string, internal mapping function

      Args:
        item (tuple): id, idx, stack, show

      Returns:
        tuple: show, id, idx
      """
      localDocID, idx, stack, show = item
      showL = list(show)
      j = len(showL)-1 if localDocID == docID else stack.split('/').index(docID)
      showL[j] = 'T' if showL[j]=='F' else 'F'
      return (''.join(showL), localDocID, idx)
    self.cursor.execute("SELECT id, idx, stack, show FROM branches WHERE id = ? OR ('/' || stack || '/') LIKE ?",
                        (docID, f'%/{docID}/%'))
    changed = map(adoptShow, self.cursor.fetchall())
    cmd = 'UPDATE branches SET show=? WHERE id = ? and idx= ?'
    self.cursor.executemany(cmd, changed)
    self.connection.commit()
    return


  def setGUI(self, docID:str, guiState:list[bool]) -> None:
    """
    Set the gui state
    - 0: true=show details; false=hide details
    - 1: true=show children; false=hide children; only makes sense for folders: doctype = x1

    Args:
      docID (str): docID
      guiState (list): list of bool that show if document is shown
    """
    guiList = ''.join(['T' if i else 'F' for i in guiState])
    self.cursor.execute('UPDATE main SET gui=? WHERE id=?', (guiList, docID))
    self.connection.commit()
    return


  def checkDB(self, outputStyle:str='text', minimal:bool=False,
              repair:None |Callable[[str],bool]=None) -> str:
    """
    Check database for consistencies by iterating through all documents
    - only reporting, no repair
    - custom changes are possible with normal scan
    - no interaction with hard disk

    Args:
        outputStyle (str): output using a given style: see outputString
        minimal (bool): true=only show warnings and errors; else=also show information
        repair (function): auto-repair after asking user

    Returns:
        str: output
    """
    def label(docID:str) -> str:
      """ Human readable label of an item: name, type and docID
      Args:
        docID (str): documunt-id
      Returns:
        str: "name" (type, docID)
      """
      self.cursor.execute('SELECT name, type FROM main WHERE id=?', (docID,))
      row = self.cursor.fetchone()
      return f'"{row[0]}" ({row[1]}, {docID})' if row else f'unknown item ({docID})'

    def check(level:str, message:str, repairText:str='', fix:Callable[[],object] | None=None) -> str:
      """ Report a problem; in repair mode: ask the user and repair

      Args:
        level (str): level of outputString
        message (str): human readable description of the problem
        repairText (str): what the repair will change
        fix (function): function that does the repair; None if repair is not possible

      Returns:
        str: text for the report
      """
      if repairText:
        message += f'\n    Repair: {repairText}'
      text = outputString(outputStyle, level, message)
      if repair is None or fix is None:
        return text
      if repair(text):
        fix()
        self.connection.commit()
      return ''

    reply = ''
    if outputStyle=='html':
      reply += '<div align="right">'
    if not minimal:
      reply+= outputString(outputStyle,'h2','LEGEND')
      reply+= outputString(outputStyle,'perfect','Green: perfect and as intended')
      reply+= outputString(outputStyle,'ok',
                               'Blue: ok, can happen: empty files for testing, strange path for measurements')
      reply+= outputString(outputStyle,'h2','List all database entries')
    if outputStyle=='html':
      reply += '</div>'
      reply+= outputString(outputStyle,'h2','List all database entries')
    lostAndFoundProjId   = ''
    lostAndFoundProjPath = Path('LostAndFound')                                                 #by definition
    lostAndFoundText     = 'move the item into project "Lost and Found"'
    if repair is not None:
      dfProjects = self.getView('viewDocType/x0')
      idProjects = dfProjects[dfProjects['name']=='Lost and Found']['id'].values
      if len(idProjects)>0:
        lostAndFoundProjId = idProjects[0]
      else:
        lostAndFoundText = ('not possible: no project "Lost and Found". Create it with tools command [cp] and '
                           'repair again')
        logging.warning('No project "Lost and Found" exists. Items with missing parents cannot be repaired. '
              'Create the project with tools command [cp] and repair again.')
    # tests
    self.cursor.execute('SELECT id FROM main WHERE id NOT IN (SELECT id FROM branches)')
    for (docID,) in self.cursor.fetchall():
      reply+= check('error', f'{label(docID)} has no place in any project hierarchy (no branch)', lostAndFoundText,
                    partial(self.cursor.execute, f"INSERT INTO branches VALUES ({', '.join(['?']*6)})",
                            [docID, 0, f'{lostAndFoundProjId}/{docID}', 9999, '*', 'TT'])
                    if lostAndFoundProjId else None)

    cmd = 'SELECT id, main.type, branches.stack, branches.path, branches.child, branches.show, main.name '\
          'FROM branches INNER JOIN main USING(id)'
    self.cursor.execute(cmd)
    res = self.cursor.fetchall()
    reply += outputString(outputStyle,'info', f'Number of documents: {len(res)}')
    folderShow = {row[0]:row[5][-1] for row in res if row[0][0]=='x'}
    for row in res:
      try:
        docID, docType, stack, path, child, show, name = row
      except ValueError:
        reply+= check('error', f'Hierarchy entry (branch) has an unexpected format: {row} [dch03a]')
        continue
      item = f'"{name}" ({docType}, {docID})'
      if not docType:
        reply+= check('unsure', f'Item has no type (removed data?): {item} [dch04b]')
        continue
      if docType.count('/')>5:
        reply+= check('error', f'Type of {item} has more than 6 levels [dch04a]')
      if docType.startswith('x') and not docType.startswith(('x0','x1')):
        reply+= check('error', f'Folder {item} has an invalid type "{docType}" [dch04c]', 'change the type to '
                      '"x1" (folder)', partial(self.cursor.execute, "UPDATE main SET type='x1' WHERE id=?",
                                               (docID,)))
      if not all(k.startswith('x-') for k in stack.split('/')[:-1]):
        reply+= check('error', f'Some parents of {item} are not folders: {stack} [dch03]')
      showNew = ''.join(folderShow.get(i, 'T') for i in stack.split('/')[:-1])+show[-1]
      if show != showNew:
        reply+= check('warning', f'Hidden state of {item} does not match its parents', 'adopt the hidden state of the '
                      'parents', partial(self.cursor.execute, 'UPDATE branches SET show=? WHERE id=? AND stack=?',
                                         (showNew, docID, stack)))
      if '/' not in stack and not docType.startswith('x0'):                                 #if no inheritance
        if docType.startswith(('measurement','x')):
          reply+= check('warning', f'{item} has no parent [dch07]')
        elif not minimal:
          reply+= check('ok', f'{item} has no parent; this is fine for workflows and samples')
      if path is not None:                                                           #None: handled next lines
        dirNamePrefix = path.split(os.sep)[-1].split('_')[0]
        if dirNamePrefix.isdigit() and child!=int(dirNamePrefix) and docType.startswith('x'):#compare child-number to start of directory name
          reply+= check('error', f'Folder {item}: its position in the parent ({child}) does not match the number '
                                 f'at the start of its folder name "{path}" [dch05]')
      if path is None:
        if docType.startswith('x'):
          reply+= check('error', f'Folder {item} has no path on disk [dch06]')
        elif docType.startswith('measurement'):
          if not minimal:
            reply+= check('ok', f'Measurement {item} has no file')
        elif not minimal:
          reply+= check('perfect', f'{item} has no path; this is fine for workflows and samples')
      else:                                                                                  #if sensible path
        if len(stack.split('/')) != len(path.split('/')) and path!='*' and not path.startswith('http'):
          #check if length of path and stack coincide; ignore path=None=*
          if docType.startswith('workflow'):
            if not minimal:
              reply+= check('perfect', f'Workflow {item}: number of parents and depth of its path differ; '
                            'this is fine')
          else:
            reply+= check('unsure', f'{item}: number of parents ({len(stack.split("/"))-1}) does not match depth '
                                    f'of its path "{path}" ({len(path.split("/"))-1})')
        if path!='*' and not path.startswith('http'):
          for parentID in stack.split('/')[:-1]:        #check if all parents in doc have a corresponding path
            parentDoc = self.getDoc(parentID)
            if not parentDoc:
              def moveToLostAndFound(d:str=docID, n:str=name, s:str=stack) -> None:
                """Small function, only used when called
                Args:
                  d (str): docID
                  n (str): name
                  s (str): stack
                """
                tempDoc = {'name':n, 'type':['x0']}
                pathNew = (lostAndFoundProjPath/createDirName(tempDoc, 0, lostAndFoundProjPath, self.basePath)).as_posix() \
                          if d.startswith('x-') else '*'
                self.cursor.execute('UPDATE branches SET path=?, stack=? WHERE id=? AND stack=?',
                                    (pathNew, f'{lostAndFoundProjId}/{d}', d, s))
              reply+= check('error', f'Parent {parentID} of {item} does not exist', lostAndFoundText,
                            moveToLostAndFound if lostAndFoundProjId else None)
              continue
            parentDocBranches = parentDoc['branch']
            onePathFound = any(path.startswith(parentBranch['path']) for parentBranch in parentDocBranches)
            if not onePathFound:
              parentLabel = f'"{parentDoc["name"]}" ({parentID})'
              if docType.startswith('workflow'):
                if not minimal:
                  reply+= check('perfect', f'Workflow {item} is not stored inside the folder of its parent '
                                           f'{parentLabel}; this is fine')
              else:
                reply+= check('unsure', f'{item} is stored at "{path}", which is not inside the folder of its '
                              f'parent {parentLabel} [dch08]')

    self.cursor.execute('SELECT id, idx FROM branches WHERE idx<0')
    for docID, idx in self.cursor.fetchall():
      reply+= check('error', f'{label(docID)} has an invalid hierarchy index {idx}')

    self.cursor.execute("SELECT id, key FROM properties where key NOT LIKE '%.%'")
    for docID, key in self.cursor.fetchall():
      reply+= check('error', f'Property "{key}" of {label(docID)} has no group (missing ".")', f'rename to ".{key}"',
                    partial(self.cursor.execute, "UPDATE OR REPLACE properties SET key='.'||key WHERE id=? AND key=?",
                            (docID, key)))
    self.cursor.execute("SELECT id, key FROM properties where value LIKE ''")
    for docID, key in self.cursor.fetchall():
      reply+= check('ok', f'Property "{key}" of {label(docID)} is empty', 'delete this empty property',
                    partial(self.cursor.execute, 'DELETE FROM properties WHERE id=? AND key=?', (docID, key)))
    cmd = 'SELECT branches.id FROM branches JOIN main USING(id) '\
          "WHERE branches.path=='*' AND main.dataHash!=''"
    self.cursor.execute(cmd)
    for (docID,) in self.cursor.fetchall():
      reply+= check('error', f'{label(docID)} has no file but a file checksum (dataHash)', 'remove the checksum',
                    partial(self.cursor.execute, "UPDATE main SET dataHash='' WHERE id=?", (docID,)))

    #doc-type specific tests
    cmd = "SELECT qrCodes.id, qrCodes.qrCode FROM qrCodes JOIN main USING(id) WHERE  main.type LIKE 'sample%'"
    self.cursor.execute(cmd)
    for docID in [i[0] for i in self.cursor.fetchall() if i[1] is None]:
      reply+= check('warning', f'Sample {label(docID)} has an empty QR-code entry [dch09]')
    self.cursor.execute("SELECT id, dataHash, image FROM main WHERE  type LIKE 'measurement%'")
    for docID, dataHash, image in self.cursor.fetchall():
      if dataHash is None:
        reply+= check('warning', f'Measurement {label(docID)} has no file checksum (dataHash) [dch10]')
      if image.startswith('data:image'):                                                      #for jpg and png
        try:
          imgData = base64.b64decode(image[22:])
          Image.open(io.BytesIO(imgData))                    #can convert, that is all that needs to be tested
        except (ValueError, OSError):                           #bad base64: ValueError; not an image: OSError
          reply+= check('error', f'Thumbnail of {label(docID)} is not a valid PNG/JPEG image [dch12]')
      elif image.startswith('<?xml'):
        #from https://stackoverflow.com/questions/63419010/check-if-an-image-file-is-a-valid-svg-file-in-python
        svgR = r'(?:<\?xml\b[^>]*>[^<]*)?(?:<!--.*?-->[^<]*)*(?:<svg|<!DOCTYPE svg)\b'
        svgRe = re.compile(svgR, re.DOTALL)
        if svgRe.match(image) is None:
          reply+= check('error', f'Thumbnail of {label(docID)} is not a valid SVG image [dch13]')
      elif not image:
        reply+= check('info', f'Measurement {label(docID)} has no thumbnail [dch14]')
      else:
        reply+= check('error', f'Image of {label(docID)} has unknown format, starting with "{image[:30]}" [dch14]')

    #test hierarchy
    for projID in self.getView('viewDocType/x0')['id'].values:
      _, error = self.getHierarchy(projID, True)
      if error:
        reply+= check('error', f'Hierarchy of project {label(projID)} is invalid [dch15]')
    if repair is not None:
      self.connection.commit()
    return reply


  def _flattenMetadata(self, data:dict[str,Any], parentKeys:str | None=None, skipEmpty:bool=True) -> dict[str, tuple[Any, str, str, str]]:
    """Flatten nested metadata into a key -> (value, unit, label, purl) map
    Different from handle_dictionaries.flatten which flattens a dict -> list; this one is only for changing sqlite-db
    Args:
      data (dict): hierarchical data
      parentKeys (str): keys of parent, e.g. .userMetadata; None=top level, ''=empty group (keys '.x')
      skipEmpty (bool): skip empty values, not for update
    Returns:
      dict: flattened data
    """
    flat: dict[str, tuple[Any, str, str, str]] = {}
    prefix = '' if parentKeys is None else f'{parentKeys}.'
    for key, value in data.items():
      key = str(key) if isinstance(key, int) else key
      if skipEmpty and not value:
        continue
      if isinstance(value, dict):
        flat |= self._flattenMetadata(value, f'{prefix}{key}', skipEmpty)
        continue
      if isinstance(value, list) and not value:
        continue
      if key.endswith(']') and key.rfind('[') > 0 and key[:key.rfind('[')].strip():           # 'Label [unit]'
        unit  = key[key.rfind('[')+1:-1].strip()                         # unit may contain spaces or be empty
        label = key[:key.rfind('[')].strip()
        key = camelCase(label)
        key = key[0].lower()+key[1:]
        flat[f'{prefix}{key}'] = (str(value), unit, label, '')
        continue
      if isinstance(value, list) and isinstance(value[0], dict) and value[0].keys() >= {'key', 'value', 'unit'}:
        for item in value:
          itemKey = f'{prefix}{key}.{item["key"]}'
          flat[itemKey] = (item['value'], item.get('unit', ''), item.get('label', ''), item.get('PURL', ''))
        continue
      if isinstance(value, tuple) and len(value)==4:
        flat[f'{prefix}{key}'] = (value[0], value[1], value[2], value[3])
        continue
      if str(value)!='':
        flat[f'{prefix}{key}'] = (str(value), '', '', '')
    return flat
