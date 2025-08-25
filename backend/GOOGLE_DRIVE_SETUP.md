# Google Drive API Setup Instructions

To use the Google Drive integration feature, you need to enable the Google Drive API in your Google Cloud Console.

## Step-by-Step Setup:

### 1. Go to Google Cloud Console
Visit: https://console.developers.google.com/apis/api/drive.googleapis.com/overview

### 2. Select or Create a Project
- If you have an existing project, select it from the dropdown
- If you don't have a project, create a new one

### 3. Enable the Google Drive API
- Click the **"ENABLE"** button on the Google Drive API page
- Wait for the API to be enabled (this usually takes a few seconds)

### 4. Verify Your API Key
- Make sure your `GOOGLE_API_KEY` environment variable is set correctly
- The same API key used for Gemini should work for Drive API

### 5. Wait for Propagation
- After enabling the API, wait 2-5 minutes for the changes to propagate
- Then try using the Drive integration again

## Testing the Integration

Once the API is enabled, you can test with any publicly shared Google Drive link:
- Individual files: `https://drive.google.com/file/d/FILE_ID/view`
- Folders: `https://drive.google.com/drive/folders/FOLDER_ID`

## Troubleshooting

**Error: "Drive API has not been used in project"**
- Follow steps 1-3 above to enable the API

**Error: "Forbidden" or "Access Denied"**
- Make sure the Drive files/folders are publicly accessible
- Check that your API key has the correct permissions

**Error: "File not found"**
- Verify the Drive link is correct and publicly shared
- Try accessing the link in an incognito browser window

## Current API Limitations

- Only works with publicly shared Drive files/folders
- OAuth authentication not implemented (uses API key only)
- Rate limits apply based on your Google Cloud project quotas

For production use, consider implementing OAuth 2.0 authentication for private files.