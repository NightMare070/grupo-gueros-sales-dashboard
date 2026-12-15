import pyodbc
import json
import os
from datetime import datetime, timedelta

# --- Configuration ---
TODAY = datetime.now()
YESTERDAY = TODAY - timedelta(days=1)
YESTERDAY_ISO = YESTERDAY.strftime('%Y-%m-%d')
YESTERDAY_SQL = YESTERDAY.strftime('%Y%m%d')

DB_USER = 'usuarioconsulta'
DB_PWD = 'Hermes2026*'

# Branches configuration from skill
BRANCHES_CONFIG = {
    "Centeno": {"server": "25.66.11.46\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    "Dibujantes (Aculco)": {"server": "25.47.107.243\\SQLEXPRESS,1400", "db": "ACULCO"},
    "Güero Cremero I (Cuajimalpa)": {"server": "25.58.53.229\\SQLEXPRESS,1400", "db": "CUAJIMALPA"},
    "Güero Cremero II": {"server": "25.60.248.44\\SQLEXPRESS,1400", "db": "GCII"},
    "Güero Cremero III": {"server": "25.36.154.112\\SQLEXPRESS,1400", "db": "GCIII"},
    "Xochimilco Uno": {"server": "25.36.200.140\\SQLEXPRESS,1400", "db": "XU"},
    "Xochimilco Dos": {"server": "25.36.21.81\\SQLEXPRESS,1400", "db": "XD"},
    "La Nueva": {"server": "25.17.7.172\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabases\\MyBusinessPOS2010.mdf"},
    "Los Güeros": {"server": "25.71.106.101\\SQLEXPRESS,1400", "db": "C:\\MyBusinessDatabase\\MyBusinessPOS2010.mdf"},
    "Sur 16": {"server": "25.36.2.227\\SQLEXPRESS,1400", "db": "S16"},
    "Maria Pistolas": {"server": "25.29.129.162\\SQLEXPRESS,1400", "db": "MARIAPISTOLAS"},
    "La Gran Monarca (Monarca)": {"server": "25.36.119.112\\SQLEXPRESS,1400", "db": "ERMITA"},
    "Mineros": {"server": "25.27.27.7\\SQLEXPRESS,1400", "db": "MINEROS"},
}

# Categories from Categories_Summary.md (simplified representation)
# In real implementation, we parse the file.
CATEGORIES_MAP = {
    "ABARROTES": ["ACEITE", "ADEREZOS", "AGUA", "ARROZ", "ATE", "AZUCAR", "BEBIBLE", "BEBIDA", "CAFÉ", "CAJETA", "CATSUP", "CHOCOLATE", "CROUTON", "ENLATADO", "FRITURA", "GELATINA", "HARINA", "HUEVO", "LECHERA", "MAIZ", "MAYONESA", "MERMELADA", "MOSTAZA", "PALOMITAS", "PAN", "PAN MOLIDO", "POSTRE", "SAL", "SAZONADOR", "SEMILLA", "SOPA", "SUSTITUTO DE CREMA", "TORTILLA", "TOSTADA", "TOTOPO", "VINAGRE"],
    "CARNES FRIAS Y EMBUTIDOS": ["CHISTORRA", "CHORIZO", "CHULETA", "JAMON", "LONGANIZA", "MORTADELA", "PECHUGA", "PEPERONI", "PIERNA ESPAÑOLA", "PIMIENTO", "QUESO DE PUERCO", "REBANADO", "Salami", "SALCHICHA", "TOCINETA", "TOCINO"],
    "CONGELADOS": ["ALITA", "AROS DE CEBOLLA", "BONELES", "DEDOS", "HAMBURGUESA", "NUGGET", "PALITOS DE QUESO", "PALOMITAS DE POLLO", "PAPA CONGELADA", "TENDERS", "TILAPIA"],
    "DESECHABLE": ["ALUMINIO", "BOLSA", "CHAROLA", "CONTENEDOR", "DESECHABLE", "PLATO", "SERVILLETA", "TAPA", "TENEDOR", "VASO", "VELA"],
    "LACTEOS Y DERIVADOS": ["BEBIBLE", "BEBIDA", "CAJETA", "CHANTILLY", "CREMA", "CREMA BATIDA", "CREMA VEGETAL", "DULCIMA", "LECHE", "LECHERA", "MANTEQUILLA", "MARGARINA", "MERMELADA", "MIEL", "PANELA", "PARMESANO", "POSTRE", "PROMO", "QUESO AMARILLO", "QUESO CREMA", "YOGURT"],
    "PRODUCTO DE LIMPIEZA": ["CLORO", "JABON", "JABON LIQUIDO", "PAPEL"],
    "QUESOS Y DERIVADOS": ["AMARILLO LIQUIDO", "AMARILLO REBANADO", "BARRA", "CANASTO", "COTIJA", "DOBLE CREMA", "GOUDA", "MANCHEGO", "MENONA", "MOZARELLA", "NATILLA", "PANELA", "PARMESANO", "QUESO AMARILLO", "QUESO CHIHUAHUA", "QUESO COTTAGE", "QUESO CREMA", "QUESO DE CABRA", "QUESO LIQUIDO", "QUESO OAXACA", "QUESO PARMESANO", "QUESO RALLADO", "REBANADO", "SINCHO"],
    "RECORTE": ["RECORTE"],
    "REJA": ["REJA"],
    "SERVICIO DE REBANADO": ["SERVICIO DE REBANADO"]
}

def get_category(description):
    if not description: return "OTROS", "OTROS"
    desc_up = description.upper()
    
    # To avoid greedy matching (e.g. PAN vs PAN MOLIDO), sort subcats by length
    for cat, subcats in CATEGORIES_MAP.items():
        sorted_subcats = sorted(subcats, key=len, reverse=True)
        for sub in sorted_subcats:
            if sub in desc_up:
                return cat, sub
    return "OTROS", "OTROS"

def extract_sales(branch_name, config):
    conn_str = (
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={config['server']};"
        f"DATABASE={config['db']};"
        f"UID={DB_USER};"
        f"PWD={DB_PWD};"
        f"Encrypt=no;TrustServerCertificate=yes;"
    )
    
    try:
        conn = pyodbc.connect(conn_str, timeout=10)
        cursor = conn.cursor()
        
        # Total Sales for the day
        query_total = f"SELECT SUM(CAST(Total AS FLOAT)) FROM rventas WHERE Fecha = '{YESTERDAY_SQL}' AND Nombre <> 'FALTANTES EMPLEADOS'"
        cursor.execute(query_total)
        total = cursor.fetchone()[0] or 0.0
        
        # Detailed products
        query_prod = f"SELECT Articulo, Descripcion, SUM(CAST(Total AS FLOAT)) FROM rventas WHERE Fecha = '{YESTERDAY_SQL}' AND Nombre <> 'FALTANTES EMPLEADOS' GROUP BY Articulo, Descripcion"
        cursor.execute(query_prod)
        prods = cursor.fetchall()
        
        conn.close()
        return total, prods
    except Exception as e:
        print(f"Error extracting from {branch_name}: {e}")
        return 0.0, []

def main():
    # Load existing data
    data_path = r'C:\Users\agente\dashboard_repo\dashboard_data.json'
    with open(data_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Update dates
    if YESTERDAY_ISO not in data['dates']:
        data['dates'].append(YESTERDAY_ISO)
    
    daily_product_sales = {} # { (Articulo, Desc): total }
    
    for branch_name, config in BRANCHES_CONFIG.items():
        print(f"Processing {branch_name}...")
        total, prods = extract_sales(branch_name, config)
        
        # Update branch total
        if branch_name in data['branches']:
            data['branches'][branch_name].append(total)
        else:
            # If branch is missing from JSON, initialize with zeros for previous dates
            data['branches'][branch_name] = [0.0] * (len(data['dates']) - 1) + [total]
            
        # Aggregate product sales
        for art, desc, val in prods:
            key = (art, desc)
            daily_product_sales[key] = daily_product_sales.get(key, 0.0) + val

    # Update products list
    for (art, desc), val in daily_product_sales.items():
        # Find existing product
        found = False
        for p in data['products']:
            if p['Articulo'] == art:
                p['values'][YESTERDAY_ISO] = val
                found = True
                break
        
        if not found:
            cat, sub = get_category(desc)
            data['products'].append({
                "Descripcion": desc,
                "Articulo": art,
                "Categoria": cat,
                "Subcategoria": sub,
                "values": {YESTERDAY_ISO: val}
            })
            
    # Save updated JSON
    with open(data_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print("Update complete.")

if __name__ == "__main__":
    main()
