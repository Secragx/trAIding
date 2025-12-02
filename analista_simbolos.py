#!/usr/bin/env python3
# ==============================================================================
# REPORTERO GRAFICO v5.3 - SECRAGX
# FIX: Correccion critica de tipo Booleano para mplfinance
# ==============================================================================

import sqlite3
import pandas as pd
import sys
import os
import numpy as np
import yfinance as yf
import google.generativeai as genai
import mplfinance as mpf
import requests
import xml.etree.ElementTree as ET
from datetime import datetime

# CONFIGURACION
DB_NAME = "mercados_secragx.db"
CLAVE_API_GEMINI = "AIzaSyD2-EzMrojYwvQNhI3JNRAsoWt6CpecdZQ"

def limpiar_pantalla():
    os.system('cls' if os.name == 'nt' else 'clear')

def configurar_gemini():
    """Conecta a Gemini buscando el modelo Flash disponible."""
    if "PEGUE_" in CLAVE_API_GEMINI: return None
    try:
        genai.configure(api_key=CLAVE_API_GEMINI)
        return genai.GenerativeModel('gemini-2.5-flash')
    except: return None

# ==============================================================================
# MODULO DE NOTICIAS DE RESPALDO (Google News RSS)
# ==============================================================================
def obtener_noticias_rss(simbolo):
    try:
        query = simbolo.replace("-USD", " crypto").replace("=X", " forex").replace("=F", " futures")
        url = f"https://news.google.com/rss/search?q={query}+when:7d&hl=en-US&gl=US&ceid=US:en"

        resp = requests.get(url, timeout=5)
        root = ET.fromstring(resp.content)

        noticias = []
        for item in root.findall('./channel/item')[:3]:
            titulo = item.find('title').text
            if " - " in titulo:
                partes = titulo.rsplit(" - ", 1)
                titulo_limpio = f"{partes[0]} ({partes[1]})"
            else:
                titulo_limpio = f"{titulo} (Google News)"
            noticias.append(f"- {titulo_limpio}")

        return noticias
    except Exception as e:
        return []

# ==============================================================================
# MOTOR GRAFICO INTELIGENTE
# ==============================================================================
def generar_imagen_grafico(df, simbolo, inicio):
    if df.empty: return None

    df_plot = df.copy()
    df_plot['fecha'] = pd.to_datetime(df_plot['fecha'])
    df_plot.set_index('fecha', inplace=True)

    nombre_img = f"grafico_{simbolo}_{inicio}.png"

    # FIX CRITICO v5.3: Convertir numpy.bool_ a bool nativo de Python
    # Esto soluciona el error "validator returned False"
    tiene_volumen = bool(df_plot['volume'].sum() > 0)

    # Estilo visual
    estilo = mpf.make_mpf_style(base_mpf_style='yahoo', rc={'font.size': 10})

    try:
        # Configuracion del panel si hay volumen o no
        if tiene_volumen:
            mpf.plot(
                df_plot,
                type='candle',
                mav=(20, 50),
                volume=True,
                title=f"\n{simbolo} ({inicio})",
                style=estilo,
                savefig=dict(fname=nombre_img, dpi=100, bbox_inches='tight'),
                figratio=(12, 6),
                figscale=1.0
            )
        else:
            # Si no hay volumen (Forex), no intentamos graficarlo
            mpf.plot(
                df_plot,
                type='candle',
                mav=(20, 50),
                volume=False, # Forzamos False nativo
                title=f"\n{simbolo} ({inicio})",
                style=estilo,
                savefig=dict(fname=nombre_img, dpi=100, bbox_inches='tight'),
                figratio=(12, 6),
                figscale=1.0
            )
        return nombre_img
    except Exception as e:
        print(f"Error generando imagen: {e}")
        return None

# ==============================================================================
# LOGICA DE DATOS
# ==============================================================================
def obtener_datos_inteligentes(simbolo):
    try:
        tick = yf.Ticker(simbolo)
        info = tick.info

        datos = {
            'nombre': info.get('shortName', simbolo),
            'tipo': info.get('quoteType', 'N/A'),
            'sector': info.get('sector') or info.get('category', 'N/A'),
            'precio_actual': info.get('currentPrice') or info.get('regularMarketPrice', 0),
            'apertura_hoy': info.get('regularMarketOpen', 0),
            'rango_dia': f"{info.get('dayLow', 0):.2f} - {info.get('dayHigh', 0):.2f}",
            'volumen_24h': info.get('volume', 0),
            'market_cap': info.get('marketCap', 0),
            'resumen': (info.get('longBusinessSummary') or info.get('description') or "Sin descripción.")[:400] + "..."
        }

        # NOTICIAS (Logica Hibrida)
        noticias = []
        if tick.news:
            for n in tick.news[:3]:
                t = n.get('title')
                p = n.get('publisher')
                if t and p:
                    noticias.append(f"- {t} ({p})")

        if not noticias or len(noticias) < 2:
            print("   [i] Reforzando noticias con Google News RSS...")
            noticias_backup = obtener_noticias_rss(simbolo)
            noticias.extend(noticias_backup)

        noticias = noticias[:4]
        if not noticias:
            noticias = ["- No se encontraron noticias recientes relevantes."]

        return datos, noticias
    except Exception as e:
        print(f"Error en datos inteligentes: {e}")
        return {'nombre': simbolo, 'resumen': 'Error'}, ["- Datos no disponibles"]

def consultar_db(simbolo, inicio, fin):
    if not os.path.exists(DB_NAME): return pd.DataFrame()
    conn = sqlite3.connect(DB_NAME)
    try:
        df = pd.read_sql_query("SELECT * FROM precios_diarios WHERE simbolo=? AND fecha>=? AND fecha<=? ORDER BY fecha ASC",
                               conn, params=(simbolo, inicio, fin))
        conn.close()
        return df
    except: return pd.DataFrame()

def calcular_metricas_tecnicas(df):
    if len(df) < 50: return {}
    ultimo = df.iloc[-1]
    precio = ultimo['close']
    sma50 = df['close'].rolling(50).mean().iloc[-1]
    tendencia = "ALCISTA" if precio > sma50 else "BAJISTA"

    return {
        'tendencia': tendencia,
        'sma50': sma50,
        'volatilidad': df['close'].std(),
        'rendimiento': ((df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0]) * 100,
        'cierre': precio
    }

def consultar_ia(modelo, simbolo, metricas, fund, noticias):
    if not modelo: return "IA No disponible."

    prompt = f"""
    Actua como Director de Estrategia para Secragx. Analiza: {simbolo}.

    DATOS ACTUALES (FUNDAMENTAL):
    - Precio Hoy: ${fund.get('precio_actual', 0):,.2f}
    - Contexto: {fund.get('resumen')}

    DATOS DEL PERIODO (TECNICO):
    - Rendimiento Hist: {metricas.get('rendimiento', 0):.2f}%
    - Tendencia LP: {metricas.get('tendencia')} (vs SMA50)

    TITULARES CLAVE:
    {chr(10).join(noticias)}

    MISION:
    1. Interpreta el sentimiento de las noticias.
    2. Cruza esto con el dato tecnico.
    3. Da una conclusion directa para Secragx.
    """
    try:
        return modelo.generate_content(prompt).text
    except Exception as e: return f"Error Gemini: {e}"

def generar_md(simbolo, df, imagen_path, fund, noticias, analisis, inicio, fin, metricas):
    precio_ini = df['open'].iloc[0]
    precio_fin = df['close'].iloc[-1]
    color_cambio = "🟢" if metricas['rendimiento'] > 0 else "🔴"

    # LIMPIEZA DE FUNDAMENTALES: Si el valor es 0 o N/A, no lo mostramos
    filas_fundamentales = []
    filas_fundamentales.append(f"* **Precio Actual:** ${fund.get('precio_actual', 0):,.4f}")
    filas_fundamentales.append(f"* **Rango Diario:** {fund.get('rango_dia')}")

    if fund.get('market_cap', 0) > 0:
        filas_fundamentales.append(f"* **Market Cap:** ${fund.get('market_cap', 0):,.0f}")
    if fund.get('volumen_24h', 0) > 0:
        filas_fundamentales.append(f"* **Volumen 24h:** {fund.get('volumen_24h', 0):,.0f}")

    filas_fundamentales.append(f"* **Sector/Tipo:** {fund.get('sector', 'N/A')} ({fund.get('tipo', 'N/A')})")
    bloque_fundamentales = "\n".join(filas_fundamentales)

    md = f"""
# 📈 REPORTE DE INTELIGENCIA: {fund['nombre']}
**Para:** Supremo Secragx | **Fecha:** {datetime.now().strftime('%Y-%m-%d')}

---

## 1. RESUMEN EJECUTIVO (Periodo Solicitado)
**Desde:** `{inicio}` **Hasta:** `{fin}`

| Metrica | Valor |
| :--- | :--- |
| **Precio Inicio** | ${precio_ini:,.4f} |
| **Precio Final** | **${precio_fin:,.4f}** {color_cambio} |
| **Rendimiento** | **{metricas['rendimiento']:+.2f}%** |
| **Volatilidad** | ${metricas['volatilidad']:.4f} |

---

## 2. RADIOGRAFIA TECNICA
![Grafico Tecnico]({imagen_path})

---

## 3. FUNDAMENTALES EN TIEMPO REAL (HOY)
{bloque_fundamentales}

**📰 Radar de Noticias Influyentes:**
{chr(10).join(noticias)}

---

## 4. ANALISIS ESTRATEGICO (IA)
{analisis}

_Sistema Secragx v5.3_
    """
    return md

def main():
    limpiar_pantalla()
    print("=== REPORTERO GRAFICO v5.3 (STABLE FIX) ===")

    simbolo = input("Activo (ej. EURUSD=X): ").strip().upper()
    inicio = input("Inicio (YYYY-MM-DD): ").strip()
    fin = input("Fin    (YYYY-MM-DD): ").strip()

    if not simbolo: return

    print("\n[1/5] Consultando Boveda Local...")
    df = consultar_db(simbolo, inicio, fin)
    if df.empty:
        print(" [!] No hay datos en DB. Ejecute 'indexador.py' primero.")
        return

    print("[2/5] Calculando Metricas...")
    metricas = calcular_metricas_tecnicas(df)

    print("[3/5] Obteniendo Fundamentales y Noticias Reales...")
    fund, noticias = obtener_datos_inteligentes(simbolo)

    print("[4/5] Renderizando Imagen...")
    imagen = generar_imagen_grafico(df, simbolo, inicio)
    if not imagen:
        print("Error critico en generacion de imagen. Verifique logs.")
        return

    print("[5/5] Consultando a Gemini...")
    gemini = configurar_gemini()
    analisis = consultar_ia(gemini, simbolo, metricas, fund, noticias)

    archivo_md = f"Reporte_GRAFICO_{simbolo}_{inicio}.md"
    with open(archivo_md, "w", encoding="utf-8") as f:
        f.write(generar_md(simbolo, df, imagen, fund, noticias, analisis, inicio, fin, metricas))

    print(f"\n[OK] Reporte Generado: {archivo_md}")
    print(f"     Noticias encontradas: {len(noticias)}")

if __name__ == "__main__":
    main()
