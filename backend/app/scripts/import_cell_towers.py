import os
import csv
import sys
from sqlalchemy.orm import Session

# Add backend directory to path to locate DB modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from app.database.database import SessionLocal, engine, Base
from app.models.models import CellTower

CSV_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "dataset", "india_cell_towers.csv"))

def import_towers():
    if not os.path.exists(CSV_PATH):
        print(f"[-] Dataset file not found at: {CSV_PATH}")
        print("[!] Please download the dataset zip from Kaggle, extract the CSV inside, and save it to that location.")
        return

    print(f"[+] Found dataset file. Initializing import process...")
    db: Session = SessionLocal()
    
    try:
        # Read the file
        with open(CSV_PATH, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            
            # Print headers for validation
            headers = reader.fieldnames
            print(f"[+] CSV Headers found: {headers}")
            
            # Map columns to DB fields
            # OpenCellID standard columns: radio, mcc, mnc, lac, cellid, lon, lat, range
            batch = []
            count = 0
            inserted = 0
            
            # Cache existing keys in local memory to prevent primary key collisions and duplicates
            print("[+] Indexing existing cell tower records...")
            existing_towers = set(
                db.query(CellTower.mcc, CellTower.mnc, CellTower.tac, CellTower.cell_id).all()
            )
            print(f"[+] Cached {len(existing_towers)} existing database towers.")

            print("[+] Inserting records (in chunks of 10,000)...")
            for row in reader:
                try:
                    mcc = int(row.get("mcc") or row.get("MCC") or 0)
                    mnc = int(row.get("mnc") or row.get("MNC") or 0)
                    tac = int(row.get("lac") or row.get("LAC") or row.get("tac") or row.get("TAC") or 0)
                    cell_id = int(row.get("cid") or row.get("CID") or row.get("cellid") or row.get("CELLID") or row.get("cell_id") or row.get("Cell ID") or 0)
                    
                    # Skip empty/invalid IDs or duplicates
                    if not cell_id or (mcc, mnc, tac, cell_id) in existing_towers:
                        continue
                        
                    lat = float(row.get("lat") or row.get("Latitude") or 0.0)
                    lon = float(row.get("long") or row.get("LONG") or row.get("lon") or row.get("Longitude") or 0.0)
                    rng = float(row.get("range") or row.get("Range") or 1000.0)
                    tech = str(row.get("radio") or row.get("Radio") or "LTE").upper()
                    
                    batch.append({
                        "mcc": mcc,
                        "mnc": mnc,
                        "tac": tac,
                        "cell_id": cell_id,
                        "latitude": lat,
                        "longitude": lon,
                        "range": rng,
                        "technology": tech
                    })
                    existing_towers.add((mcc, mnc, tac, cell_id))
                    count += 1
                    
                    if len(batch) >= 10000:
                        db.bulk_insert_mappings(CellTower, batch)
                        db.commit()
                        inserted += len(batch)
                        print(f"    -> Imported {inserted} towers...")
                        batch = []
                        
                except Exception as row_error:
                    # Skip corrupt rows
                    continue
            
            # Insert remaining records
            if batch:
                db.bulk_insert_mappings(CellTower, batch)
                db.commit()
                inserted += len(batch)
                
            print(f"[+] Import finished! Successfully loaded {inserted} new towers to your database.")
            
    except Exception as e:
        db.rollback()
        print(f"[-] Import failed due to database transaction error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    import_towers()
