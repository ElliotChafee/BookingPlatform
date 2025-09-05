from dotenv import load_dotenv
load_dotenv()


import os
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/documents.readonly']

def get_credentials():
    creds_dict = {
        "token": None,  # no access token, force refresh
        "refresh_token": os.environ["GOOGLE_REFRESH_TOKEN"],
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
    }

    creds = Credentials.from_authorized_user_info(creds_dict, SCOPES)
    creds.refresh(Request())  # refreshes to get a valid access token
    print("=== RENDER REFRESH TOKEN:", os.environ.get("GOOGLE_REFRESH_TOKEN"))
    return creds


def read_google_doc(doc_id):
    creds = get_credentials()
    service = build('docs', 'v1', credentials=creds)
    doc = service.documents().get(documentId=doc_id).execute()

    print("==== DOCUMENT CONTENTS ====")
    for element in doc.get('body').get('content', []):
        if 'paragraph' in element:
            for run in element['paragraph'].get('elements', []):
                text = run.get('textRun', {}).get('content')
                if text:
                    print(text.strip())
    print("=== RENDER REFRESH TOKEN:", os.environ.get("GOOGLE_REFRESH_TOKEN"))



if __name__ == '__main__':
    sample_doc_id = '1vabkIPIP9LqeMbsopE4jKSwpucYb9S-R5joupzKULCs'
    read_google_doc(sample_doc_id)
