import re
import io
import os
from typing import List, Dict, Tuple, Optional
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.http import MediaIoBaseDownload
import requests
from file_processor import process_uploaded_file


class GoogleDriveClient:
    """Google Drive integration for fetching and processing documents"""
    
    # Scopes needed for Drive access
    SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
    
    def __init__(self, credentials_file: str = None):
        self.service = None
        self.credentials_file = credentials_file
        
    def authenticate(self) -> bool:
        """Authenticate with Google Drive using OAuth or API key"""
        try:
            # Try Drive-specific API key first, then fallback to general Google API key
            api_key = os.getenv('GOOGLE_DRIVE_API_KEY') or os.getenv('GOOGLE_API_KEY')
            if not api_key:
                print("Error: Neither GOOGLE_DRIVE_API_KEY nor GOOGLE_API_KEY found in environment variables")
                return False
            
            print(f"Using API key for Drive authentication: {api_key[:10]}...")
            self.service = build('drive', 'v3', developerKey=api_key)
            return True
        except Exception as e:
            print(f"Authentication failed: {e}")
            if "Drive API has not been used" in str(e) or "accessNotConfigured" in str(e):
                print("\n=== GOOGLE DRIVE API SETUP REQUIRED ===")
                print("1. Go to: https://console.developers.google.com/apis/api/drive.googleapis.com/overview")
                print("2. Select your project or create a new one")
                print("3. Click 'ENABLE' to enable the Google Drive API")
                print("4. Wait a few minutes for the API to propagate")
                print("5. Try again")
                print("=====================================\n")
            return False
    
    def extract_file_id(self, drive_url: str) -> Tuple[Optional[str], str]:
        """
        Extract file/folder ID from Google Drive URL
        
        Args:
            drive_url: Google Drive URL
            
        Returns:
            Tuple of (file_id, type) where type is 'file' or 'folder'
        """
        # Common Drive URL patterns
        patterns = [
            # File view: https://drive.google.com/file/d/FILE_ID/view
            (r'drive\.google\.com/file/d/([a-zA-Z0-9-_]+)', 'file'),
            # Folder view: https://drive.google.com/drive/folders/FOLDER_ID
            (r'drive\.google\.com/drive/folders/([a-zA-Z0-9-_]+)', 'folder'),
            # Open URL: https://drive.google.com/open?id=FILE_ID
            (r'drive\.google\.com/open\?id=([a-zA-Z0-9-_]+)', 'file'),
            # Direct file ID
            (r'^([a-zA-Z0-9-_]{25,})$', 'file')
        ]
        
        for pattern, file_type in patterns:
            match = re.search(pattern, drive_url)
            if match:
                return match.group(1), file_type
        
        return None, 'unknown'
    
    def get_file_metadata(self, file_id: str) -> Optional[Dict]:
        """Get metadata for a file or folder"""
        try:
            file_metadata = self.service.files().get(
                fileId=file_id,
                fields='id,name,mimeType,size,parents,webViewLink'
            ).execute()
            return file_metadata
        except Exception as e:
            print(f"Error getting file metadata: {e}")
            return None
    
    def list_folder_contents(self, folder_id: str) -> List[Dict]:
        """List all files in a folder recursively"""
        try:
            files = []
            page_token = None
            
            while True:
                # Query for files in the folder
                results = self.service.files().list(
                    q=f"'{folder_id}' in parents and trashed=false",
                    fields="nextPageToken, files(id,name,mimeType,size,parents,webViewLink)",
                    pageToken=page_token
                ).execute()
                
                items = results.get('files', [])
                files.extend(items)
                
                page_token = results.get('nextPageToken')
                if not page_token:
                    break
            
            # Recursively get files from subfolders
            all_files = []
            for file_item in files:
                if file_item['mimeType'] == 'application/vnd.google-apps.folder':
                    # Recursively get files from subfolder
                    subfolder_files = self.list_folder_contents(file_item['id'])
                    all_files.extend(subfolder_files)
                else:
                    all_files.append(file_item)
            
            return all_files
            
        except Exception as e:
            print(f"Error listing folder contents: {e}")
            return []
    
    def download_file(self, file_id: str, mime_type: str) -> Tuple[Optional[bytes], str]:
        """
        Download file content from Google Drive
        
        Args:
            file_id: Google Drive file ID
            mime_type: MIME type of the file
            
        Returns:
            Tuple of (file_content_bytes, actual_mime_type)
        """
        try:
            # Handle Google Docs, Sheets, Slides - export as appropriate format
            if mime_type == 'application/vnd.google-apps.document':
                # Export Google Doc as DOCX
                request = self.service.files().export_media(
                    fileId=file_id,
                    mimeType='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
                )
                actual_mime_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            elif mime_type == 'application/vnd.google-apps.spreadsheet':
                # Export Google Sheet as XLSX
                request = self.service.files().export_media(
                    fileId=file_id,
                    mimeType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                actual_mime_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            elif mime_type == 'application/vnd.google-apps.presentation':
                # Export Google Slides as PPTX
                request = self.service.files().export_media(
                    fileId=file_id,
                    mimeType='application/vnd.openxmlformats-officedocument.presentationml.presentation'
                )
                actual_mime_type = 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
            else:
                # Regular file download
                request = self.service.files().get_media(fileId=file_id)
                actual_mime_type = mime_type
            
            file_io = io.BytesIO()
            downloader = MediaIoBaseDownload(file_io, request)
            
            done = False
            while done is False:
                status, done = downloader.next_chunk()
                
            file_content = file_io.getvalue()
            return file_content, actual_mime_type
            
        except Exception as e:
            print(f"Error downloading file {file_id}: {e}")
            return None, mime_type
    
    def process_drive_url(self, drive_url: str) -> Tuple[List[Dict], List[str]]:
        """
        Process a Google Drive URL and return all documents with their content
        
        Args:
            drive_url: Google Drive URL (file or folder)
            
        Returns:
            Tuple of (processed_documents, errors)
        """
        if not self.authenticate():
            return [], ["Failed to authenticate with Google Drive. Please ensure the Google Drive API is enabled in your Google Cloud Console and try again."]
        
        file_id, url_type = self.extract_file_id(drive_url)
        if not file_id:
            return [], ["Invalid Google Drive URL"]
        
        # Get initial metadata
        metadata = self.get_file_metadata(file_id)
        if not metadata:
            return [], ["Could not access the Drive file/folder. Check permissions."]
        
        # Collect all files to process
        files_to_process = []
        
        if metadata['mimeType'] == 'application/vnd.google-apps.folder':
            # It's a folder - get all files
            print(f"Processing folder: {metadata['name']}")
            files_to_process = self.list_folder_contents(file_id)
        else:
            # It's a single file
            files_to_process = [metadata]
        
        print(f"Found {len(files_to_process)} files to process")
        
        # Process each file
        processed_documents = []
        errors = []
        
        for file_item in files_to_process:
            try:
                # Skip folders and unsupported file types
                if file_item['mimeType'] == 'application/vnd.google-apps.folder':
                    continue
                
                print(f"Processing: {file_item['name']} ({file_item['mimeType']})")
                
                # Download file content
                file_content, actual_mime_type = self.download_file(
                    file_item['id'], 
                    file_item['mimeType']
                )
                
                if file_content:
                    # Process the file using our existing file processor
                    try:
                        text_content, file_metadata = process_uploaded_file(
                            file_item['name'], 
                            file_content
                        )
                        
                        # Add Drive metadata
                        file_metadata.update({
                            'drive_file_id': file_item['id'],
                            'drive_web_link': file_item.get('webViewLink', ''),
                            'original_mime_type': file_item['mimeType'],
                            'drive_size': file_item.get('size', 0)
                        })
                        
                        processed_documents.append({
                            'filename': file_item['name'],
                            'content': text_content,
                            'metadata': file_metadata,
                            'source': 'google_drive'
                        })
                        
                    except Exception as e:
                        errors.append(f"Error processing {file_item['name']}: {str(e)}")
                else:
                    errors.append(f"Could not download {file_item['name']}")
                    
            except Exception as e:
                errors.append(f"Error with file {file_item.get('name', 'unknown')}: {str(e)}")
        
        return processed_documents, errors


# Utility functions for main application
async def process_drive_url(drive_url: str) -> Tuple[List[Dict], List[str]]:
    """
    Main function to process Google Drive URLs
    
    Args:
        drive_url: Google Drive URL
        
    Returns:
        Tuple of (processed_documents, errors)
    """
    client = GoogleDriveClient()
    return client.process_drive_url(drive_url)


def is_drive_url(url: str) -> bool:
    """Check if a URL is a Google Drive URL"""
    drive_patterns = [
        r'drive\.google\.com',
        r'docs\.google\.com'
    ]
    
    for pattern in drive_patterns:
        if re.search(pattern, url, re.IGNORECASE):
            return True
    return False