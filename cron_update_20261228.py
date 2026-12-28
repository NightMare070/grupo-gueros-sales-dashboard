
import pyodbc
import json
import os
from datetime import datetime, timedelta

# Configuration
# Current date is 2026-12-28, so yesterday is 2026-12-27
TARGET_DATE = '20261227'
TARGET_DATE_ISO = '2026-12-27'
USER = 'usuarioconsulta'
PWD = 'Hermes2026*'
REPO_PATH = r'C:\Users\agente\dashboard_repo'
JSON_PATH = os.path.join(REPO_PATH, 'dashboard_data.json')
CAT_PATH = r'C:\Users\agente\AppData\Local\HermesSecondBrain\Catalog\Categories_Summary.md'

BRANCHES = [
    {"name": "Centeno", "server": "25.66.11.46\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    {"name": "Dibujantes", "server": "25.47.107.243\\SQLEXPRESS,1400", "db": "ACULCO"},
    {"name": "G. Cremero I", "server": "25.58.53.229\\SQLEXPRESS,1400", "db": "CUAJIMALPA"},
    {"name": "G. Cremero II", "server": "25.60.248.44\\SQLEXPRESS,1400", "db": "GCII"},
    {"name": "G. Cremero III", "server": "25.36.154.112\\SQLEXPRESS,1400", "db": "GCIII"},
    {"name": "Xochimilco Uno", "server": "25.36.200.140\\SQLEXPRESS,1400", "db": "XU"},
    {"name": "Xochimilco Dos", "server": "25.36.21.81\\SQLEXPRESS,1400", "db": "XD"},
    {"name": "La Nueva", "server": "25.17.7.172\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabases\\MyBusinessPOS2010.mdf"},
    {"name": "Los Güeros", "server": "25.71.106.101\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    {"name": "Sur 16", "server": "25.36.2.227\\SQLEXPRESS,1400", "db": "S16"},
    {"name": "Maria Pistolas", "server": "25.29.129.162\\SQLEXPRESS,1400", "db": "MARIAPISTOLAS"},
    {"name": "La Gran Monarca", "server": "25.36.119.112\\SQLEXPRESS,1400", "db": "ERMITA"},
    {"name": "Mineros", "server": "25.27.27.7\\SQLEXPRESS,1400", "db": "MINEROS"},
]

def load_categories():
    cats = {}
    try:
        with open(CAT_PATH, 'r', encoding='utf-8') as f:
            content = f.read()
            current_cat = None
            for line in content.splitlines():
                line = line.strip()
                if line.startswith('## '):
                    current_cat = line[3:].strip()
                elif line.startswith('- ') and current_cat:
                    subcat = line[2:].strip()
                    cats[subcat] = current_cat
    except Exception as e:
        print(f"Error loading categories: {e}")
    return cats

def get_category_info(desc, cat_map):
    sorted_subcats = sorted(cat_map.keys(), key=len, reverse=True)
    for sub in sorted_subcats:
        if sub.upper() in desc.upper():
            return cat_map[sub], sub
    return "OTROS", "OTROS"

def fetch_data():
    cat_map = load_categories()
    results = {"totals": {}, "products": []}
    
    for branch in BRANCHES:
        print(f"Processing {branch['name']}...")
        conn_str = (
            f"DRIVER={{ODBC Driver 18 for SQL Server}};"
            f"SERVER={branch['server']};"
            f"DATABASE={branch['db']};"
            f"UID={USER};PWD={PWD};"
            f"Encrypt=no;TrustServerCertificate=yes;"
        )
        
        try:
            conn = pyodbc.connect(conn_str, timeout=15)
            cursor = conn.cursor()
            
            cursor.execute(f"SELECT SUM(CAST(Total AS FLOAT)) FROM rventas WHERE Fecha = '{TARGET_DATE}' AND Nombre <> 'FALTANTES EMPLEADOS'")
            row = cursor.fetchone()
            total = float(row[0]) if row and row[0] else 0.0
            results["totals"][branch['name']] = total
            
            cursor.execute(f"SELECT Articulo, Descripcion, SUM(CAST(Cantidad AS FLOAT)) as Cant, SUM(CAST(Total AS FLOAT)) as Tot FROM rventas WHERE Fecha = '{TARGET_DATE}' AND Nombre <> 'FALTANTES EMPLEADOS' GROUP BY Articulo, Descripcion")
            for row in cursor.fetchall():
                art, desc, cant, tot = row
                cat, sub = get_category_info(desc or "", cat_map)
                results["products"].append({
                    "Sucursal": branch['name'],
                    "Fecha": TARGET_DATE_ISO,
                    "Descripcion": desc,
                    "Cantidad": cant,
                    "Total": tot,
                    "categoria": cat,
                    "subcategoria": sub
                })
            conn.close()
        except Exception as e:
            print(f"Error connecting to {branch['name']}: {e}")
            results["totals"][branch['name']] = 0.0
            
    return results

def update_json(data):
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        js = json.load(f)
    
    if TARGET_DATE_ISO not in js['dates']:
        js['dates'].append(TARGET_DATE_ISO)
    
    for branch_obj in js['branches']:
        name = branch_obj['name']
        val = data['totals'].get(name, 0.0)
        branch_obj['values'].append(val)
    
    js['products'].extend(data['products'])
    
    with open(JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(js, f, indent=2)

if __name__ == "__main__":
    data = fetch_data()
    update_json(data)
    print("Success: Dashboard data updated.")
