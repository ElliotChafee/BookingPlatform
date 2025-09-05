from google_auth_oauthlib.flow import InstalledAppFlow
import json

SCOPES = ['https://www.googleapis.com/auth/documents.readonly']
CREDENTIALS_FILE = 'credentials/google_oauth.json'

flow = InstalledAppFlow.from_client_secrets_file(
    CREDENTIALS_FILE,
    scopes=SCOPES
)

creds = flow.run_local_server(port=0, access_type='offline', prompt='consent')

# Print the new credentials
print("\n✅ COPY THESE INTO YOUR .env FILE:")
print("GOOGLE_REFRESH_TOKEN=" + creds.refresh_token)
print("GOOGLE_CLIENT_ID=" + creds.client_id)
print("GOOGLE_CLIENT_SECRET=" + creds.client_secret)
