#!/usr/bin/python3
"""TEST using the FULL set of python-requirements: create the default example that all installations create and verify it thoroughly """
import asyncio
from contextlib import redirect_stdout
from io import StringIO
import logging
import unittest
import warnings
from pasta_eln.configuration_file import getRORIDLabel, getORCIDName
from pasta_eln.add_ons.definition_autofill import getFirstWikidataEntry
from pasta_eln.ui.definitions.terminology_lookup_service import TerminologyLookupService
from .helpers import callServer

class TestStringMethods(unittest.TestCase):
  """
  derived class for this test
  """
  def test_main(self):
    """
    main function
    """
    # These are deliberately live integration checks. They verify that the public services
    # currently work; an outage or changed response should be reported rather than masked
    warnings.filterwarnings('ignore', message='numpy.ufunc size changed')
    warnings.filterwarnings('ignore', message='invalid escape sequence')
    warnings.filterwarnings('ignore', category=ResourceWarning, module='PIL')
    warnings.filterwarnings('ignore', category=ImportWarning)
    for package in ['urllib3', 'requests', 'asyncio', 'PIL', 'matplotlib.font_manager']:
      logging.getLogger(package).setLevel(logging.WARNING)
    logging.info('Start 99 test')

    # ROR: no alternative server
    rorErrors:dict[int | str, str] = {429:'rate limit of 2000 requests per 5 minutes and IP: wait',
                                      502:'ROR server error', 503:'ROR server error', 504:'ROR server error'}
    for rorID, label in [('02nv7yv05', 'Forschungszentrum Jülich'),
                         ('042nb2s44', 'Massachusetts Institute of Technology')]:
      answer = callServer('ROR', lambda i=rorID: getRORIDLabel(i), rorErrors)
      assert answer in (None, label), f'RORID lookup failed: {answer}'    # None: not tested, warning is shown

    # ORCID: no alternative server; anonymous use: 12 requests per second, 25000 reads per day and IP
    orcidErrors:dict[int | str, str] = {429:'daily quota of this IP is used up: wait until tomorrow',
                                        503:'too many requests at once, or server down: wait',
                                        502:'ORCID server error', 504:'ORCID server error'}
    for orcid, person in [('0000-0003-0930-082X', ('Steffen','Brinckmann')),
                          ('0000-0001-8940-2361', ('Ruth','Schwaiger'))]:
      name = callServer('ORCID', lambda i=orcid: getORCIDName(i), orcidErrors)
      assert name in (None, person), f'ORCID lookup failed: {name}'

    # Wikimedia reports these errors with status 200
    wikimediaErrors:dict[int | str, str] = dict.fromkeys(
        ['ratelimited', 'maxlag', 'readonly', 'internal_api_error', 'backend-error'], 'Wikimedia server error: wait')

    # Add-on form-auto.py cannot be tested since it requires secret API key
    # Wikidata: no alternative server
    # - getFirstWikidataEntry does not raise, it prints the status code and returns ''
    wikidataErrors:dict[int | str, str] = {
        f'Error in html request: {code} ':cause for code, cause in {
            429:'Wikimedia rate limit: wait',
            403:'blocked as bot: check User-Agent against the Wikimedia policy',
            502:'Wikimedia server error', 503:'Wikimedia server error', 504:'Wikimedia server error'}.items()}
    wikidataErrors |= wikimediaErrors | {'"search":[]':'empty answer'}
    for term, entity in [('water', 'Q283'), ('glucose', 'Q37525')]:
      def checkWikidata(term=term, entity=entity):
        with redirect_stdout(StringIO()) as printed:
          answer = getFirstWikidataEntry(term)
        assert answer==f'http://www.wikidata.org/entity/{entity}', f'Wikidata lookup failed: {answer} {printed.getvalue()}'
        return True
      callServer('Wikidata', checkWikidata, wikidataErrors)


    # pasta_eln/ui/definitions/terminology_lookup_service.py:
    noConnection = {text:'no connection' for text in ['NewConnectionError', 'NameResolutionError',
                                                     'ConnectTimeoutError', 'Read timed out', 'Connection aborted']}
    def serverDown(name):
      return {f': {code} ':f'{name} server error' for code in (502, 503, 504)}
    wikimedia = {': 429 ':'Wikimedia rate limit: wait',
                 ': 403 ':'blocked as bot: check User-Agent against the Wikimedia policy'} | wikimediaErrors
    services = {                                                # service: short name, known problems
        'ontology_lookup_service': ('OLS',   noConnection | serverDown('OLS') | {': 429 ':'rate limit: wait'}),
        'tib_terminology_service': ('TIB',   noConnection | serverDown('TIB') | {': 429 ':'rate limit: wait'}),
        'wikipedia':               ('wiki',  noConnection | serverDown('Wikimedia') | wikimedia),
        'wikidata':                ('wikiD', noConnection | serverDown('Wikimedia') | wikimedia)}
    tsService = TerminologyLookupService()
    emptyAnswers:list[str] = []                                   # services without results and without error
    for searchTerm in ['force','strain']:  #always use two terms
      answers = []
      found = set()
      eventLoop = asyncio.new_event_loop()
      asyncio.set_event_loop(eventLoop)
      if lookupResults := eventLoop.run_until_complete(tsService.doLookup(searchTerm)):
        for service in lookupResults:
          for result in service['results']:
            serviceShort = services[service['name']][0]
            answers.append(f"{result['iri'][:30]:<30} {serviceShort:<5}  {result['information'][:100]}")
            found.add(service['name'])
      listStr = '\n - '.join(answers)
      print(f'Search term: {searchTerm} \n - {listStr}')
      print('Services used:', ', '.join(sorted(services[i][0] for i in found)),'\n')
      for serviceName, (short, knownErrors) in services.items():
        def check(wanted=serviceName):
          errors = [i for i in tsService.errors if f'querying {wanted}:' in i]
          assert wanted in found or not errors, f'Terminology lookup failed: {errors}'
          return True
        if callServer(short, check, knownErrors) and serviceName not in found:
          emptyAnswers.append(short)
    # one empty answer is a server problem; empty answers for both terms: the format of the reply changed
    for short in set(emptyAnswers):
      assert emptyAnswers.count(short)==1, f'{short}: no results for any search term'
      warnings.warn(f'{short} returned no results for one search term. Server problem, do not change code.')


    # elabFTW API is tested in testComplicated since it requires a secret API key. Hence do not test
    # - pasta_eln/ui/config/project_group.py;
    # - pasta_eln/backend_worker/elab_ftw_api.py

    # pasta_eln/backend_worker/input_output.py cannot be tested since it requires a specific location to test, which is known at this point in time

    # zenodo and dataverse API are tested in testComplicated since they require secret API keys
