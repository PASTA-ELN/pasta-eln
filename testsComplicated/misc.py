from pasta_eln.backend_worker.elab_ftw_sync import MERGE_LABELS
from tests.helpers import callServer


# known problems of the repository servers: status code or text in the error -> cause
REPOSITORY_ERRORS:dict[int | str, str] = {
    f'{prefix} {code}':cause
    for code, cause in {429:'rate limit: wait', 502:'server error', 503:'server error', 504:'server error'}.items()
    for prefix in ('Status:', 'deposition/dataset:', 'Uploading file:', 'Publishing:')}
REPOSITORY_ERRORS |= {'Too Many Requests':'rate limit: wait', 'Bad Gateway':'server error',
                      'Service Unavailable':'server error', 'Gateway Timeout':'server error',
                      'Gateway Time-out':'server error'}


def callRepository(server, call, caplog):
  '''callServer for a repository: its client returns and logs errors instead of raising them'''
  start = len(caplog.records)
  def callWithLog():
    try:
      call()
    except AssertionError as error:
      logged = [record.getMessage() for record in caplog.records[start:]]
      raise AssertionError(' '.join([str(error)] + logged)) from error
    return True
  if callServer(server, callWithLog, REPOSITORY_ERRORS) is None:
    del caplog.records[start:]                                          # errors logged by this server
