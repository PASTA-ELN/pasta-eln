"""Lab companion: a conversation with an LLM that consults the project group through read-only tools

Only created when the configuration has an active LLM profile and its provider package is installed;
without an API key in the profile, the provider package reads ANTHROPIC_API_KEY / OPENAI_API_KEY
"""
import json
import re
from collections.abc import Callable
from contextlib import closing
from enum import Enum
from pathlib import Path
from typing import Any, cast
import requests
from PySide6.QtCore import QEvent, QObject, Qt, Slot
from PySide6.QtGui import QKeyEvent, QKeySequence, QTextOption
from PySide6.QtWidgets import QHBoxLayout, QPlainTextEdit, QTextEdit, QVBoxLayout
from ..ui.details.context import DetailContext
from ..ui.gui_communicate import Communicate
from ..ui.gui_style import Button, ButtonStyle, Widget, shortcut
from ..ui.wait_dialog import Worker
from .tools import DEFAULT_CONTEXT, SYSTEM_PROMPT, TOOLS, ReadOnlyDB, runTool


class Command(Enum):
  """Commands of the lab companion"""
  ASK      = 1
  NEW_CHAT = 2


class LabCompanion(Widget):
  """Conversation with an LLM that consults the project group through read-only tools"""

  def __init__(self, comm: Communicate):
    """Initialize the lab companion

    Args:
      comm (Communicate): Shared communication object
    """
    super().__init__()
    self.comm = comm
    self.docID = ''
    self.messages: list[Any] = []                                 # conversation in the format of chatProvider
    self.chatProvider = ''
    self.systemPrompt = SYSTEM_PROMPT                                     # with the context index of the chat
    self.transcript: list[str] = []                                                      # Markdown paragraphs
    self.worker: Worker | None = None

    # Widgets
    self.answer = QTextEdit(readOnly=True)
    self.answer.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)    # long IDs: no scrollbar
    self.question = QPlainTextEdit(placeholderText='Question about the project group or the item in Details')
    self.question.setMaximumHeight(self.question.fontMetrics().lineSpacing() * 4)

    # Layout
    mainL = QVBoxLayout(self)
    mainL.addWidget(self.answer)
    questionL = QHBoxLayout()
    questionL.addWidget(self.question)
    buttonL = QVBoxLayout()
    self.askButton = Button('Ask', self, Command.ASK, buttonL, icon='fa5s.paper-plane',
                            tooltip='Ctrl+Return', style=ButtonStyle.HIGHLIGHTED)
    self.newButton = Button('New chat', self, Command.NEW_CHAT, buttonL, icon='fa5s.broom',
                            tooltip='Forget the conversation', style=ButtonStyle.PRIMARY)
    questionL.addLayout(buttonL)
    mainL.addLayout(questionL)

    # Signals
    self.askShortcut = shortcut('Ctrl+Return', self, lambda: self.execute(Command.ASK))
    self.askShortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)   # only while focus is in this
    self.comm.changeDetails.connect(self.onDetailsChanged)
    self.answer.installEventFilter(self)                      # Ctrl+A and Ctrl+C win over item type shortcuts


  def eventFilter(self, watched: QObject, event: QEvent) -> bool:
    """Let the answer select all and copy, although main-window menu shortcuts such as Ctrl+C (an item type) exist

    Args:
      watched (QObject): answer text
      event (QEvent): event
    Returns:
      bool: True if the event was handled
    """
    if event.type() == QEvent.Type.ShortcutOverride and isinstance(event, QKeyEvent) and \
       (event.matches(QKeySequence.StandardKey.Copy) or event.matches(QKeySequence.StandardKey.SelectAll)):
      event.accept()                                             # the answer gets the key press, not the menu
      return True
    return super().eventFilter(watched, event)


  @Slot(object)
  def onDetailsChanged(self, context: DetailContext) -> None:
    """Remember which item Details shows

    Args:
      context (DetailContext): Document shown in Details; empty if Details is hidden
    """
    self.docID = context.docID


  @Slot(str, str)
  def onProgress(self, kind: str, text: str) -> None:
    """Show a tool call, the answer, or an error from the worker thread

    Args:
      kind (str): 'tool', 'answer' (Markdown), 'error' (plain text), or 'done'
      text (str): content to show
    """
    if kind == 'done':
      self.askButton.setEnabled(True)
      self.newButton.setEnabled(True)
      return
    if kind == 'tool' and self.transcript[-1].startswith('*→ '):          # tool calls of one answer: one line
      self.transcript[-1] = f'{self.transcript[-1][:-1]} · {text}*'
    else:
      self.transcript.append({'tool': f'*→ {text}*', 'error': f'**Error:** {text}',
                              'answer': re.sub(r'^#{1,6}\s+(.+)$', r'**\1**\n', text, flags=re.MULTILINE)}[kind])
    self.answer.setMarkdown('\n\n'.join(self.transcript))
    self.answer.verticalScrollBar().setValue(self.answer.verticalScrollBar().maximum())


  def execute(self, command: Command) -> None:
    """Handle a command from a child control

    Args:
      command (Command): command to execute
    """
    if command is Command.NEW_CHAT:
      self.messages, self.transcript = [], []
      self.answer.clear()
      return
    question = self.question.toPlainText().strip()
    if not question:
      return
    llm = self.comm.configuration.get('llm', {})
    profile = llm.get('profiles', {}).get(llm.get('active', ''), {})       # read on each question: switchable
    if not profile.get('model'):
      self.onProgress('error', 'Select an active profile with a model in the configuration.')
      return
    provider, model = profile['provider'], profile['model']
    baseURL, apiKey = profile.get('baseURL') or None, profile.get('key') or None
    maxRounds = llm.get('maxRounds', 10)
    contextURL = llm.get('context', DEFAULT_CONTEXT)
    toolSpecs = [(name, description, schema) for name, (_, description, schema) in TOOLS.items()
                 if contextURL or name != 'read_page']
    basePath = Path(self.comm.configuration['projectGroups'][self.comm.projectGroup]['local']['path'])
    configuration = self.comm.configuration
    if provider != self.chatProvider:                               # message formats differ between providers
      self.messages, self.chatProvider = [], provider
    messages = self.messages
    userText = f'Details shows item {self.docID}\n\n{question}' if self.docID else question

    def converse(progress: Callable[[str, str], None]) -> None:
      """Ask the provider and run its tool calls until it answers; runs in the worker thread

      Args:
        progress (Callable): emits (kind, text) to the UI thread
      """
      start = len(messages)
      if not messages:                                   # new chat: read the index again, it may have changed
        self.systemPrompt = SYSTEM_PROMPT
        if contextURL:
          try:
            reply = requests.get(contextURL, timeout=10)
            reply.raise_for_status()
            self.systemPrompt += f'\n\nContext index at {contextURL}; read its pages with read_page when they ' \
                                 f'help to answer:\n{reply.text}'
          except requests.RequestException:                              # offline: answer without the context
            pass

      def call(name: str, arguments: dict[str, Any]) -> tuple[str, bool]:
        """Run one tool call, report it, and return (result, failed)"""
        progress('tool', name)
        try:
          return runTool(db, configuration, name, arguments), False
        except Exception as error:                     # unknown tool, bad arguments, database: the LLM adapts
          return f'{type(error).__name__}: {error}', True

      try:
        db = ReadOnlyDB(basePath)
        with closing(db.connection):
          if provider == 'anthropic':
            import anthropic
            claude = anthropic.Anthropic(api_key=apiKey)
            tools = [{'name': name, 'description': description, 'input_schema': schema}
                     for name, description, schema in toolSpecs]
            messages.append({'role': 'user', 'content': userText})
            for _ in range(maxRounds):
              response = claude.messages.create(model=model, max_tokens=16000, system=self.systemPrompt,
                                                tools=tools, messages=messages)
              messages.append({'role': 'assistant', 'content': response.content})      # keeps thinking blocks
              if response.stop_reason != 'tool_use':
                text = ''.join(block.text for block in response.content if block.type == 'text')
                progress('answer', text or f'No answer (stop reason: {response.stop_reason})')
                return
              results = []
              for block in response.content:
                if block.type == 'tool_use':
                  result, failed = call(block.name, cast(dict[str, Any], block.input))
                  results.append({'type': 'tool_result', 'tool_use_id': block.id, 'content': result,
                                  'is_error': failed})
              messages.append({'role': 'user', 'content': results})               # all results in one message
          else:
            import openai
            chat = openai.OpenAI(api_key=apiKey, base_url=baseURL).chat
            tools = [{'type': 'function', 'function': {'name': name, 'description': description,
                                                       'parameters': schema}}
                     for name, description, schema in toolSpecs]
            if not messages:
              messages.append({'role': 'system', 'content': self.systemPrompt})
            messages.append({'role': 'user', 'content': userText})
            for _ in range(maxRounds):
              completion = chat.completions.create(model=model, messages=messages,
                                                   tools=tools)                       # type: ignore[arg-type]
              message = completion.choices[0].message
              messages.append(message.model_dump(exclude_none=True))
              if not message.tool_calls:
                progress('answer', message.content or 'No answer')
                return
              for toolCall in message.tool_calls:
                if toolCall.type != 'function':                              # only function tools are offered
                  continue
                result, _ = call(toolCall.function.name, json.loads(toolCall.function.arguments or '{}'))
                messages.append({'role': 'tool', 'tool_call_id': toolCall.id, 'content': result})
        del messages[start:]                             # unanswered tool calls would break the next question
        progress('error', f'No answer after {maxRounds} tool rounds; raise the maximum in the configuration')
      except Exception as error:                          # network, authentication, model, and context errors
        del messages[start:]
        progress('error', f'{type(error).__name__}: {error}')
      finally:
        progress('done', '')

    self.transcript += ['---', f'**You:** {question}'] if self.transcript else [f'**You:** {question}']
    self.answer.setMarkdown('\n\n'.join(self.transcript))
    self.question.clear()
    self.askButton.setEnabled(False)
    self.newButton.setEnabled(False)
    self.worker = Worker(converse)
    self.worker.progress.connect(self.onProgress)
    self.worker.start()
