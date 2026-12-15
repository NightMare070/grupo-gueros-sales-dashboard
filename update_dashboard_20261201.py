import pyodbc
import json
import os
from datetime import datetime, timedelta

# --- CONFIGURATION ---
REPO_PATH = r"C:\Users\agente\dashboard_repo"
DASHBOARD_JSON_PATH = os.path.join(REPO_PATH, "dashboard_data.json")
CATEGORIES_PATH = r"C:\Users\agente\AppData\Local\HermesSecondBrain\Catalog\Categories_Summary.md"

# Dynamic Date logic
today = datetime.now()
yesterday = today - timedelta(days=1)
date_sql = yesterday.strftime('%Y%m%d')
date_iso = yesterday.strftime('%Y-%m-%d')

# Branches from sucursales-grupo-gueros (excluding Aeronáutica)
BRANCHES = [
    {"name": "Centeno", "server": "25.66.11.46\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    {"name": "Dibujantes", "server": "25.47.107.243\\SQLEXPRESS,1400", "db": "ACULCO"},
    {"name": "GC1", "server": "25.58.53.229\\SQLEXPRESS,1400", "db": "CUAJIMALPA"},
    {"name": "GC2", "server": "25.60.248.44\\SQLEXPRESS,1400", "db": "GCII"},
    {"name": "GC3", "server": "25.36.154.112\\SQLEXPRESS,1400", "db": "GCIII"},
    {"name": "Xochimilco 1", "server": "25.36.200.140\\SQLEXPRESS,1400", "db": "XU"},
    {"name": "Xochimilco 2", "server": "25.36.21.81\\SQLEXPRESS,1400", "db": "XD"},
    {"name": "La Nueva", "server": "25.17.7.172\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabases\\MyBusinessPOS2010.mdf"},
    {"name": "Los Güeros", "server": "25.71.106.101\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    {"name": "Sur 16", "server": "25.36.2.227\\SQLEXPRESS,1400", "db": "S16"},
    {"name": "Maria Pistolas", "server": "25.29.129.162\\SQLEXPRESS,1400", "db": "MARIAPISTOLAS"},
    {"name": "Monarca", "server": "25.36.119.112\\SQLEXPRESS,1400", "db": "ERMITA"},
    {"name": "Mineros", "server": "25.27.27.7\\SQLEXPRESS,1400", "db": "MINEROS"},
]

def load_categories():
    if not os.path.exists(CATEGORIES_PATH):
        return []
    with open(CATEGORIES_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    categories = {}
    current_cat = None
    for line in content.splitlines():
        line = line.strip()
        if line.startswith('## ') and not line.startswith('## CATEGORIA') and not line.startswith('## Resumen'):
            current_cat = line.replace('## ', '').strip()
            categories[current_cat] = []
        elif line.startswith('- ') and current_cat:
            subcat = line.replace('- ', '').strip()
            categories[current_cat].append(subcat)
    flat_map = []
    for cat, subcats in categories.items():
        for sc in subcats:
            flat_map.append({"cat": cat, "subcat": sc, "len": len(sc)})
    return sorted(flat_map, key=lambda x: x['len'], reverse=True)

def map_product(description, cat_map):
    if not description: return "OTROS", "SIN CATEGORIA"
    desc_up = description.upper()
    for entry in cat_map:
        if entry['subcat'].upper() in desc_up:
            return entry['cat'], entry['subcat']
    return "OTROS", "SIN CATEGORIA"

def main():
    print(f"Updating dashboard for: {date_iso} (SQL: {date_sql})")
    cat_map = load_categories()
    
    with open(DASHBOARD_JSON_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if date_iso in data['dates']:
        print("Data already exists. Skipping.")
        return

    data['dates'].append(date_iso)
    daily_products = []

    for branch in BRANCHES:
        conn_str = (f"DRIVER={{ODBC Driver 18 for SQL Server}};Server={branch['server']};Database={branch['db']};"
                   f"UID=usuarioconsulta;PWD=Hermes2026*;Encrypt=no;TrustServerCertificate=yes;")
        try:
            conn = pyodbc.connect(conn_str, timeout=10)
            cursor = conn.cursor()
            cursor.execute(f"SELECT SUM(CAST(Total AS FLOAT)) FROM rventas WHERE Fecha = '{date_sql}' AND Nombre <> 'FALTANTES EMPLEADOS'")
            row = cursor.fetchone()
            total_val = float(row[0]) if row and row[0] is not None else 0.0
            for b in data['branches']:
                if b['name'] == branch['name']:
                    b['values'].append(total_val)
                    break
            cursor.execute(f"SELECT Articulo, Descripcion, SUM(CAST(Total AS FLOAT)) as Total FROM rventas WHERE Fecha = '{date_sql}' AND Nombre <> 'FALTANTES EMPLEADOS' GROUP BY Articulo, Descripcion")
            for p_row in cursor.fetchall():
                cat, subcat = map_product(p_row.Descripcion, cat_map)
                daily_products.append({
                    "date": date_iso,
                    "branch": branch['name'],
                    "articulo": p_row.Articulo,
                    "descripcion": p_row.Descripcion,
                    "total": float(p_row.Total),
                    "categoria": cat,
                    "subcategoria": subcat
                })
            conn.close()
            print(f"Processed {branch['name']}: ${total_val:,.2f}")
        except Exception as e:
            print(f"Error {branch['name']}: {e}")

    data['products'].extend(daily_products)
    with open(DASHBOARD_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print("Success.")

if __name__ == "__main__":
    main()
