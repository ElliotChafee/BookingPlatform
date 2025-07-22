import os
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/drive.metadata.readonly']
CREDENTIALS_PATH = 'credentials/google_oauth.json'
TOKEN_PATH = 'credentials/token_drive.json'

def get_credentials():
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    else:
        flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
        creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())
    return creds

def list_docs_in_folder(folder_id):
    creds = get_credentials()
    service = build('drive', 'v3', credentials=creds)

    query = f"'{folder_id}' in parents and mimeType = 'application/vnd.google-apps.document'"
    results = service.files().list(q=query, pageSize=100, fields="files(id, name)").execute()
    items = results.get('files', [])

    print("\n=== Google Docs in Folder ===")
    for item in items:
        print(f"{item['name']} - {item['id']}")

if __name__ == '__main__':
    folder_id = '1vsriWM7W6F_92IxuoWzir2W5yC0C-J6w'
    list_docs_in_folder(folder_id)
