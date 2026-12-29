""" Shared helpers for the GUI/backend tests """
import warnings
from typing import Any
from collections.abc import Callable
import requests
from PySide6.QtCore import QObject, Qt, SignalInstance


class Receiver(QObject):
  """ Collect the arguments of a signal in the thread of this object: the main thread """
  def __init__(self) -> None:
    super().__init__()
    self.received:list[tuple[Any, ...]] = []

  def receive(self, *args:Any) -> None:
    """ Slot for any signal
    Args:
      args (Any): signal arguments
    """
    self.received.append(args)


def waitForWorker(qtbot:Any, signal:SignalInstance, trigger:Callable[[], Any],
                  check:Callable[..., bool]=lambda *_: True, timeout:int=30_000) -> tuple[Any, ...]:
  """ Run trigger and wait for a matching worker signal
  - unlike qtbot.waitSignal, which handles a worker signal in the worker thread and cannot stop its timer

  Args:
    qtbot (QtBot): pytest-qt fixture
    signal (SignalInstance): signal of the backend worker
    trigger (Callable): action that causes the signal
    check (Callable): receives the signal arguments; True if this is the awaited signal
    timeout (int): maximum waiting time in ms

  Returns:
    tuple: arguments of the matching signal
  """
  receiver = Receiver()
  signal.connect(receiver.receive, Qt.ConnectionType.QueuedConnection)
  trigger()
  qtbot.waitUntil(lambda: any(check(*args) for args in receiver.received), timeout=timeout)
  signal.disconnect(receiver.receive)
  return next(args for args in receiver.received if check(*args))


def waitForBackend(qtbot:Any, comm:Any, timeout:int=30_000) -> None:
  """ Wait until the backend worker has finished initialize()
  - create a MainWindow before calling this: it builds its tabs on docTypesChanged, which is sent during the wait
  - Do not inline this function, contradicting the rule in AGENTS.md

  Args:
    qtbot (QtBot): pytest-qt fixture
    comm (Communicate): communication object whose backend is started
    timeout (int): maximum waiting time in ms
  """
  qtbot.waitUntil(lambda: bool(comm.docTypesTitles) and
                  set(comm.dataHierarchyNodes) >= set(comm.docTypesTitles), timeout=timeout)


def callServer(server:str, call:Callable[[], Any], errors:dict[int | str, str]) -> Any:
  """ Run a call that needs a server: warn instead of fail for the declared problems of that server
  - unreachable and time-out are problems of every server; all other problems are declared by the caller

  Args:
    server (str): name of the server, used in the warning
    call (Callable): function that uses the server
    errors (dict): status code (int) or text in error or reply (str) -> cause, and how to alleviate if possible

  Returns:
    Any: result of the call; None if the server could not be tested
  """
  try:
    return call()
  except Exception as error:
    if isinstance(error, requests.exceptions.SSLError):
      raise
    response = getattr(error, 'response', None)                        # HTTPError: status code and reply
    status = None if response is None else response.status_code
    text = f"{error} {getattr(error, 'doc', '')} {'' if response is None else response.text}"    # doc: not JSON
    if isinstance(error, (requests.ConnectionError, requests.Timeout)):
      reason = f'unreachable ({type(error).__name__})'
    else:
      reasons = [cause for key, cause in errors.items() if key==status or (isinstance(key, str) and key in text)]
      if not reasons:
        raise
      reason = f'{status or type(error).__name__}: {reasons[0]}'
    warnings.warn(f'{server} not tested: {reason}. Server problem, do not change code.')
    return None
