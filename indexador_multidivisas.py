#!/usr/bin/env python3
# ==============================================================================
# INDEXADOR MAESTRO DE MERCADOS - SECRAGX
# OBJETIVO: Construir una base de datos historica local (SQLite).
# FRECUENCIA: Ejecutar diariamente (Cron).
# ==============================================================================

import sqlite3
import yfinance as yf
import pandas as pd
import os
from datetime import datetime

# ==============================================================================
# CONFIGURACION DEL JEFE
# ==============================================================================
# Nombre de la base de datos (se creara un archivo .db en esta carpeta)
DB_NAME = "mercados_secragx.db"

# Lista de activos a vigilar. Puede agregar aqui lo que quiera.
# Forex termina en =X, Cripto en -USD, Futuros en =F
SIMBOLOS_A_TRACKEAR = [
    "BTC-USD",   # Bitcoin
    "ETH-USD",   # Ethereum
    "EURUSD=X",  # Euro
    "GBPUSD=X",  # Libra Esterlina
    "GC=F",      # Oro (Futuros)
    "MNQ=F"
]

def inicializar_db():
    """Crea la estructura de la base de datos si no existe."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Creamos una tabla maestra
    # La CLAVE PRIMARIA es compuesta (fecha + simbolo) para evitar duplicados
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS precios_diarios (
            fecha TEXT,
            simbolo TEXT,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume REAL,
            PRIMARY KEY (fecha, simbolo)
        )
    ''')

    conn.commit()
    conn.close()
    print(f"[*] Base de datos '{DB_NAME}' verificada.")

def guardar_datos(simbolo):
    """Descarga y guarda datos de un simbolo especifico."""
    print(f" > Procesando: {simbolo}...")

    try:
        # Descargamos historial completo para asegurar que no falte nada.
        # SQLite es rapido, manejar 'INSERT OR IGNORE' es eficiente.
        # Para optimizar en el futuro, podriamos descargar solo los ultimos 5 dias.
        df = yf.download(simbolo, period="max", interval="1d", progress=False, auto_adjust=True)

        if df.empty:
            print(f"   [!] Error: Yahoo no devolvio datos para {simbolo}")
            return

        # Limpieza de MultiIndex
        if isinstance(df.columns, pd.MultiIndex):
            try: df.columns = df.columns.droplevel(1)
            except: df.columns = df.columns.get_level_values(0)

        df.columns = [c.lower() for c in df.columns]

        # Preparamos la conexion
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        contador_nuevos = 0

        # Iteramos e insertamos.
        # INSERT OR IGNORE significa: Si la fecha ya existe para ese simbolo, no hagas nada.
        # Esto evita duplicados y permite correr el script mil veces sin romper nada.
        for fecha, fila in df.iterrows():
            fecha_str = fecha.strftime('%Y-%m-%d')

            # Datos a insertar
            datos = (
                fecha_str,
                simbolo,
                fila['open'],
                fila['high'],
                fila['low'],
                fila['close'],
                fila['volume']
            )

            cursor.execute('''
                INSERT OR IGNORE INTO precios_diarios
                (fecha, simbolo, open, high, low, close, volume)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', datos)

            # Verificar si se inserto (rowcount sera 1 si fue nuevo, 0 si ya existia)
            if cursor.rowcount > 0:
                contador_nuevos += 1

        conn.commit()
        conn.close()
        print(f"   [OK] Registros nuevos guardados: {contador_nuevos}")

    except Exception as e:
        print(f"   [X] Error critico procesando {simbolo}: {e}")

def main():
    print(f"--- INICIANDO INDEXADOR ({datetime.now()}) ---")

    # 1. Preparar el terreno
    inicializar_db()

    # 2. Recolectar la cosecha
    for sym in SIMBOLOS_A_TRACKEAR:
        guardar_datos(sym)

    print("\n--- PROCESO TERMINADO. BASE DE DATOS ACTUALIZADA ---")

if __name__ == "__main__":
    main()
