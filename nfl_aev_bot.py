# -*- coding: utf-8 -*-

"""
-----------------------------------------------------------------------------
Bot de Telegram para Monitoreo de Oportunidades de Apuestas en la NFL
Modelo: Arbitraje por Efecto de Vacío (AEV)
-----------------------------------------------------------------------------
Descripción:
Este bot monitorea continuamente datos de la NFL para identificar oportunidades
de apuestas en proposiciones de jugador. La lógica se basa en el modelo AEV,
que se activa cuando un jugador clave es descartado ("OUT") para un partido.

Para Poner en Marcha:
1. Instala las bibliotecas necesarias: pip install python-telegram-bot
2. Sube este código a un repositorio de GitHub.
3. Despliega en una plataforma como Render, configurando las variables
   de entorno TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID.
4. **IMPORTANTE**: Las funciones `get_..._api()` son simulaciones.
   Debes reemplazarlas con las llamadas a tus APIs reales de datos
   de lesiones, estadísticas, cuotas y depth charts.
-----------------------------------------------------------------------------
"""

import time
import logging
from telegram import Bot
from telegram.constants import ParseMode
import asyncio
import os # <-- IMPORTANTE: Módulo añadido para leer variables de entorno

# --- CONFIGURACIÓN DEL BOT Y APIs ---
# Las credenciales ahora se leen de las variables de entorno para mayor seguridad
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID')

# --- PARÁMETROS DEL MODELO AEV ---
MONITORING_INTERVAL_SECONDS = 60  # Intervalo de chequeo (60 segundos)
TARGET_SHARE_THRESHOLD = 20.0     # Umbral de Target Share para WR/TE
SNAP_SHARE_THRESHOLD = 50.0       # Umbral de Snap Share para RB
VALUE_DISCREPANCY_THRESHOLD = 20.0 # Umbral de discrepancia para emitir alerta

# Configuración del logging para ver el flujo de operaciones en la consola
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# SIMULACIÓN DE APIS - ¡REEMPLAZAR CON DATOS REALES!
# --------------------------------------------------------------------------
# En un entorno real, estas funciones harían llamadas HTTP a tus proveedores de API.

def get_mock_injury_feed():
    """
    SIMULACIÓN: Devuelve una lista de jugadores cuyo estado ha cambiado.
    En un caso real, aquí llamarías a tu API de lesiones y noticias.
    """
    # Escenario de prueba: Christian McCaffrey es marcado como "OUT"
    return [
        {
            "player_id": "cmc1",
            "name": "Christian McCaffrey",
            "team": "SF",
            "position": "RB",
            "status": "OUT",
            "game_info": {"visitor": "SF", "home": "LAR", "date": "2023-10-15"}
        }
    ]

def get_mock_player_stats(player_id):
    """
    SIMULACIÓN: Devuelve estadísticas para un jugador específico.
    Aquí conectarías tu base de datos de estadísticas.
    """
    stats_db = {
        "cmc1": {"target_share": 15.2, "snap_share": 85.5, "avg_opportunities": 22.5},
        "em1": {"target_share": 5.1, "snap_share": 14.5, "avg_opportunities": 4.0, "yards_per_opportunity": 5.2},
        # Añade más jugadores según sea necesario
    }
    return stats_db.get(player_id)

def get_mock_depth_chart(team):
    """
    SIMULACIÓN: Devuelve el depth chart para un equipo.
    Aquí llamarías a tu API de depth charts.
    """
    depth_charts = {
        "SF": {
            "RB": ["cmc1", "em1", "tdp1"], # McCaffrey, Mitchell, Davis-Price
            "WR": ["as1", "ba1", "jj1"],
            "TE": ["gk1", "dw1"]
        }
    }
    return depth_charts.get(team)

def get_mock_beneficiary_history(beneficiary_id, absent_player_id):
    """
    SIMULACIÓN: Busca en un historial de partidos si el beneficiario ha jugado sin el titular.
    Esto requiere una base de datos histórica robusta.
    """
    # Si encontramos historial, devolvemos el aumento de volumen.
    # Por ejemplo, si Mitchell tiene un aumento del 120% sin CMC.
    if beneficiary_id == "em1" and absent_player_id == "cmc1":
        return {"volume_increase_percent": 120.0}
    return None # No se encontró historial

def get_mock_betting_odds(player_id, prop_type="total_yards"):
    """
    SIMULACIÓN: Devuelve las cuotas de diferentes casas de apuestas.
    Aquí llamarías a tu API de cuotas.
    """
    odds_db = {
        "em1": {
            "total_yards": [
                {"book": "DraftKings", "line": 65.5, "price": -110},
                {"book": "FanDuel", "line": 64.5, "price": -115},
                {"book": "BetMGM", "line": 65.5, "price": -120},
            ]
        }
    }
    return odds_db.get(player_id, {}).get(prop_type)


# --------------------------------------------------------------------------
# LÓGICA DEL BOT AEV
# --------------------------------------------------------------------------

async def send_telegram_alert(alert_data):
    """
    Formatea y envía el mensaje de alerta final a Telegram.
    """
    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    
    # Formato del mensaje usando Markdown
    message = f"""
🚨 **ALERTA DE OPORTUNIDAD - MODELO AEV** 🚨

**Partido:** {alert_data['visitor']} @ {alert_data['home']}
**Fecha:** {alert_data['date']}

**Evento Clave:**
- **Jugador Ausente:** {alert_data['absent_player_name']}, {alert_data['absent_player_pos']}, {alert_data['team']}
- **Impacto:** {alert_data['vacant_share']:.1f}% de {'Target Share' if alert_data['absent_player_pos'] in ['WR', 'TE'] else 'Snap Share'} vacante.

**Oportunidad Detectada:**
- **Jugador Beneficiario:** {alert_data['beneficiary_name']}
- **Apuesta Sugerida:** OVER {alert_data['market_line']} {alert_data['prop_type']}
- **Cuota:** {alert_data['best_price']}

**Análisis del Modelo:**
- **Proyección AEV:** {alert_data['aev_projection']:.1f} Yardas
- **Línea de Mercado:** {alert_data['market_line']} Yardas
- **Discrepancia de Valor:** **+{alert_data['value_discrepancy']:.1f}%**

**Acción Rápida Recomendada. Las líneas pueden ajustarse.**
"""
    try:
        await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message, parse_mode=ParseMode.MARKDOWN)
        logger.info(f"Alerta enviada a Telegram para {alert_data['beneficiary_name']}.")
    except Exception as e:
        logger.error(f"Error al enviar alerta a Telegram: {e}")

def process_aev_opportunity(event):
    """
    Ejecuta el flujo completo del modelo AEV para un evento desencadenante.
    """
    logger.info(f"PASO 1: Evento detectado - {event['name']} ({event['position']}) marcado como 'OUT'.")

    # PASO 2: PROTOCOLO DE ANÁLISIS - FILTRO DE IMPACTO
    player_stats = get_mock_player_stats(event['player_id'])
    if not player_stats:
        logger.warning(f"No se encontraron estadísticas para {event['name']}. TERMINANDO PROCESO.")
        return

    is_impactful = False
    vacant_share = 0
    if event['position'] in ['WR', 'TE']:
        vacant_share = player_stats.get('target_share', 0)
        if vacant_share > TARGET_SHARE_THRESHOLD:
            is_impactful = True
    elif event['position'] == 'RB':
        vacant_share = player_stats.get('snap_share', 0)
        if vacant_share > SNAP_SHARE_THRESHOLD:
            is_impactful = True

    if not is_impactful:
        logger.info(f"PASO 2: El impacto de {event['name']} ({vacant_share}%) no supera el umbral. TERMINANDO PROCESO.")
        return
    
    logger.info(f"PASO 2: El jugador {event['name']} es de alto impacto ({vacant_share:.1f}%). Procediendo...")

    # PASO 3: IDENTIFICACIÓN DEL BENEFICIARIO
    depth_chart = get_mock_depth_chart(event['team'])
    if not depth_chart or event['position'] not in depth_chart:
        logger.warning(f"No se encontró depth chart para {event['team']}. TERMINANDO PROCESO.")
        return

    position_list = depth_chart[event['position']]
    try:
        player_index = position_list.index(event['player_id'])
        if player_index + 1 < len(position_list):
            beneficiary_id = position_list[player_index + 1]
            # Necesitamos el nombre real del beneficiario para la alerta
            # En un sistema real, tendrías una DB de jugadores id -> nombre
            beneficiary_name = "Elijah Mitchell" if beneficiary_id == "em1" else "Beneficiario Desconocido"
            logger.info(f"PASO 3: Beneficiario principal identificado: {beneficiary_name} ({beneficiary_id}).")
        else:
            logger.info("El jugador ausente era el último en el depth chart. TERMINANDO PROCESO.")
            return
    except ValueError:
        logger.warning(f"El jugador ausente {event['name']} no está en el depth chart. TERMINANDO PROCESO.")
        return

    # PASO 4: CÁLCULO DE PROYECCIÓN
    # Calcular Volumen Vacante
    vacant_volume = player_stats.get('avg_opportunities', 0)
    
    # Estimar Tasa de Absorción
    absorption_rate = 1.5 # Multiplicador estándar
    history = get_mock_beneficiary_history(beneficiary_id, event['player_id'])
    if history and 'volume_increase_percent' in history:
        absorption_rate = 1.0 + (history['volume_increase_percent'] / 100.0)
        logger.info(f"Se encontró historial. Tasa de absorción personalizada: {absorption_rate:.2f}x")
    else:
        logger.info("No se encontró historial. Usando tasa de absorción estándar: 1.5x")

    # Calcular Nuevo Volumen Proyectado y Producción
    beneficiary_stats = get_mock_player_stats(beneficiary_id)
    if not beneficiary_stats:
        logger.warning(f"No se encontraron estadísticas para el beneficiario {beneficiary_name}. TERMINANDO PROCESO.")
        return
        
    avg_beneficiary_volume = beneficiary_stats.get('avg_opportunities', 0)
    new_projected_volume = avg_beneficiary_volume + (vacant_volume * absorption_rate)
    
    efficiency = beneficiary_stats.get('yards_per_opportunity', 0)
    aev_projection = new_projected_volume * efficiency
    logger.info(f"PASO 4: Proyección AEV calculada para {beneficiary_name}: {aev_projection:.1f} yardas.")

    # PASO 5: ANÁLISIS DE MERCADO Y VALIDACIÓN DE VALOR
    prop_type = "Yardas Totales" if event['position'] == 'RB' else "Yardas por Recepción"
    odds = get_mock_betting_odds(beneficiary_id, prop_type="total_yards") # Adaptar prop_type si es necesario
    
    if not odds or len(odds) < 3:
        logger.warning(f"No hay suficientes líneas de apuestas para {beneficiary_name}. TERMINANDO PROCESO.")
        return

    # Encontrar la línea más baja para una apuesta OVER
    favorable_bet = min(odds, key=lambda x: x['line'])
    market_line = favorable_bet['line']
    best_price = favorable_bet['price']
    
    logger.info(f"PASO 5: Línea de mercado más favorable encontrada: {market_line} yardas con cuota {best_price}.")

    # Calcular Discrepancia de Valor
    if market_line == 0:
        logger.warning("La línea de mercado es 0. Evitando división por cero.")
        return
        
    value_discrepancy = ((aev_projection / market_line) - 1) * 100

    if value_discrepancy < VALUE_DISCREPANCY_THRESHOLD:
        logger.info(f"La discrepancia de valor ({value_discrepancy:.1f}%) no supera el umbral de +{VALUE_DISCREPANCY_THRESHOLD}%. TERMINANDO PROCESO.")
        return
        
    logger.info(f"Discrepancia de valor ({value_discrepancy:.1f}%) es > {VALUE_DISCREPANCY_THRESHOLD}%. ¡OPORTUNIDAD ENCONTRADA!")

    # PASO 6: EMITIR ALERTA EN TELEGRAM
    alert_data = {
        'visitor': event['game_info']['visitor'],
        'home': event['game_info']['home'],
        'date': event['game_info']['date'],
        'absent_player_name': event['name'],
        'absent_player_pos': event['position'],
        'team': event['team'],
        'vacant_share': vacant_share,
        'beneficiary_name': beneficiary_name,
        'prop_type': prop_type,
        'market_line': market_line,
        'best_price': best_price,
        'aev_projection': aev_projection,
        'value_discrepancy': value_discrepancy
    }
    # Usamos asyncio.run para llamar a la función asíncrona desde nuestro bucle síncrono
    asyncio.run(send_telegram_alert(alert_data))


def main():
    """
    Función principal que inicia el bucle de monitoreo.
    """
    logger.info("Iniciando el Bot de Monitoreo AEV...")
    processed_events = set() # Para no procesar el mismo evento múltiples veces

    while True:
        try:
            logger.info("Consultando feed de lesiones...")
            # Aquí es donde obtienes los datos de tu API
            injury_feed = get_mock_injury_feed() 
            
            for event in injury_feed:
                # Comprobar si es un evento desencadenante
                is_trigger = (
                    event.get("status") == "OUT" and
                    event.get("position") in ["WR", "RB", "TE"]
                )
                
                # Comprobar si ya se procesó
                event_key = f"{event.get('player_id')}-{event.get('status')}"
                if is_trigger and event_key not in processed_events:
                    process_aev_opportunity(event)
                    processed_events.add(event_key)

            time.sleep(MONITORING_INTERVAL_SECONDS)

        except Exception as e:
            logger.error(f"Ocurrió un error en el bucle principal: {e}")
            time.sleep(MONITORING_INTERVAL_SECONDS)

if __name__ == '__main__':
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.error("#####################################################################")
        logger.error("### ERROR: No se encontraron las variables de entorno              ###")
        logger.error("### TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID deben estar configuradas. ###")
        logger.error("#####################################################################")
    else:
        main()

