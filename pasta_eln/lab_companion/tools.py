"""System prompt and read-only tools of the lab companion: the LLM consults the database and disk, never writes"""
import json
import re
import sqlite3
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from ..backend_worker.backend import Backend
from ..backend_worker.sqlite import SqlLiteDB

SYSTEM_PROMPT = """You answer questions about the scientific electronic lab notebook PASTA-ELN. You have read-only tools \
for its database and files: use them instead of guessing. You cannot change anything; tell the user which steps to take.
Items are given as JSON. Be concise. Say when the data does not contain the answer.
Your answer is shown in a narrow side pane: no headings and no tables; use short paragraphs, bold lead \
words, and lists.

When you report problems, for example from verify_database, prioritize: rank them by the risk to research data, \
group similar findings, recommend one action per group, and name what is harmless and can be ignored \
(missing thumbnails, info lines). Do not repeat the report.

Files and folders on disk that are not in the database do not always need a scan. Decide per folder:
- Research data that belongs to the project: scan the project.
- Material that does not belong in the notebook (downloads, literature, software, learning material, caches): \
exclude the folder from scans. Select it, open Details > Actions > Exclude folder from scans; this needs the \
Advanced details level in the configuration and creates a .pastaELN_ignore file. Excluded folders are no longer \
reported, and their existing database entries stay, so remove entries that are no longer wanted.
- File types that never belong in the notebook: add a pattern to the scan exclusions in Other > Configuration.
Findings marked "Repair:" can be fixed with the command line tool: python -m pasta_eln.tools, option r, which asks \
before each repair."""

# name: (function, description, JSON schema of the parameters); each function gets db and configuration first;
# longer helpers (search, listChildren) follow below
TOOLS: dict[str, tuple[Callable[..., Any], str, dict[str, Any]]] = {
  'search': (lambda db, _, **arguments: search(db, **arguments),
    'Find items whose name, comment, or tag contains the text. At most 50 results with id, name, and type.',
    {'type': 'object', 'properties': {
      'text':    {'type': 'string', 'description': 'text to search for, case-insensitive'},
      'docType': {'type': 'string', 'description': 'optional docType filter, e.g. measurement or x0 (projects)'}},
     'required': ['text']}),
  'get_item': (lambda db, _, docID: {k: v for k, v in db.getDoc(docID).items() if k != 'image'},
    'All data of one item: name, type, tags, comment, metadata, location (branch), attachments.',
    {'type': 'object', 'properties': {'docID': {'type': 'string'}}, 'required': ['docID']}),
  'list_items': (lambda db, _, docType: db.getView(f'viewDocType/{docType}All').to_dict('records'),
    'Table of all items of one docType, hidden ones included, e.g. x0 for projects, measurement, sample.',
    {'type': 'object', 'properties': {'docType': {'type': 'string'}}, 'required': ['docType']}),
  'list_children': (lambda db, _, docID: listChildren(db, docID),
    'Direct children (id, name, type) of a project or folder, in their order.',
    {'type': 'object', 'properties': {'docID': {'type': 'string'}}, 'required': ['docID']}),
  'list_doctypes': (lambda db, _: db.dataHierarchy('', 'title'),
    'All docTypes with their titles. Types starting with x are structure: x0 project, x1 folder.',
    {'type': 'object', 'properties': {}}),
  'verify_database': (lambda db, configuration: re.sub(r'\x1b\[[0-9;]*m', '', Backend.checkDB(
                        cast(Backend, SimpleNamespace(db=db, basePath=db.basePath, configuration=configuration)),
                        'text', None, minimal=True)),                                # without terminal colors
    'Check the database and compare it with the files on disk. Reports warnings and errors only. Slow.',
    {'type': 'object', 'properties': {}}),
}

MAX_RESULT_LENGTH = 50_000                                  # characters per tool result: protects the context


class ReadOnlyDB(SqlLiteDB):
  """SqlLiteDB on a read-only connection: no migration, no table creation, SQLite refuses every write"""
  def __init__(self, basePath: Path):                                  # pylint: disable=super-init-not-called
    """Open the database of the project group read-only

    Args:
      basePath (Path): path of the project group
    """
    self.basePath   = basePath
    self.connection = sqlite3.connect(f'{(basePath/"pastaELN.db").as_uri()}?mode=ro', uri=True)
    self.cursor     = self.connection.cursor()


def search(db: ReadOnlyDB, text: str, docType: str = '') -> list[dict[str, str]]:
  """Find items whose name, comment, or tag contains the text

  Args:
    db (ReadOnlyDB): read-only database of the current project group
    text (str): text to search for, case-insensitive
    docType (str): optional docType filter, e.g. measurement or x0; includes its subtypes
  Returns:
    list[dict[str, str]]: at most 50 items with id, name, and type
  """
  pattern = f'%{text}%'
  cmd = 'SELECT id, name, type FROM main WHERE (name LIKE ? OR comment LIKE ? OR id IN ' \
        '(SELECT id FROM tags WHERE tag LIKE ?))'
  parameters = [pattern, pattern, pattern]
  if docType:
    cmd += ' AND (type=? OR type LIKE ?)'
    parameters += [docType, f'{docType}/%']
  db.cursor.execute(f'{cmd} LIMIT 50', parameters)
  return [{'id': i[0], 'name': i[1], 'type': i[2]} for i in db.cursor.fetchall()]


def listChildren(db: ReadOnlyDB, docID: str) -> list[dict[str, str]]:
  """Direct children of a project or folder, in their order

  Args:
    db (ReadOnlyDB): read-only database of the current project group
    docID (str): ID of the project or folder
  Returns:
    list[dict[str, str]]: children with id, name, and type
  """
  db.cursor.execute("SELECT main.id, main.name, main.type FROM branches JOIN main USING(id) "
                    "WHERE branches.stack LIKE '%' || ? || '/' || branches.id ORDER BY branches.child", (docID,))
  return [{'id': i[0], 'name': i[1], 'type': i[2]} for i in db.cursor.fetchall()]


def runTool(db: ReadOnlyDB, configuration: dict[str, Any], name: str, arguments: dict[str, Any]) -> str:
  """Run one tool and return its result as text; exceptions propagate to the caller

  Args:
    db (ReadOnlyDB): read-only database of the current project group
    configuration (dict): configuration, used by verify_database for the scan exclude patterns
    name (str): tool name
    arguments (dict): arguments chosen by the LLM
  Returns:
    str: result, at most MAX_RESULT_LENGTH characters
  """
  result = TOOLS[name][0](db, configuration, **arguments)
  text = result if isinstance(result, str) else json.dumps(result, default=str)
  return text if len(text) <= MAX_RESULT_LENGTH else f'{text[:MAX_RESULT_LENGTH]}\n[truncated]'
