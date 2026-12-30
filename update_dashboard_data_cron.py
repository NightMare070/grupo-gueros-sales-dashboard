import json
import pyodbc
import pandas as pd
from datetime import datetime, timedelta
import os

# Configuration
REPO_PATH = r'C:\Users\agente\dashboard_repo'
CATALOG_PATH = r'C:\Users\agente\AppData\Local\HermesSecondBrain\Catalog\Categories_Summary.md'
JSON_FILE = os.path.join(REPO_PATH, 'dashboard_data.json')
USER = 'usuarioconsulta'
PWD = 'Hermes2026*'

# Dates
today = datetime(2026, 12, 30)
yesterday = today - timedelta(days=1)
yesterday_str = yesterday.strftime('%Y-%m-%d')
yesterday_sql = yesterday.strftime('%Y%m%d')

# Branch connections - Excluding Sede Aeronautica as per instructions
branches_config = [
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

def parse_categories(path):
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    mapping = []
    current_cat = None
    for line in lines:
        line = line.strip()
        if line.startswith('## '):
            current_cat = line.replace('## ', '').strip()
        elif line.startswith('- ') and current_cat:
            subcat = line.replace('- ', '').strip()
            mapping.append((subcat, current_cat))
    
    mapping.sort(key=lambda x: len(x[0]), reverse=True)
    return mapping

def get_category_info(description, mapping):
    if not description:
        return "OTROS", "OTROS"
    desc_up = description.upper()
    for subcat, cat in mapping:
        if subcat.upper() in desc_up:
            return cat, subcat
    return "OTROS", "OTROS"

def query_branch(config, yesterday_sql, mapping):
    conn_str = (
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={config['server']};"
        f"DATABASE={config['db']};"
        f"UID={USER};PWD={PWD};"
        f"Encrypt=no;TrustServerCertificate=yes;"
    )
    
    try:
        conn = pyodbc.connect(conn_str, timeout=10)
        
        # Total daily sales
        total_q = f"SELECT SUM(CAST(Total AS FLOAT)) FROM rventas WHERE Fecha = '{yesterday_sql}' AND Nombre <> 'FALTANTES EMPLEADOS'"
        total_res = conn.execute(total_q).fetchone()[0]
        total_val = float(total_res) if total_res else 0.0
        
        # Detailed product sales
        detail_q = f"SELECT Descripcion, SUM(Cantidad) as Cant, SUM(CAST(Total AS FLOAT)) as Tot FROM rventas WHERE Fecha = '{yesterday_sql}' AND Nombre <> 'FALTANTES EMPLEADOS' GROUP BY Descripcion"
        details_df = pd.read_sql(detail_q, conn)
        
        products_list = []
        for _, row in details_df.iterrows():
            desc = str(row['Descripcion'])
            cat, subcat = get_category_info(desc, mapping)
            products_list.append({
                "Sucursal": config['name'],
                "Fecha": yesterday_str,
                "Descripcion": desc,
                "Cantidad": float(row['Cant']),
                "Total": float(row['Tot']),
                "categoria": cat,
                "subcategoria": subcat
            })
            
        conn.close()
        return total_val, products_list
    except Exception as e:
        print(f"Error querying {config['name']}: {e}")
        return 0.0, []

if __name__ == "__main__":
    cat_mapping = parse_categories(CATALOG_PATH)

    if not os.path.exists(JSON_FILE):
        print(f"JSON file not found at {JSON_FILE}")
        exit(1)

    with open(JSON_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if yesterday_str not in data['dates']:
        data['dates'].append(yesterday_str)

    all_yesterday_products = []

    for config in branches_config:
        print(f"Processing {config['name']}...")
        total, products = query_branch(config, yesterday_sql, cat_mapping)
        all_yesterday_products.extend(products)
        
        branch_entry = next((b for b in data['branches'] if b['name'] == config['name']), None)
        if branch_entry:
            branch_entry['values'].append(total)
        else:
            data['branches'].append({"name": config['name'], "values": [0.0] * (len(data['dates'])-1) + [total]})

    data['products'].extend(all_yesterday_products)

    with open(JSON_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Successfully updated {JSON_FILE} for {yesterday_str}")
