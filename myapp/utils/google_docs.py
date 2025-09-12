from google.oauth2 import service_account
from googleapiclient.discovery import build
import os

SCOPES = ["https://www.googleapis.com/auth/documents.readonly"]

def get_credentials():
    print("=== get_credentials called from RENDER ===")
    service_account_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "/etc/secrets/service-account.json")

    creds = service_account.Credentials.from_service_account_file(
        service_account_path, scopes=SCOPES
    )
    return creds

def get_google_doc_content(doc_id):
    creds = get_credentials()
    service = build("docs", "v1", credentials=creds)
    doc = service.documents().get(documentId=doc_id).execute()

    text_blocks = []
    first_image_url = None
    inline_objects = doc.get("inlineObjects", {})

    for element in doc.get("body").get("content", []):
        if "paragraph" in element:
            for run in element["paragraph"].get("elements", []):
                text = run.get("textRun", {}).get("content")
                if text:
                    text_blocks.append(text.strip())
                if "inlineObjectElement" in run:
                    obj_id = run["inlineObjectElement"]["inlineObjectId"]
                    try:
                        embedded = inline_objects[obj_id]
                        image = embedded["inlineObjectProperties"]["embeddedObject"]
                        content_uri = image.get("imageProperties", {}).get("contentUri")
                        if content_uri and not first_image_url:
                            first_image_url = content_uri
                    except KeyError:
                        continue

    return {
        "text": "\n".join(text_blocks),
        "image_url": first_image_url,
    }