import os
import shutil
import kagglehub
import sys

# Add scripts directory to path to import import_cell_towers
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from import_cell_towers import import_towers

DEST_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "dataset"))
DEST_PATH = os.path.join(DEST_DIR, "india_cell_towers.csv")

def download_and_copy():
    # Ensure destination directory exists
    os.makedirs(DEST_DIR, exist_ok=True)
    
    print("[+] Downloading dataset 'sachinxshrivastav/mobile-network-coverage-india' via kagglehub...")
    try:
        download_path = kagglehub.dataset_download("sachinxshrivastav/mobile-network-coverage-india")
        print(f"[+] Dataset downloaded successfully to temporary cache: {download_path}")
        
        # Search for CSV file inside the downloaded directory
        csv_file = None
        for file in os.listdir(download_path):
            if file.lower().endswith(".csv"):
                csv_file = os.path.join(download_path, file)
                break
                
        if not csv_file:
            print("[-] No CSV file found in the downloaded dataset package.")
            return False
            
        print(f"[+] Found CSV: {csv_file}")
        print(f"[+] Copying CSV to workspace path: {DEST_PATH}")
        shutil.copy(csv_file, DEST_PATH)
        print("[+] File successfully copied!")
        return True
        
    except Exception as e:
        print(f"[-] Failed to download or copy dataset via kagglehub: {e}")
        return False

if __name__ == "__main__":
    if download_copy_success := download_and_copy():
        print("\n" + "="*50)
        print("[+] Starting database import process...")
        print("="*50 + "\n")
        import_towers()
