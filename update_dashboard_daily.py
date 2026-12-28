import pyodbc
import pandas as pd
import json
import os
import subprocess
from datetime import datetime, timedelta

# --- CONFIGURATION ---
DB_CONFIGS = [
    {"name": "Centeno", "server": "25.66.11.46\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    {"name": "Dibujantes (Aculco)", "server": "25.47.107.243\\SQLEXPRESS,1400", "db": "ACULCO"},
    {"name": "Güero Cremero I (Cuajimalpa)", "server": "25.58.53.229\\SQLEXPRESS,1400", "db": "CUAJIMALPA"},
    {"name": "Güero Cremero II", "server": "25.60.248.44\\SQLEXPRESS,1400", "db": "GCII"},
    {"name": "Güero Cremero III", "server": "25.36.154.112\\SQLEXPRESS,1400", "db": "GCIII"},
    {"name": "Xochimilco Uno", "server": "25.36.200.140\\SQLEXPRESS,1400", "db": "XU"},
    {"name": "Xochimilco Dos", "server": "25.36.21.81\\SQLEXPRESS,1400", "db": "XD"},
    {"name": "La Nueva", "server": "25.17.7.172\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabases\\MyBusinessPOS2010.mdf"},
    {"name": "Los Güeros", "server": "25.71.106.101\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    {"name": "Sur 16", "server": "25.36.2.227\\SQLEXPRESS,1400", "db": "S16"},
    {"name": "Maria Pistolas", "server": "25.29.129.162\\SQLEXPRESS,1400", "db": "MARIAPISTOLAS"},
    {"name": "La Gran Monarca (Monarca)", "server": "25.36.119.112\\SQLEXPRESS,1400", "db": "ERMITA"},
    {"name": "Mineros", "server": "25.27.27.7\\SQLEXPRESS,1400", "db": "MINEROS"},
]

USER = "usuarioconsulta"
PWD = "Hermes2026*"
DRIVER = "{ODBC Driver 18 for SQL Server}"
DATE_ISO = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
DATE_SQL = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')

JSON_PATH = r"C:\Users\agente\dashboard_repo\dashboard_data.json"
CATALOG_PATH = r"C:\Users\agente\AppData\Local\HermesSecondBrain\Catalog\Categories_Summary.md"

def load_categories():
    with open(CATALOG_PATH, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    categories = {}
    current_cat = None
    for line in lines:
        line = line.strip()
        if line.startswith("## ") and not line.startswith("## RESUMEN"):
            current_cat = line.replace("## ", "").strip()
            categories[current_cat] = []
        elif line.startswith("- ") and current_cat:
            subcat = line.replace("- ", "").strip()
            categories[current_cat].append(subcat)
    
    # Flatten and sort by length descending for greedy matching
    flat_map = []
    for cat, subcats in categories.items():
        for sc in subcats:
            flat_map.append({"cat": cat, "subcat": sc, "len": len(sc)})
    
    return sorted(flat_map, key=lambda x: x['len'], reverse=True)

def categorize_product(desc, mapping):
    if not desc: return "OTROS", "OTROS"
    desc_up = desc.upper()
    for item in mapping:
        if item['subcat'].upper() in desc_up:
            return item['cat'], item['subcat']
    return "OTROS", "OTROS"

def get_branch_data(config, date_sql, cat_mapping):
    conn_str = f"DRIVER={DRIVER};SERVER={config['server']};DATABASE={config['db']};UID={USER};PWD={PWD};Encrypt=no;TrustServerCertificate=yes;"
    try:
        conn = pyodbc.connect(conn_str, timeout=10)
        query = f"""
        SELECT Articulo, Descripcion, CAST(Total AS FLOAT) as Total
        FROM rventas
        WHERE Fecha = '{date_sql}' AND Nombre <> 'FALTANTES EMPLEADOS'
        """
        df = pd.read_sql(query, conn)
        conn.close()
        
        total_sales = df['Total'].sum()
        
        product_details = []
        for _, row in df.iterrows():
            cat, subcat = categorize_product(row['Descripcion'], cat_mapping)
            product_details.append({
                "Articulo": row['Articulo'],
                "Descripcion": row['Descripcion'],
                "Total": row['Total'],
                "Sucursal": config['name'],
                "categoria": cat,
                "subcategoria": subcat
            })
            
        return total_sales, product_details
    except Exception as e:
        print(f"Error querying {config['name']}: {e}")
        return 0.0, []

def main():
    print(f"Updating dashboard for date: {DATE_ISO} ({DATE_SQL})")
    cat_mapping = load_categories()
    
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if DATE_ISO not in data['dates']:
        data['dates'].append(DATE_ISO)
    
    all_yesterday_products = []
    
    for branch_cfg in DB_CONFIGS:
        name = branch_cfg['name']
        print(f"Processing {name}...")
        
        # Find branch in JSON
        branch_data = next((b for b in data['branches'] if b['name'] == name), None)
        if not branch_data:
            # Create it if it doesn't exist
            branch_data = {"name": name, "sales": []}
            data['branches'].append(branch_data)
        
        total, products = get_branch_data(branch_cfg, DATE_SQL, cat_mapping)
        branch_data['values'].append(total)
        all_yesterday_products.extend(products)
    
    # Update products list
    # In dashboard_data.json, 'products' is usually a list of records for the latest day
    # or a history. The prompt says "Update the list of products with detailed sales of yesterday".
    # We'll append the new products.
    data['products'].extend(all_yesterday_products)
    
    with open(JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print("JSON updated. Running converter...")
    subprocess.run(["node", "convert_data.js"], cwd=r"C:\Users\agente\dashboard_repo", check=True)
    
    print("Committing changes to GitHub...")
    repo_dir = r"C:\Users\agente\dashboard_repo"
    subprocess.run(["git", "-C", repo_dir, "add", "."], check=True)
    subprocess.run(["git", "-C", repo_dir, f"commit -m 'Update dashboard: data for {DATE_ISO}'"], check=True)
    subprocess.run(["git", "-C", repo_dir, "push"], check=True)
    print("Done!")

if __name__ == "__main__":
    main()
