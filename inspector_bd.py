#!/usr/bin/env python3
# ==============================================================================
# INSPECTOR DE BASE DE DATOS - SECRAGX
# DESCRIPCION: Consulta el estado de los datos almacenados en SQLite.
# ==============================================================================

import sqlite3
import pandas as pd
import os

DB_NAME = "mercados_secragx.db"

def main():
    if not os.path.exists(DB_NAME):
        print("Error: No existe la base de datos. Ejecute 'indexador.py' primero.")
        return

    conn = sqlite3.connect(DB_NAME)

    print(f"--- REPORTE DE ESTADO: {DB_NAME} ---\n")

    # 1. Conteo total
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM precios_diarios")
    total = cursor.fetchone()[0]
    print(f"TOTAL DE VELAS ALMACENADAS: {total:,}")
    print("-" * 50)

    # 2. Desglose por Simbolo
    print(f"{'SIMBOLO':<15} {'REGISTROS':<10} {'FECHA INICIO':<12} {'FECHA FIN':<12}")
    print("-" * 50)

    query = """
    SELECT
        simbolo,
        COUNT(*) as total,
        MIN(fecha) as inicio,
        MAX(fecha) as fin
    FROM precios_diarios
    GROUP BY simbolo
    ORDER BY total DESC
    """

    for row in cursor.execute(query):
        simbolo, conteo, inicio, fin = row
        print(f"{simbolo:<15} {conteo:<10} {inicio:<12} {fin:<12}")

    print("-" * 50)
    conn.close()

if __name__ == "__main__":
    main()
