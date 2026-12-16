import pyodbc
import json
import os
from datetime import datetime, timedelta

# --- CONFIGURATION ---
USER = "usuarioconsulta"
PWD = "Hermes2026*"
# We use the date identified by the system: 2026-12-15
DATE_SQL = "20261215"
DATE_DISPLAY = "2026-12-15"

# Connectivity from sucursales-grupo-gueros
BRANCHES_CONFIG = {
    "Centeno": {"server": "25.66.11.46\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    "Dibujantes": {"server": "25.47.107.243\\SQLEXPRESS,1400", "db": "ACULCO"},
    "Güero Cremero I": {"server": "25.58.53.229\\SQLEXPRESS,1400", "db": "CUAJIMALPA"},
    "Güero Cremero II": {"server": "25.60.248.44\\SQLEXPRESS,1400", "db": "GCII"},
    "Güero Cremero III": {"server": "25.36.154.112\\SQLEXPRESS,1400", "db": "GCIII"},
    "Xochimilco Uno": {"server": "25.36.200.140\\SQLEXPRESS,1400", "db": "XU"},
    "Xochimilco Dos": {"server": "25.36.21.81\\SQLEXPRESS,1400", "db": "XD"},
    "La Nueva": {"server": "25.17.7.172\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabases\\MyBusinessPOS2010.mdf"},
    "Los Güeros": {"server": "25.71.106.101\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    "Sur 16": {"server": "25.36.2.227\\SQLEXPRESS,1400", "db": "S16"},
    "Maria Pistolas": {"server": "25.29.129.162\\SQLEXPRESS,1400", "db": "MARIAPISTOLAS"},
    "La Gran Monarca": {"server": "25.36.119.112\\SQLEXPRESS,1400", "db": "ERMITA"},
    "Mineros": {"server": "25.27.27.7\\SQLEXPRESS,1400", "db": "MINEROS"},
}

PATHS = {
    "repo": r"C:\Users\agente\dashboard_repo",
    "json": r"C:\Users\agente\dashboard_repo\dashboard_data.json",
    "cats": r"C:\Users\agente\AppData\Local\HermesSecondBrain\Catalog\Categories_Summary.md"
}

def load_categories():
    mapping = {}
    current_cat = None
    if not os.path.exists(PATHS["cats"]):
        print(f"Warning: Category file not found at {PATHS['cats']}")
        return mapping
    with open(PATHS["cats"], 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line.startswith('## '):
                current_cat = line.replace('## ', '').strip()
            elif line.startswith('- ') and current_cat:
                subcat = line.replace('- ', '').strip()
                mapping[subcat.upper()] = current_cat
    return mapping

def map_product(desc, mapping):
    desc_up = desc.upper()
    # Match longest subcategory first (specificity)
    for subcat in sorted(mapping.keys(), key=len, reverse=True):
        if subcat in desc_up:
            return mapping[subcat], subcat
    return "OTROS", "OTROS"

def get_branch_sales(name, cfg):
    conn_str = (
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={cfg['server']};DATABASE={cfg['db']};"
        f"UID={USER};PWD={PWD};"
        f"Encrypt=no;TrustServerCertificate=yes;"
    )
    query = f"""
    SELECT Descripcion, CAST(Total AS FLOAT) as Total, Articulo 
    FROM rventas 
    WHERE Fecha = '{DATE_SQL}' 
    AND Nombre <> 'FALTANTES EMPLEADOS'
    """
    try:
        with pyodbc.connect(conn_str, timeout=15) as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            return cursor.fetchall()
    except Exception as e:
        print(f"Error connecting to {name}: {e}")
        return None

def main():
    print(f"Starting update for {DATE_DISPLAY}...")
    cat_map = load_categories()
    
    if not os.path.exists(PATHS["json"]):
        print("Error: dashboard_data.json not found.")
        return

    with open(PATHS["json"], 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 1. Update Dates
    if DATE_DISPLAY not in data['dates']:
        data['dates'].append(DATE_DISPLAY)
    
    all_prod_details = []
    branch_daily_totals = {}

    for name, cfg in BRANCHES_CONFIG.items():
        print(f"Fetching data for {name}...")
        rows = get_branch_sales(name, cfg)
        if rows is None:
            branch_daily_totals[name] = 0.0
            continue
        
        total_val = sum(row.Total for row in rows)
        branch_daily_totals[name] = total_val
        
        for row in rows:
            cat, subcat = map_product(row.Descripcion, cat_map)
            all_prod_details.append({
                "Sucursal": name,
                "Fecha": DATE_DISPLAY,
                "Descripcion": row.Descripcion,
                "Articulo": row.Articulo,
                "Total": row.Total,
                "categoria": cat,
                "subcategoria": subcat
            })

    # 2. Update Branch Totals in JSON
    # Match the branch name in JSON to our config keys
    for b in data['branches']:
        # Find which config key matches this branch name
        match = None
        for config_name in BRANCHES_CONFIG.keys():
            if config_name.lower() in b['name'].lower() or b['name'].lower() in config_name.lower():
                match = config_name
                break
        
        val = branch_daily_totals.get(match, 0.0) if match else 0.0
        b['values'].append(val)

    # 3. Update Products list
    data['products'].extend(all_prod_details)

    with open(PATHS["json"], 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print("Dashboard data updated successfully.")

if __name__ == "__main__":
    main()
