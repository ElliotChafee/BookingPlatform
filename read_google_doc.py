import os
import google.auth
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# If modifying these scopes, delete the token.json file
SCOPES = ['https://www.googleapis.com/auth/documents.readonly']

# Path to your OAuth JSON
CREDENTIALS_PATH = 'credentials/google_oauth.json'
TOKEN_PATH = 'credentials/token.json'


def get_credentials():
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())
    return creds


def read_google_doc(doc_id):
    creds = get_credentials()
    service = build('docs', 'v1', credentials=creds)
    doc = service.documents().get(documentId=doc_id).execute()

    print("==== DOCUMENT CONTENTS ====")
    for element in doc.get('body').get('content'):
        if 'paragraph' in element:
            for run in element['paragraph'].get('elements', []):
                text = run.get('textRun', {}).get('content')
                if text:
                    print(text.strip())


if __name__ == '__main__':
    sample_doc_id = '1vabkIPIP9LqeMbsopE4jKSwpucYb9S-R5joupzKULCs'
    read_google_doc(sample_doc_id)
