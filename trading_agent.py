import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from yahooquery import Ticker
import warnings
warnings.filterwarnings('ignore')

PROFILO = {
    "eta": 48, "budget": 20000, "rischio": "media"
}

def get_isin(simbolo):
    """RECUPERA ISIN AUTOMATICAMENTE da Yahoo Finance"""
    try:
        ticker = yf.Ticker(simbolo)
        info = ticker.info
        isin = info.get('isin', info.get('symbol', 'N/D'))
        if isin == 'N/D':
            isin = info.get('isinCode', 'N/D')
        return isin[:12] if len(isin) > 12 else isin  # Taglia se troppo lungo
    except:
        return "N/D"

def compute_rsi(prices, window=14):
    delta = prices.diff()
    gain = delta.where(delta > 0, 0).rolling(window=window).mean()
    loss = -delta.where(delta < 0, 0).rolling(window=window).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)

def get_etf_info(simbolo):
    try:
        t = Ticker(simbolo)
        profile = t.fund_profile.get(simbolo, {})
        holdings = t.fund_holding_info.get(simbolo, {})
        top_holding = "N/D"
        if holdings and 'holdings' in holdings and holdings['holdings']:
            top_holding = holdings['holdings'][0].get('holdingName', 'N/D')
        return f"🏦 {top_holding}"
    except:
        return ""

def get_trend(simbolo):
    end = datetime.now()
    start = end - timedelta(days=60)
    data = yf.download(simbolo, start=start, end=end, progress=False)
    
    if data.empty or len(data) < 25:
        return {"error": "Dati insufficienti"}
    
    data['RSI'] = compute_rsi(data['Close'])
    data['MA20'] = data['Close'].rolling(20).mean()
    
    try:
        close_last = data['Close'].iloc[-1].item()
        ma20_last = data['MA20'].iloc[-1].item()
        rsi_last = data['RSI'].iloc[-1].item()
        
        trend = "INSUFFICIENT_DATA" if pd.isna(ma20_last) else ("UP" if close_last > ma20_last else "DOWN")
            
        return {
            "prezzo": close_last, "rsi": rsi_last, "trend": trend
        }
    except:
        return {"error": "Errore indicatori"}

def suggerisci_trade(simbolo, dati, profilo):
    if "error" in dati: 
        return f"{simbolo}: {dati['error']}"
    
    isin = get_isin(simbolo)
    prezzo = dati["prezzo"]
    rsi = dati["rsi"]
    trend = dati["trend"]
    alloc_max = profilo["budget"] * 0.1
    size = int(alloc_max / prezzo)
    
    base_msg = f"{simbolo} [{isin}] | €{prezzo:.0f} | RSI:{rsi:.1f} | {trend}"
    
    etf_info = get_etf_info(simbolo) if any(x in simbolo for x in ["SPY", "IWDA"]) else ""
    
    if profilo["rischio"] == "bassa" or profilo["eta"] > 50:
        if rsi < 40 and trend == "UP": 
            return base_msg + f"\n✅ BUY: {size} shares (~€{alloc_max:.0f}){etf_info}"
        return base_msg + "\n⏸️ HOLD conservativo"
    
    elif profilo["rischio"] == "media":
        if rsi < 30: 
            return base_msg + f"\n🟢 BUY: Forte segnale età {profilo['eta']}{etf_info}"
        if rsi > 70: 
            return base_msg + "\n🔴 SELL: Overbought"
        return base_msg + f"\n⏸️ HOLD{etf_info}"
    
    else:
        if trend == "UP": 
            return base_msg + f"\n🚀 BUY aggressivo{etf_info}"
        return base_msg + "\n📉 SHORT?"

def save_signals():
    """Excel con ISIN per Trade Republic/IBKR"""
    signals = []
    simboli = ["AAPL", "SPY", "ENI.MI", "UCG.MI", "ISP.MI", "SRG.MI", "FTSEMIB.MI", "IWDA.L"]
    
    for sym in simboli:
        print(f"🔍 Recupero ISIN {sym}...")
        dati = get_trend(sym)
        isin = get_isin(sym)
        signal = suggerisci_trade(sym, dati, PROFILO)
        signals.append([sym, isin, dati.get('prezzo',0), dati.get('rsi',0), signal])
    
    df = pd.DataFrame(signals, columns=['Simbolo', 'ISIN', 'Prezzo€', 'RSI', 'Segnale'])
    df.to_excel('segnali_trading_ISIN.xlsx', index=False)
    print("\n💾 SALVATO: segnali_trading_ISIN.xlsx ✅")

if __name__ == "__main__":
    print("🚀 Agente Finanza + ISIN AUTO - Profilo:", PROFILO)
    print("="*80)
    
    simboli = ["AAPL", "SPY", "ENI.MI", "UCG.MI", "ISP.MI", "SRG.MI", "FTSEMIB.MI", "IWDA.L"]
    for sym in simboli:
        print(f"\n🔍 Analisi {sym}...")
        dati = get_trend(sym)
        print(suggerisci_trade(sym, dati, PROFILO))
        print("-"*60)
    
    save_signals()
