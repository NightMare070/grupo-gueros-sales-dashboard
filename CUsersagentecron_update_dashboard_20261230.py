import pyodbc
import json
import os
from datetime import datetime

# Configuration
DATE_SQL = '20261230'
DATE_ISO = '2026-12-30'
REPO_PATH = r'C:\Users\agente\dashboard_repo'
CAT_PATH = r'C:\Users\agente\AppData\Local\HermesSecondBrain\Catalog\Categories_Summary.md'
JSON_PATH = os.path.join(REPO_PATH, 'dashboard_data.json')

BRANCHES_CONFIG = [
    {"name": "Centeno", "server": "25.66.11.46\SQLEXPRESS,1400", "db": "C:\MyBusinessDatabase\MyBusinessPOS2010.mdf"},
    {"name": "Dibujantes", "server": "25.47.107.243\SQLEXPRESS,1400", "db": "ACULCO"},
    {"name": "Güero Cremero I", "server": "25.58.53.229\SQLEXPRESS,1400", "db": "CUAJIMALPA"},
    {"name": "Güero Cremero II", "server": "25.60.248.44\SQLEXPRESS,1400", "db": "GCII"},
    {"name": "Güero Cremero III", "server": "25.36.154.112\SQLEXPRESS,1400", "db": "GCIII"},
    {"name": "Xochimilco Uno", "server": "25.36.200.140\SQLEXPRESS,1400", "db": "XU"},
    {"name": "Xochimilco Dos", "server": "25.36.21.81\SQLEXPRESS,1400", "db": "XD"},
    {"name": "La Nueva", "server": "25.17.7.172\SQLEXPRESS,1400", "db": "C:\MyBusinessDatabases\MyBusinessPOS2010.mdf"},
    {"name": "Los Güeros", "server": "25.71.106.101\SQLEXPRESS,1400", "db": "C:\MyBusinessDatabase\MyBusinessPOS2010.mdf"},
    {"name": "Sur 16", "server": "25.36.2.227\SQLEXPRESS,1400", "db": "S16"},
    {"name": "La Gran Monarca", "server": "25.36.119.112\SQLEXPRESS,1400", "db": "ERMITA"},
    {"name": "Mineros", "server": "25.27.27.7\SQLEXPRESS,1400", "db": "MINEROS"},
    {"name": "Maria Pistolas", "server": "25.29.129.162\SQLEXPRESS,1400", "db": "MARIAPISTOLAS"},
]

def get_categories():
    cats = {}
    current_cat = None
    try:
        with open(CAT_PATH, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line: continue
                if line.startswith('## '):
                    current_cat = line.replace('## ', '').strip()
                    cats[current_cat] = []
                elif line.startswith('- ') and current_cat:
                    sub = line.replace('- ', '').strip()
                    cats[current_cat].append(sub)
    except Exception as e:
        print(f"Error reading categories: {e}")
    return cats

def map_product(desc, cats):
    if not desc: return "OTROS", "OTROS"
    desc_up = desc.upper()
    for cat, subs in cats.items():
        sorted_subs = sorted(subs, key=len, reverse=True)
        for sub in sorted_subs:
            if sub.upper() in desc_up:
                return cat, sub
    return "OTROS", "OTROS"

def get_sales(branch):
    conn_str = (
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={branch['server']};DATABASE={branch['db']};"
        f"UID=usuarioconsulta;PWD=Hermes2026*;"
        f"Encrypt=no;TrustServerCertificate=yes;"
    )
    try:
        conn = pyodbc.connect(conn_str, timeout=15)
        cursor = conn.cursor()
        cursor.execute(f"SELECT SUM(CAST(Total AS FLOAT)) FROM rventas WHERE Fecha = '{DATE_SQL}' AND Nombre <> 'FALTANTES EMPLEADOS'")
        row = cursor.fetchone()
        total = float(row[0]) if row and row[0] else 0.0
        cursor.execute(f"SELECT Descripcion, CAST(Cantidad AS FLOAT), CAST(Total AS FLOAT), Proveedor FROM rventas WHERE Fecha = '{DATE_SQL}' AND Nombre <> 'FALTANTES EMPLEADOS'")
        products = cursor.fetchall()
        conn.close()
        return total, products
    except Exception as e:
        print(f"Error connecting to {branch['name']}: {e}")
        return 0.0, []

def main():
    categories = get_categories()
    if not os.path.exists(JSON_PATH):
        print(f"JSON file not found: {JSON_PATH}")
        return

    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if DATE_ISO not in data['dates']:
        data['dates'].append(DATE_ISO)

    for branch_cfg in BRANCHES_CONFIG:
        print(f"Fetching {branch_cfg['name']}...")
        total, products = get_sales(branch_cfg)
        
        branch_obj = next((b for b in data['branches'] if b['name'] == branch_cfg['name']), None)
        if branch_obj:
            branch_obj['values'].append(total)
        else:
            data['branches'].append({"name": branch_cfg['name'], "values": [0.0] * (len(data['dates']) - 1) + [total]})

        for p in products:
            desc = p[0] if p[0] else "Unknown"
            cat, sub = map_product(desc, categories)
            data['products'].append({
                "Sucursal": branch_cfg['name'],
                "Fecha": DATE_ISO,
                "Descripcion": desc,
                "Cantidad": float(p[1]) if p[1] else 0.0,
                "Total": float(p[2]) if p[2] else 0.0,
                "proveedor": p[3],
                "categoria": cat,
                "subcategoria": sub
            })

    with open(JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print("Dashboard data updated.")

if __name__ == "__main__":
    main()
