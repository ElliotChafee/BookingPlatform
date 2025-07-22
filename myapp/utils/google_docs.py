from googleapiclient.discovery import build

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
import os

SCOPES = ['https://www.googleapis.com/auth/documents.readonly']
CREDENTIALS_PATH = os.path.join('credentials', 'google_oauth.json')
TOKEN_PATH = os.path.join('credentials', 'token.json')

from copy import deepcopy

def get_credentials():
    creds = None

    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
        print("Token loaded. Expired:", creds.expired, "| Has refresh token:", bool(creds.refresh_token))

        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                # Deepcopy preserves the refresh token
                updated = deepcopy(creds)
                if not updated.refresh_token:
                    updated.refresh_token = creds.refresh_token

                with open(TOKEN_PATH, 'w') as token:
                    token.write(updated.to_json())
                print("Refreshed token saved.")
            except Exception as e:
                print("Refresh failed:", str(e))
                raise
    else:
        flow = InstalledAppFlow.from_client_secrets_file(
            CREDENTIALS_PATH,
            SCOPES
        )
        creds = flow.run_local_server(
            port=0,
            access_type='offline',
            prompt='consent'
        )

        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())
        print("New token created and saved.")

    return creds



def get_google_doc_content(doc_id):
    creds = get_credentials()
    service = build('docs', 'v1', credentials=creds)
    doc = service.documents().get(documentId=doc_id).execute()

    text_blocks = []
    first_image_url = None

    # --- Image lookup ---
    inline_objects = doc.get("inlineObjects", {})

    for element in doc.get('body').get('content', []):
        if 'paragraph' in element:
            for run in element['paragraph'].get('elements', []):
                text = run.get('textRun', {}).get('content')
                if text:
                    text_blocks.append(text.strip())

                # If image
                if 'inlineObjectElement' in run:
                    obj_id = run['inlineObjectElement']['inlineObjectId']
                    try:
                        embedded = inline_objects[obj_id]
                        image = embedded['inlineObjectProperties']['embeddedObject']
                        content_uri = image.get('imageProperties', {}).get('contentUri')
                        if content_uri and not first_image_url:
                            first_image_url = content_uri
                    except KeyError:
                        continue

    return {
        "text": "\n".join(text_blocks),
        "image_url": first_image_url
    }



