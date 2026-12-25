import pyodbc
import json
import os
from datetime import datetime, timedelta

# --- CONFIGURATION ---
# Calculate yesterday's date
yesterday_dt = datetime.now() - timedelta(days=1)
DATE_SQL = yesterday_dt.strftime('%Y%m%d')
DATE_JSON = yesterday_dt.strftime('%Y-%m-%d')

UID = 'usuarioconsulta'
PWD = 'Hermes2026*'

# Branch Connectivity (Excluding Sede Aeronautica)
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

# Category Mapping derived from Categories_Summary.md
# Format: { 'subcategory': 'category' }
cat_map = {
    'ACEITE': 'ABARROTES', 'ADEREZOS': 'ABARROTES', 'AGUA': 'ABARROTES', 'ARROZ': 'ABARROTES', 
    'ATE': 'ABARROTES', 'AZUCAR': 'ABARROTES', 'BEBIBLE': 'LACTEOS Y DERIVADOS', 'BEBIDA': 'LACTEOS Y DERIVADOS', 
    'CAFÉ': 'ABARROTES', 'CAJETA': 'ABARROTES', 'CATSUP': 'ABARROTES', 'CHOCOLATE': 'ABARROTES', 
    'CROUTON': 'ABARROTES', 'ENLATADO': 'ABARROTES', 'FRITURA': 'ABARROTES', 'GELATINA': 'ABARROTES', 
    'HARINA': 'ABARROTES', 'HUEVO': 'ABARROTES', 'LECHERA': 'ABARROTES', 'MAIZ': 'ABARROTES', 
    'MAYONESA': 'ABARROTES', 'MERMELADA': 'ABARROTES', 'MOSTAZA': 'ABARROTES', 'PALOMITAS': 'ABARROTES', 
    'PAN': 'ABARROTES', 'PAN MOLIDO': 'ABARROTES', 'POSTRE': 'ABARROTES', 'SAL': 'ABARROTES', 
    'SAZONADOR': 'ABARROTES', 'SEMILLA': 'ABARROTES', 'SOPA': 'ABARROTES', 'SUSTITUTO DE CREMA': 'ABARROTES', 
    'TORTILLA': 'ABARROTES', 'TOSTADA': 'ABARROTES', 'TOTOPO': 'ABARROTES', 'VINAGRE': 'ABARROTES',
    'CHISTORRA': 'CARNES FRIAS Y EMBUTIDOS', 'CHORIZO': 'CARNES FRIAS Y EMBUTIDOS', 'CHULETA': 'CARNES FRIAS Y EMBUTIDOS', 
    'JAMON': 'CARNES FRIAS Y EMBUTIDOS', 'LONGANIZA': 'CARNES FRIAS Y EMBUTIDOS', 'MORTADELA': 'CARNES FRIAS Y EMBUTIDOS', 
    'PECHUGA': 'CARNES FRIAS Y EMBUTIDOS', 'PEPERONI': 'CARNES FRIAS Y EMBUTIDOS', 'PIERNA ESPAÑOLA': 'CARNES FRIAS Y EMBUTIDOS', 
    'PIMIENTO': 'CARNES FRIAS Y EMBUTIDOS', 'QUESO DE PUERCO': 'CARNES FRIAS Y EMBUTIDOS', 'REBANADO': 'CARNES FRIAS Y EMBUTIDOS', 
    'SALAMI': 'CARNES FRIAS Y EMBUTIDOS', 'SALCHICHA': 'CARNES FRIAS Y EMBUTIDOS', 'TOCINETA': 'CARNES FRIAS Y EMBUTIDOS', 
    'TOCINO': 'CARNES FRIAS Y EMBUTIDOS',
    'ALITA': 'CONGELADOS', 'AROS DE CEBOLLA': 'CONGELADOS', 'BONELES': 'CONGELADOS', 'DEDOS': 'CONGELADOS', 
    'HAMBURGUESA': 'CONGELADOS', 'NUGGET': 'CONGELADOS', 'PALITOS DE QUESO': 'CONGELADOS', 'PALOMITAS DE POLLO': 'CONGELADOS', 
    'PAPA CONGELADA': 'CONGELADOS', 'TENDERS': 'CONGELADOS', 'TILAPIA': 'CONGELADOS',
    'ALUMINIO': 'DESECHABLE', 'BOLSA': 'DESECHABLE', 'CHAROLA': 'DESECHABLE', 'CONTENEDOR': 'DESECHABLE', 
    'DESECHABLE': 'DESECHABLE', 'PLATO': 'DESECHABLE', 'SERVILLETA': 'DESECHABLE', 'TAPA': 'DESECHABLE', 
    'TENEDOR': 'DESECHABLE', 'VASO': 'DESECHABLE', 'VELA': 'DESECHABLE',
    'CHANTILLY': 'LACTEOS Y DERIVADOS', 'CREMA': 'LACTEOS Y DERIVADOS', 'CREMA BATIDA': 'LACTEOS Y DERIVADOS', 
    'CREMA VEGETAL': 'LACTEOS Y DERIVADOS', 'DULCIMA': 'LACTEOS Y DERIVADOS', 'LECHE': 'LACTEOS Y DERIVADOS', 
    'MANTEQUILLA': 'LACTEOS Y DERIVADOS', 'MARGARINA': 'LACTEOS Y DERIVADOS', 'MIEL': 'LACTEOS Y DERIVADOS', 
    'PANELA': 'LACTEOS Y DERIVADOS', 'PARMESANO': 'LACTEOS Y DERIVADOS', 'YOGURT': 'LACTEOS Y DERIVADOS',
    'CLORO': 'PRODUCTO DE LIMPIEZA', 'JABON': 'PRODUCTO DE LIMPIEZA', 'JABON LIQUIDO': 'PRODUCTO DE LIMPIEZA', 
    'PAPEL': 'PRODUCTO DE LIMPIEZA',
    'AMARILLO LIQUIDO': 'QUESOS Y DERIVADOS', 'AMARILLO REBANADO': 'QUESOS Y DERIVADOS', 'BARRA': 'QUESOS Y DERIVADOS', 
    'CANASTO': 'QUESOS Y DERIVADOS', 'COTIJA': 'QUESOS Y DERIVADOS', 'DOBLE CREMA': 'QUESOS Y DERIVADOS', 
    'GOUDA': 'QUESOS Y DERIVADOS', 'MANCHEGO': 'QUESOS Y DERIVADOS', 'MENONA': 'QUESOS Y DERIVADOS', 
    'MOZARELLA': 'QUESOS Y DERIVADOS', 'NATILLA': 'QUESOS Y DERIVADOS', 'QUESO AMARILLO': 'QUESOS Y DERIVADOS', 
    'QUESO CHIHUAHUA': 'QUESOS Y DERIVADOS', 'QUESO COTTAGE': 'QUESOS Y DERIVADOS', 'QUESO CREMA': 'QUESOS Y DERIVADOS', 
    'QUESO DE CABRA': 'QUESOS Y DERIVADOS', 'QUESO LIQUIDO': 'QUESOS Y DERIVADOS', 'QUESO OAXACA': 'QUESOS Y DERIVADOS', 
    'QUESO PARMESANO': 'QUESOS Y DERIVADOS', 'QUESO RALLADO': 'QUESOS Y DERIVADOS', 'SINCHO': 'QUESOS Y DERIVADOS',
    'RECORTE': 'RECORTE', 'REJA': 'REJA'
}

def get_category_info(description):
    desc_upper = description.upper()
    # Longest match first
    sorted_subs = sorted(cat_map.keys(), key=len, reverse=True)
    for sub in sorted_subs:
        if sub in desc_upper:
            return cat_map[sub], sub
    return "OTROS", "OTROS"

# Main Logic
def main():
    json_path = 'dashboard_data.json'
    if not os.path.exists(json_path):
        print(f"Error: {json_path} not found.")
        return

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 1. Update Date
    if DATE_JSON not in data['dates']:
        data['dates'].append(DATE_JSON)

    # 2. Extract and Update Branches
    for b_conf in branches_config:
        conn_str = (
            f"DRIVER={{ODBC Driver 18 for SQL Server}};"
            f"SERVER={b_conf['server']};"
            f"DATABASE={b_conf['db']};"
            f"UID={UID};PWD={PWD};"
            f"Encrypt=no;TrustServerCertificate=yes;"
        )
        try:
            print(f"Connecting to {b_conf['name']}...")
            conn = pyodbc.connect(conn_str, timeout=15)
            cursor = conn.cursor()

            # Total for Yesterday
            query_total = f"SELECT SUM(CAST(Total AS FLOAT)) FROM rventas WHERE Fecha = '{DATE_SQL}' AND Nombre <> 'FALTANTES EMPLEADOS'"
            cursor.execute(query_total)
            total_val = cursor.fetchone()[0] or 0.0
            
            # Update the branch array
            branch_found = False
            for b_data in data['branches']:
                if b_data['name'] == b_conf['name']:
                    b_data['values'].append(total_val)
                    branch_found = True
                    break
            if not branch_found:
                data['branches'].append({
                    "name": b_conf['name'], 
                    "values": [0.0] * (len(data['dates']) - 1) + [total_val]
                })

            # Detailed Products for Yesterday
            query_prods = f"SELECT Articulo, Descripcion, CAST(Cantidad AS FLOAT), CAST(Total AS FLOAT) FROM rventas WHERE Fecha = '{DATE_SQL}' AND Nombre <> 'FALTANTES EMPLEADOS'"
            cursor.execute(query_prods)
            for row in cursor.fetchall():
                cat, sub = get_category_info(row[1])
                data['products'].append({
                    "Sucursal": b_conf['name'],
                    "Fecha": DATE_JSON,
                    "Articulo": row[0],
                    "Descripcion": row[1],
                    "Cantidad": row[2],
                    "Total": row[3],
                    "categoria": cat,
                    "subcategoria": sub
                })
            
            conn.close()
        except Exception as e:
            print(f"Failed to extract from {b_conf['name']}: {e}")

    # Save JSON
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print("dashboard_data.json updated successfully.")

if __name__ == '__main__':
    main()
