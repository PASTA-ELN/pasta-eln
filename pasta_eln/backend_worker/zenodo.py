""" Interactions with Zenodo repository """
import logging
from datetime import datetime
from typing import Any
import requests
from .repository import RepositoryClient


class ZenodoClient(RepositoryClient):
  """ Interactions with Zenodo repository """
  def __init__(self, serverUrl: str, apiToken: str) -> None:
    """
    Initializes the client

    Args:
        serverUrl (str): The URL of the server
      apiToken (str): repository API token
    """
    super().__init__(serverUrl, apiToken)
    self.headers1 = {'Content-Type': 'application/json', 'Authorization': f"Bearer {apiToken}"}
    self.headers2 = {'Authorization': f"Bearer {apiToken}"}


  def checkServer(self) -> tuple[bool, str]:
    """
    Checks if the server accepts the API key, at the address that the upload uses

    Returns:
      tuple[bool, str]: Connection-test success and its diagnostic message
    """
    resp = requests.get(f'{self.serverUrl}/api/deposit/depositions', params={'size':1}, headers=self.headers1, timeout=10)
    if resp.status_code == 200 and isinstance(resp.json(), list):
      return True, 'Zenodo accepts the API key'
    return False, f'{self.serverUrl} does not accept this API key. Status: {resp.status_code}'


  def checkAPIKey(self) -> bool:
    """
    Checks if the given API token is valid

    Explanation:
        This method checks if the provided API token is valid by making a request to the server
        It logs the server URL and sends a GET request to the token endpoint with the API token
        It returns True if the response is successful and the status code is not 401, 403, or 500

    Returns:
        bool: True if the API token is valid, False otherwise
    """
    resp = requests.get(f"{self.serverUrl}", headers=self.headers1, timeout=10)
    return resp.ok


  def uploadRepository(self, metadata:dict[str,Any], filePath:str) -> tuple[bool, str]:
    """
    Uploads a file and metadata to become a dataset

    Args:
      metadata (dict): metadata to this file according to Zenodo standard
      filePath (str): The absolute path to the file to be uploaded

    Returns:
      tuple: success of function, message
    """
    serverUrl = f"{self.serverUrl}/api/deposit/depositions"
    # Define the API URLs and headers based on the repository kind
    # Step 1: Create the deposition with metadata
    resp = requests.post(serverUrl, json=metadata, headers=self.headers1, timeout=10)
    if resp.status_code != 201:
      logging.error('Creating deposition/dataset: %s %s', resp.status_code, resp.text)
      return False, f'Error creating the dataset: {resp.text}'
    deposition = resp.json()
    persistentID = deposition['id']
    # print(f"Deposition created: {persistentID}")

    # Define the API URLs and headers based on the repository kind
    with open(filePath, 'rb') as f:
      files = {'file': f}
      fileUploadUrl = f"{serverUrl}/{persistentID}/files"
      publishUrl = f"{serverUrl}/{persistentID}/actions/publish"

      # Step 2: Upload a file
      resp = requests.post(fileUploadUrl, files=files, headers=self.headers2, timeout=10)
    if resp.status_code != 201:
      logging.error('Uploading file: %s %s', resp.status_code, resp.text)
      return False, f'Error uploading the file: {resp.text}'
    # print("File uploaded successfully:")

    # Step 3: Publish the deposition
    resp = requests.post(publishUrl, headers=self.headers1, timeout=10)
    if resp.status_code != 202:
      logging.error('Publishing: %s %s', resp.status_code, resp.text)
      return False, f'Error publishing the dataset: {resp.text}'
    return True, f'Published: {resp.json()["doi"]}, {resp.json()["doi_url"]}'


  def prepareMetadata(self, metadata:dict[str,Any]) -> dict[str,Any]:
    """
    Prepares the metadata for uploading

    Args:
        metadata (dict): The metadata to be prepared

    Returns:
        dict: The prepared metadata
    """
    author = metadata['author']
    metadataZenodo = {
        'title': metadata['title'],
        'upload_type': 'dataset',
        'description': metadata['description'],
        'creators': [
            {'name': f"{author['last']}, {author['first']}",
             'affiliation': next((i['organization'] for i in author['organizations']), ''),
             'orcid': author['orcid'],
             'email': author['email']},
        ],
        'keywords': metadata['keywords'],
        'communities': [
            {'identifier': metadata['category']},
        ],
        'publication_date': datetime.now().strftime('%Y-%m-%d'),
        'access_right': 'open',
        'license': 'CC-BY-4.0'
      }
    return {'metadata': metadata['additional']|metadataZenodo}
