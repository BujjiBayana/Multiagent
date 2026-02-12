import urllib.request
import urllib.parse
import urllib.error
import json
import os
import mimetypes

BASE_URL = "http://127.0.0.1:5000"
TEST_FILE = "bpmn_tool/test_diagram.bpmn"

def multipart_encode(filename, file_content):
    boundary = '---------------------------1234567890'
    body = []
    body.append(f'--{boundary}'.encode())
    body.append(f'Content-Disposition: form-data; name="file"; filename="{os.path.basename(filename)}"'.encode())
    body.append('Content-Type: application/xml'.encode())
    body.append(b'')
    body.append(file_content)
    body.append(f'--{boundary}--'.encode())
    body.append(b'')
    return b'\r\n'.join(body), boundary

def test_flow():
    if not os.path.exists(TEST_FILE):
        print(f"Error: {TEST_FILE} not found.")
        return

    # 1. Upload
    print("Uploading file...")
    with open(TEST_FILE, 'rb') as f:
        content = f.read()

    data, boundary = multipart_encode(TEST_FILE, content)
    req = urllib.request.Request(f"{BASE_URL}/upload", data=data)
    req.add_header('Content-Type', f'multipart/form-data; boundary={boundary}')
    
    try:
        with urllib.request.urlopen(req) as res:
            response_data = json.loads(res.read().decode())
            print(f"Uploaded: {response_data}")
            filepath = response_data['filepath']
    except urllib.error.HTTPError as e:
        print(f"Upload failed: {e.code} {e.read().decode()}")
        return
    except Exception as e:
        print(f"Error: {e}")
        return

    # 2. Process
    print("Processing file...")
    json_data = json.dumps({'filepath': filepath}).encode()
    req = urllib.request.Request(f"{BASE_URL}/process", data=json_data)
    req.add_header('Content-Type', 'application/json')
    
    try:
        with urllib.request.urlopen(req) as res:
            process_data = json.loads(res.read().decode())
            print("Process successful!")
            print(json.dumps(process_data, indent=2))
    except urllib.error.HTTPError as e:
        print(f"Process failed: {e.code}")
        print(e.read().decode())
        return

    # 3. Download
    download_url = process_data.get('download_url')
    if download_url:
        print(f"Downloading from {download_url}...")
        try:
            req = urllib.request.Request(f"{BASE_URL}{download_url}")
            with urllib.request.urlopen(req) as res:
                print(f"Download successful! Size: {len(res.read())} bytes")
        except urllib.error.HTTPError as e:
            print(f"Download failed: {e.code}")
            print(e.read().decode())
    else:
        print("No download URL found.")

if __name__ == "__main__":
    test_flow()
