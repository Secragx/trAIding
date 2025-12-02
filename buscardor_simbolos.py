#!/usr/bin/env python3
# ==============================================================================
# BUSCADOR DE TICKERS - SECRAGX
# OBJETIVO: Buscar simbolos validos en Yahoo Finance por nombre.
# USO: Ejecutar y escribir el nombre de la empresa (ej: "Bancolombia").
# ==============================================================================

import requests

def buscar_simbolo(consulta):
    # Definimos los encabezados para simular un navegador real y evitar bloqueos
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    # URL de la API de autocompletado de Yahoo Finance
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={consulta}"

    try:
        # Realizamos la solicitud web
        response = requests.get(url, headers=headers)
        data = response.json()

        # Verificamos si hay resultados en la lista 'quotes'
        if 'quotes' in data and len(data['quotes']) > 0:
            print(f"\nResultados encontrados para '{consulta}':")
            print("-" * 60)
            print(f"{'SIMBOLO':<15} | {'NOMBRE':<30} | {'TIPO':<10} | {'MERCADO'}")
            print("-" * 60)

            # Iteramos sobre cada resultado encontrado
            for item in data['quotes']:
                symbol = item.get('symbol', 'N/A')
                shortname = item.get('shortname', 'N/A')
                quoteType = item.get('quoteType', 'N/A')
                exchange = item.get('exchDisp', 'N/A')

                # Imprimimos la fila con formato alineado
                print(f"{symbol:<15} | {shortname:<30.28} | {quoteType:<10} | {exchange}")
            print("-" * 60)
        else:
            print(f"\n[!] No se encontraron simbolos para '{consulta}'.")

    except Exception as e:
        print(f"\n[!] Error de conexion: {e}")

def main():
    print("--- BUSCADOR DE MERCADOS SECRAGX ---")
    while True:
        try:
            # Solicitamos entrada al usuario
            busqueda = input("\nIngrese nombre a buscar (o 'salir'): ").strip()

            if busqueda.lower() == 'salir':
                break

            if len(busqueda) > 0:
                buscar_simbolo(busqueda)

        except KeyboardInterrupt:
            # Captura Control+C para salir limpiamente
            break

    print("\n--- Fin de la sesion ---")

if __name__ == "__main__":
    main()
