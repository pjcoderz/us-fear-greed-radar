import asyncio
import datetime
import glob
import json
import math
import os
import shutil
import smtplib
import struct
import subprocess
import tempfile
import wave
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from io import StringIO

import numpy as np
import pandas as pd
import requests
import yfinance as yf

DATA_DIR = "data"
JSON_PATH = os.path.join(DATA_DIR, "sentiment_data.json")
CSV_PATH = os.path.join(DATA_DIR, "history_backtest.csv")
AUDIO_PATH = os.path.join(DATA_DIR, "daily_brief.mp3")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://edition.cnn.com/",
}

SECOND_ORDER_META = {
    "first_wave_trap": {
        "label": "🔴 陷阱燈 / 第一波恐慌",
        "alert": True,
        "note": "本頁紅燈常對應上一頁綠燈；第一波搶反彈易套牢成失望賣壓，先等是否二次下探，不急著一次重壓。",
    },
    "second_dip_panic": {
        "label": "🟠 二次恐慌探底",
        "alert": True,
        "note": "出現二次下跌且恐慌程度高於前一波，較接近情緒宣洩尾聲，但仍保留三度下跌警覺，緊盯止跌訊號。",
    },
    "second_stabilize": {
        "label": "🟡 二次止跌",
        "alert": True,
        "note": "恐慌不再惡化且價格不再破底，進入二次止跌觀察與小額試單階段，仍須防範假止跌。",
    },
    "confirmed_reversal": {
        "label": "🟢 確認轉強",
        "alert": True,
        "note": "恐慌降溫且站穩前 20 日高點，結構轉強，依紀律跟進並設好防守。",
    },
    "dormant": {
        "label": "⚪ 休眠燈",
        "alert": False,
        "note": "近期無雙燈／三燈恐慌背景且無二次探底或轉強訊號，維持常態觀察。",
    },
}


def find_csv_case_insensitive(keywords, exclude_names=None):
    exclude_names = {n.lower() for n in (exclude_names or [])}
    candidates = []
    for folder in [".", DATA_DIR]:
        if os.path.isdir(folder):
            for path in glob.glob(os.path.join(folder, "*.csv")):
                fname = os.path.basename(path).lower()
                if fname in exclude_names:
                    continue
                if any(kw in fname for kw in keywords):
                    candidates.append(path)
    candidates.sort(key=lambda p: os.path.getsize(p), reverse=True)
    return candidates[0] if candidates else None


def load_local_vix():
    path = find_csv_case_insensitive(["vix"], exclude_names=["history_backtest.csv"])
    if not path:
        return pd.Series(dtype=float)
    try:
        df = pd.read_csv(path)
        df.columns = [c.strip() for c in df.columns]
        date_col = next((c for c in df.columns if "date" in c.lower()), df.columns[0])
        close_col = next((c for c in df.columns if "close" in c.lower() or "vix" in c.lower()), df.columns[-1])
        df["Date"] = pd.to_datetime(df[date_col], errors="coerce").dt.normalize()
        df["VIX"] = pd.to_numeric(df[close_col], errors="coerce")
        df = df.dropna(subset=["Date", "VIX"]).drop_duplicates(subset=["Date"], keep="last").sort_values("Date")
        return df.set_index("Date")["VIX"]
    except Exception as e:
        print(f"[WARN] load_local_vix failed ({path}): {e}")
        return pd.Series(dtype=float)


def load_local_cnn():
    path = find_csv_case_insensitive(["fear", "greed", "cnn"], exclude_names=["history_backtest.csv"])
    if not path:
        return pd.Series(dtype=float)
    try:
        df = pd.read_csv(path)
        df.columns = [c.strip() for c in df.columns]
        date_col = next((c for c in df.columns if "date" in c.lower()), df.columns[0])
        val_col = next(
            (c for c in df.columns if any(k in c.lower() for k in ["fear", "greed", "score", "value", "cnn", "close"])),
            df.columns[-1],
        )
        df["Date"] = pd.to_datetime(df[date_col], errors="coerce").dt.normalize()
        df["CNN_FG"] = pd.to_numeric(df[val_col], errors="coerce")
        df = df.dropna(subset=["Date", "CNN_FG"]).drop_duplicates(subset=["Date"], keep="last").sort_values("Date")
        return df.set_index("Date")["CNN_FG"]
    except Exception as e:
        print(f"[WARN] load_local_cnn failed ({path}): {e}")
        return pd.Series(dtype=float)


def load_local_aaii():
    path = find_csv_case_insensitive(["aaii", "sentiment"], exclude_names=["history_backtest.csv"])
    if not path:
        return pd.Series(dtype=float)
    try:
        df = pd.read_csv(path)
        df.columns = [c.strip() for c in df.columns]
        date_col = next((c for c in df.columns if "date" in c.lower()), df.columns[0])
        bear_col = next((c for c in df.columns if "bear" in c.lower()), None)
        if not bear_col:
            return pd.Series(dtype=float)
        df["Date"] = pd.to_datetime(df[date_col], errors="coerce").dt.normalize()
        df[bear_col] = (
            df[bear_col]
            .astype(str)
            .str.replace("%", "", regex=False)
            .str.strip()
        )
        df["AAII_Bearish"] = pd.to_numeric(df[bear_col], errors="coerce")
        df = df.dropna(subset=["Date", "AAII_Bearish"]).drop_duplicates(subset=["Date"], keep="last").sort_values("Date")
        if not df.empty and df["AAII_Bearish"].max() <= 1.0:
            df["AAII_Bearish"] = df["AAII_Bearish"] * 100.0
        return df.set_index("Date")["AAII_Bearish"]
    except Exception as e:
        print(f"[WARN] load_local_aaii failed ({path}): {e}")
        return pd.Series(dtype=float)


def fetch_cnn_fear_greed(local_cnn_series):
    url = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
    live_series = pd.Series(dtype=float)
    current_score = None
    rating = "Unknown"
    prev_close = None

    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        data = resp.json()

        fg = data.get("fear_and_greed", {})
        if fg.get("score") is not None:
            current_score = round(float(fg["score"]), 2)
        rating = str(fg.get("rating", "Unknown"))
        if fg.get("previous_close") is not None:
            prev_close = round(float(fg["previous_close"]), 2)

        hist_list = data.get("fear_and_greed_historical", {}).get("data", [])
        rows = []
        for item in hist_list:
            ts = item.get("x")
            val = item.get("y")
            if ts is not None and val is not None:
                dt = pd.to_datetime(ts, unit="ms").normalize()
                rows.append((dt, float(val)))
        if rows:
            df_live = (
                pd.DataFrame(rows, columns=["Date", "CNN_FG"])
                .drop_duplicates(subset=["Date"], keep="last")
                .sort_values("Date")
            )
            live_series = df_live.set_index("Date")["CNN_FG"]
    except Exception as e:
        print(f"[WARN] CNN live API fetch failed: {e}")

    combined = pd.concat([local_cnn_series, live_series])
    combined = combined[~combined.index.duplicated(keep="last")].sort_index()

    if not combined.empty:
        if current_score is None:
            current_score = round(float(combined.iloc[-1]), 2)
        if prev_close is None and len(combined) >= 2:
            prev_close = round(float(combined.iloc[-2]), 2)
        if prev_close is None:
            prev_close = current_score
        if rating == "Unknown":
            if current_score <= 25:
                rating = "Extreme Fear"
            elif current_score <= 45:
                rating = "Fear"
            elif current_score <= 55:
                rating = "Neutral"
            elif current_score <= 75:
                rating = "Greed"
            else:
                rating = "Extreme Greed"
    else:
        current_score = 50.0
        prev_close = 50.0
        rating = "Neutral"

    return {
        "score": current_score,
        "rating": rating,
        "prev_close": prev_close,
        "series": combined,
    }


def fetch_aaii_sentiment(local_aaii_series):
    latest = {
        "date": str(local_aaii_series.index.max().date()) if not local_aaii_series.empty else "N/A",
        "bullish": 35.0,
        "neutral": 30.0,
        "bearish": round(float(local_aaii_series.iloc[-1]), 2) if not local_aaii_series.empty else 35.0,
    }
    latest["spread"] = round(latest["bullish"] - latest["bearish"], 2)
    live_series = pd.Series(dtype=float)

    try:
        resp = requests.get("https://www.aaii.com/sentimentsurvey/sent_results", headers=HEADERS, timeout=20)
        if resp.status_code == 200:
            tables = pd.read_html(StringIO(resp.text))
            for tbl in tables:
                cols = [str(c).lower() for c in tbl.columns]
                if any("bull" in c for c in cols) and any("bear" in c for c in cols):
                    tbl.columns = [str(c).strip() for c in tbl.columns]
                    date_col = tbl.columns[0]
                    bull_col = next(c for c in tbl.columns if "bull" in c.lower())
                    neut_col = next(c for c in tbl.columns if "neut" in c.lower())
                    bear_col = next(c for c in tbl.columns if "bear" in c.lower())

                    sub = tbl[[date_col, bull_col, neut_col, bear_col]].copy()
                    sub["Date"] = pd.to_datetime(sub[date_col], errors="coerce").dt.normalize()
                    for col in [bull_col, neut_col, bear_col]:
                        sub[col] = (
                            sub[col]
                            .astype(str)
                            .str.replace("%", "", regex=False)
                            .str.strip()
                        )
                        sub[col] = pd.to_numeric(sub[col], errors="coerce")
                    sub = sub.dropna(subset=["Date", bear_col]).sort_values("Date")
                    if not sub.empty:
                        last_row = sub.iloc[-1]
                        latest = {
                            "date": str(last_row["Date"].date()),
                            "bullish": round(float(last_row[bull_col]), 2),
                            "neutral": round(float(last_row[neut_col]), 2),
                            "bearish": round(float(last_row[bear_col]), 2),
                            "spread": round(float(last_row[bull_col] - last_row[bear_col]), 2),
                        }
                        live_series = sub.drop_duplicates(subset=["Date"], keep="last").set_index("Date")[bear_col]
                        break
    except Exception as e:
        print(f"[WARN] AAII live scrape skipped: {e}")

    combined = pd.concat([local_aaii_series, live_series])
    combined = combined[~combined.index.duplicated(keep="last")].sort_index()
    if not combined.empty and latest["date"] == "N/A":
        latest["date"] = str(combined.index.max().date())
        latest["bearish"] = round(float(combined.iloc[-1]), 2)
        latest["spread"] = round(latest["bullish"] - latest["bearish"], 2)

    return latest, combined


def download_close_series(ticker, start_date="1990-01-01"):
    try:
        df = yf.download(ticker, start=start_date, progress=False, auto_adjust=True)
        if df is None or df.empty:
            return pd.Series(dtype=float)
        if isinstance(df.columns, pd.MultiIndex):
            s = df["Close"][ticker]
        else:
            s = df["Close"]
        s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
        s = pd.to_numeric(s, errors="coerce").dropna().sort_index()
        return s[~s.index.duplicated(keep="last")]
    except Exception as e:
        print(f"[WARN] yfinance download failed for {ticker}: {e}")
        return pd.Series(dtype=float)


def compute_empirical_win_rates(df, cnn_now, vix_now, aaii_bear_now):
    horizons = {"21D": 21, "63D": 63, "126D": 126, "252D": 252}
    results = {}

    for code, days in horizons.items():
        fwd_sp = df["SP500"].shift(-days) / df["SP500"] - 1.0
        fwd_ndx = df["NDX"].shift(-days) / df["NDX"] - 1.0

        cnn_thresh = min(max(cnn_now + 3.0, 25.0), 45.0) if cnn_now <= 45 else 45.0
        mask_cnn = df["CNN_FG"].notna() & (df["CNN_FG"] <= cnn_thresh) & fwd_sp.notna()
        if mask_cnn.sum() >= 15:
            win_cnn = float((fwd_sp[mask_cnn] > 0).mean() * 100.0)
        else:
            valid_cnn = df["CNN_FG"].notna() & fwd_sp.notna()
            win_cnn = float((fwd_sp[valid_cnn] > 0).mean() * 100.0) if valid_cnn.sum() > 0 else 70.0

        vix_thresh = max(min(vix_now - 2.0, 30.0), 20.0) if vix_now >= 20 else 20.0
        mask_vix = df["VIX"].notna() & (df["VIX"] >= vix_thresh) & fwd_sp.notna()
        if mask_vix.sum() >= 15:
            win_vix = float((fwd_sp[mask_vix] > 0).mean() * 100.0)
        else:
            valid_vix = df["VIX"].notna() & fwd_sp.notna()
            win_vix = float((fwd_sp[valid_vix] > 0).mean() * 100.0) if valid_vix.sum() > 0 else 72.0

        if aaii_bear_now >= 50.0:
            aaii_bonus = 6.0
        elif aaii_bear_now >= 40.0:
            aaii_bonus = 3.0
        else:
            aaii_bonus = 1.5

        final_win = min(round(0.5 * win_cnn + 0.5 * win_vix + aaii_bonus, 2), 99.5)

        mask_combo = mask_vix if cnn_now > 45 else (mask_cnn | mask_vix)
        if mask_combo.sum() < 10:
            mask_combo = fwd_sp.notna()

        sp_avg = float(fwd_sp[mask_combo].mean() * 100.0) if mask_combo.sum() > 0 else 0.0
        ndx_valid = mask_combo & fwd_ndx.notna()
        ndx_avg = float(fwd_ndx[ndx_valid].mean() * 100.0) if ndx_valid.sum() > 0 else sp_avg

        results[code] = {
            "final_win_rate": final_win,
            "win_cnn": round(win_cnn, 2),
            "win_vix": round(win_vix, 2),
            "aaii_bonus": round(aaii_bonus, 2),
            "sp_avg_ret": round(sp_avg, 2),
            "ndx_avg_ret": round(ndx_avg, 2),
            "sample_size": int(mask_combo.sum()),
        }

    return results


def compute_second_order_summary(df, col_name, display_name):
    """
    二階思考狀態燈號（先檢視近 20 日內是否出現第一頁雙燈/三燈，再判斷第一波陷阱、
    二次恐慌探底、二次止跌或確認轉強；所有高低點均以 .shift(1) 防前視偏誤）。
    """
    default_res = {
        "asset": display_name,
        "state": "dormant",
        "label": SECOND_ORDER_META["dormant"]["label"],
        "note": SECOND_ORDER_META["dormant"]["note"],
        "close": None,
        "upper_10": None,
        "upper_20": None,
        "vix_pct_chg": 0.0,
        "is_alert": False,
    }
    if df is None or df.empty or col_name not in df.columns:
        return default_res

    price = pd.to_numeric(df[col_name], errors="coerce")
    vix = pd.to_numeric(df.get("VIX", pd.Series(index=df.index, dtype=float)), errors="coerce")
    cnn = pd.to_numeric(df.get("CNN_FG", pd.Series(index=df.index, dtype=float)), errors="coerce")
    aaii = pd.to_numeric(df.get("AAII_Bearish", pd.Series(index=df.index, dtype=float)), errors="coerce")

    g_cnn = (cnn <= 25.0).astype(int)
    g_vix = (vix >= 30.0).astype(int)
    g_aaii = (aaii >= 50.0).astype(int)
    green_cnt = g_cnn + g_vix + g_aaii
    has_prior_signal = (green_cnt.rolling(20, min_periods=1).max() >= 2) | (vix.rolling(20, min_periods=1).max() >= 28.0)

    u10 = price.rolling(10).max().shift(1)
    u20 = price.rolling(20).max().shift(1)
    l10 = price.rolling(10).min().shift(1)
    vix_chg = vix.pct_change()
    vix_prev1 = vix.shift(1)
    vix_prev2 = vix.shift(2)
    c_prev1 = price.shift(1)
    l10_prev1 = l10.shift(1)
    vix_max_10_prev = vix.rolling(10).max().shift(1)

    valid_idx = price.dropna().index
    if valid_idx.empty:
        return default_res

    last_dt = valid_idx[-1]
    c = float(price.loc[last_dt])
    v = float(vix.loc[last_dt]) if pd.notna(vix.loc[last_dt]) else None
    dv = float(vix_chg.loc[last_dt]) if pd.notna(vix_chg.loc[last_dt]) else None
    h10 = float(u10.loc[last_dt]) if pd.notna(u10.loc[last_dt]) else None
    h20 = float(u20.loc[last_dt]) if pd.notna(u20.loc[last_dt]) else None
    l10_now = float(l10.loc[last_dt]) if pd.notna(l10.loc[last_dt]) else None
    prior_ok = bool(has_prior_signal.loc[last_dt]) if pd.notna(has_prior_signal.loc[last_dt]) else False

    v1 = float(vix_prev1.loc[last_dt]) if pd.notna(vix_prev1.loc[last_dt]) else None
    v2 = float(vix_prev2.loc[last_dt]) if pd.notna(vix_prev2.loc[last_dt]) else None
    c1 = float(c_prev1.loc[last_dt]) if pd.notna(c_prev1.loc[last_dt]) else None
    l10_1 = float(l10_prev1.loc[last_dt]) if pd.notna(l10_prev1.loc[last_dt]) else None
    vmax10 = float(vix_max_10_prev.loc[last_dt]) if pd.notna(vix_max_10_prev.loc[last_dt]) else None

    is_second_dip = (
        prior_ok
        and l10_now is not None
        and c < l10_now
        and (
            (vmax10 is not None and v is not None and v >= vmax10)
            or (dv is not None and dv > 0.03)
        )
    )
    is_second_stab = (
        prior_ok
        and not is_second_dip
        and l10_now is not None
        and c >= l10_now
        and (c1 is not None and l10_1 is not None and c1 >= l10_1)
        and (
            (v is not None and v1 is not None and v <= v1)
            or (v is not None and v1 is not None and v2 is not None and v < v1 and v1 < v2)
        )
        and (h20 is None or c <= h20)
    )
    is_confirmed = (
        prior_ok
        and h20 is not None
        and c > h20
        and v is not None
        and v < 25.0
        and (dv is None or dv <= 0.0)
    )
    is_first_trap = (
        prior_ok
        and not is_second_dip
        and not is_second_stab
        and not is_confirmed
        and (
            (v is not None and v >= 28.0)
            or (dv is not None and dv > 0.03)
        )
    )

    if is_second_dip:
        state_key = "second_dip_panic"
    elif is_second_stab:
        state_key = "second_stabilize"
    elif is_confirmed:
        state_key = "confirmed_reversal"
    elif is_first_trap:
        state_key = "first_wave_trap"
    else:
        state_key = "dormant"

    meta = SECOND_ORDER_META[state_key]
    return {
        "asset": display_name,
        "state": state_key,
        "label": meta["label"],
        "note": meta["note"],
        "close": round(c, 2),
        "upper_10": round(h10, 2) if h10 is not None else None,
        "upper_20": round(h20, 2) if h20 is not None else None,
        "vix_pct_chg": round(dv * 100.0, 2) if dv is not None else 0.0,
        "is_alert": bool(meta["alert"]),
    }


def _format_second_order_line(so_item):
    c_str = f"{so_item['close']:,.2f}" if so_item["close"] is not None else "N/A"
    u10_str = f"{so_item['upper_10']:,.2f}" if so_item["upper_10"] is not None else "N/A"
    u20_str = f"{so_item['upper_20']:,.2f}" if so_item["upper_20"] is not None else "N/A"
    return (
        f"{so_item['asset']}：{so_item['label']}｜收盤 {c_str}（前10高 {u10_str} / 前20高 {u20_str}）"
        f"｜VIX日變動 {so_item['vix_pct_chg']:+.2f}%｜{so_item['note']}"
    )


def build_dengdengdeng_chime_wav(wav_path):
    """合成開頭清脆『登、登、登』三連音提示音效（C5 -> E5 -> G5）"""
    sample_rate = 24000
    notes = [(523.25, 0.22), (659.25, 0.22), (783.99, 0.36)]
    gap_sec = 0.06
    frames = bytearray()

    for freq, dur in notes:
        total_samples = int(sample_rate * dur)
        for i in range(total_samples):
            t = i / sample_rate
            env = min(1.0, i / (sample_rate * 0.015)) * math.exp(-3.2 * t)
            val = 0.45 * env * (
                math.sin(2 * math.pi * freq * t)
                + 0.25 * math.sin(2 * math.pi * freq * 2 * t)
            )
            sample_int = max(-32767, min(32767, int(val * 32767)))
            frames.extend(struct.pack("<h", sample_int))
        for _ in range(int(sample_rate * gap_sec)):
            frames.extend(struct.pack("<h", 0))

    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))


def get_indicator_stage_labels(payload):
    """回傳與圖卡一致的三指標階段評價標籤"""
    lights = payload.get("lights", {})
    cnn_lvl = lights.get("cnn_level", "yellow")
    vix_lvl = lights.get("vix_level", "yellow")
    aaii_lvl = lights.get("aaii_level", "yellow")

    cnn_stage = "極度恐慌" if cnn_lvl == "green" else ("恐慌觀察" if cnn_lvl == "yellow" else "中性貪婪")
    vix_stage = "恐慌噴出" if vix_lvl == "green" else ("波動升溫" if vix_lvl == "yellow" else "市場平靜")
    aaii_stage = "散戶投降" if aaii_lvl == "green" else ("散戶偏空" if aaii_lvl == "yellow" else "偏多中性")
    return cnn_stage, vix_stage, aaii_stage


def build_brief_scripts(payload):
    """回傳 (主講稿, 專業快速財經警語)"""
    g_cnt = payload["lights"]["green_count"]
    cnn_val = payload["cnn"]["score"]
    vix_val = payload["vix"]["vix"]
    aaii_val = payload["aaii"]["bearish"]
    win_126 = payload["win_rates"]["126D"]["final_win_rate"]
    sp_avg = payload["win_rates"]["126D"]["sp_avg_ret"]
    sp_dd = payload["sp500"]["drawdown_pct"]

    cnn_stage, vix_stage, aaii_stage = get_indicator_stage_labels(payload)

    if g_cnt >= 3:
        action_line = "三盞逆向綠燈已經全面亮起，歷史上屬於中長線均值回歸的高勝率區間，適合依紀律分批布局。"
    elif g_cnt == 2:
        action_line = "目前已經亮起兩盞綠燈，恐慌正在累積但尚未全面投降，建議分批試單，不急著一次重壓。"
    elif g_cnt == 1:
        action_line = "目前只有單燈初亮，局部情緒開始緊繃，先列入觀察清單、保留現金彈性即可。"
    else:
        action_line = "目前三盞燈都還沒亮起，市場情緒相對冷靜，維持原本節奏，不追高也不急著猜底。"

    main_script = (
        f"這裡是等燈燈美股逆向雷達，今天，你的燈亮了嗎？"
        f"新聞在賣驚嚇，數據在算機率，別猜了，等燈燈。"
        f"最新掃描結果，三大情緒指標共亮起 {g_cnt} 盞綠燈。"
        f"CNN 恐慌與貪婪指數 {cnn_val}，處於 {cnn_stage} 階段；"
        f"VIX 波動率 {vix_val}，屬於 {vix_stage} 階段；"
        f"AAII 散戶看空比例 {aaii_val}%，來到 {aaii_stage} 階段。"
        f"標普五百指數目前距離歷史前高回檔 {abs(sp_dd):.1f}%。"
        f"以六個月持有週期來看，歷史相似條件上漲勝率 {win_126}%，平均報酬 {sp_avg:+.1f}%。"
        f"{action_line}"
        f"我們不帶風向，我們分享趨勢；認同就分享，讓更多人站在你這邊。"
        f"記下網址，每天搶先收到最新資訊。今天燈號就到這裡，登登燈，我們下次亮燈見。"
    )

    disclaimer_script = (
        "本節目內容僅供行為財務學與歷史數據研究參考，不構成任何投資買賣建議，投資人應獨立判斷並自負風險。"
    )
    return main_script, disclaimer_script


def generate_daily_brief_audio(payload):
    """合成『登、登、登』三連音 ＋ 主講稿（正常語速）＋ 警語（快速財經節奏）MP3"""
    try:
        import edge_tts

        main_script, disclaimer_script = build_brief_scripts(payload)

        with tempfile.TemporaryDirectory() as tmpdir:
            chime_wav = os.path.join(tmpdir, "chime.wav")
            main_mp3 = os.path.join(tmpdir, "main.mp3")
            disc_mp3 = os.path.join(tmpdir, "disclaimer.mp3")
            build_dengdengdeng_chime_wav(chime_wav)

            async def _run_tts():
                comm_main = edge_tts.Communicate(main_script, voice="zh-TW-HsiaoChenNeural", rate="+4%")
                await comm_main.save(main_mp3)
                comm_disc = edge_tts.Communicate(disclaimer_script, voice="zh-TW-HsiaoChenNeural", rate="+28%")
                await comm_disc.save(disc_mp3)

            asyncio.run(_run_tts())

            if not os.path.exists(main_mp3) or os.path.getsize(main_mp3) == 0:
                raise RuntimeError("edge_tts produced empty main.mp3")

            ffmpeg_bin = shutil.which("ffmpeg")
            merged_ok = False
            if ffmpeg_bin:
                cmd = [
                    ffmpeg_bin,
                    "-y",
                    "-i", chime_wav,
                    "-i", main_mp3,
                    "-i", disc_mp3,
                    "-filter_complex",
                    "[0:a]aresample=24000,aformat=channel_layouts=mono[a0];[1:a]aresample=24000,aformat=channel_layouts=mono[a1];[2:a]aresample=24000,aformat=channel_layouts=mono[a2];[a0][a1][a2]concat=n=3:v=0:a=1[out]",
                    "-map", "[out]",
                    "-codec:a", "libmp3lame",
                    "-qscale:a", "4",
                    AUDIO_PATH,
                ]
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                merged_ok = (res.returncode == 0 and os.path.exists(AUDIO_PATH) and os.path.getsize(AUDIO_PATH) > 1000)

            if not merged_ok:
                shutil.copyfile(main_mp3, AUDIO_PATH)

        print(f"[INFO] Generated daily brief audio at {AUDIO_PATH}")
    except Exception as e:
        print(f"[WARN] generate_daily_brief_audio skipped: {e}")


def _send_gmail_message(gmail_user, gmail_pass, recipient, subject, body):
    msg = MIMEMultipart()
    msg["From"] = gmail_user
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
        server.login(gmail_user, gmail_pass)
        server.sendmail(gmail_user, [recipient], msg.as_string())


def _build_digest_body(payload):
    w126 = payload["win_rates"]["126D"]
    w252 = payload["win_rates"]["252D"]
    lights = payload["lights"]
    level_icon = {"green": "🟢綠燈", "yellow": "🟡黃燈", "red": "🔴紅燈"}
    cnn_lbl = level_icon.get(lights["cnn_level"], lights["cnn_level"])
    vix_lbl = level_icon.get(lights["vix_level"], lights["vix_level"])
    aaii_lbl = level_icon.get(lights["aaii_level"], lights["aaii_level"])

    so = payload.get("second_order", {})
    sp_so = so.get("SP500", {})
    ndx_so = so.get("NDX", {})
    so_block = ""
    if sp_so or ndx_so:
        lines = ["\n【二階狀態摘要】"]
        if sp_so:
            lines.append(_format_second_order_line(sp_so))
        if ndx_so:
            lines.append(_format_second_order_line(ndx_so))
        so_block = "\n".join(lines) + "\n"

    return (
        f"更新時間：{payload['updated_at']}\n"
        f"逆向綠燈數：{lights['green_count']} / 3（CNN:{cnn_lbl}｜VIX:{vix_lbl}｜AAII:{aaii_lbl}）\n"
        f"----------------------------------------\n"
        f"1. CNN Fear & Greed：{payload['cnn']['score']} ({payload['cnn']['rating']}) [{cnn_lbl}]\n"
        f"2. CBOE VIX：{payload['vix']['vix']}（前日 {payload['vix']['vix_prev']}）[{vix_lbl}]\n"
        f"3. AAII 散戶看空：{payload['aaii']['bearish']}%（{payload['aaii']['date']}）[{aaii_lbl}]\n"
        f"4. S&P 500：{payload['sp500']['close']}（距前高回檔 {payload['sp500']['drawdown_pct']}%）\n"
        f"5. 6 個月（126 日）綜合勝率：{w126['final_win_rate']}%（S&P 平均 {w126['sp_avg_ret']:+.2f}%）\n"
        f"6. 1 年（252 日）綜合勝率：{w252['final_win_rate']}%（S&P 平均 {w252['sp_avg_ret']:+.2f}%）\n"
        f"{so_block}"
        f"----------------------------------------\n"
        f"儀表板與戰情圖卡：https://tinyurl.com/4scx4u6y\n"
    )


def send_notifications(payload):
    gmail_user = os.environ.get("GMAIL_USER", "").strip()
    gmail_pass = os.environ.get("GMAIL_APP_PASSWORD", "").strip()
    recipient = (
        os.environ.get("RECEIVER_EMAIL", "").strip()
        or os.environ.get("ALERT_RECIPIENT", "").strip()
        or gmail_user
    )

    if not gmail_user or not gmail_pass or not recipient:
        print("[INFO] Email credentials/recipient not set; skip email notifications.")
        return

    green_count = int(payload.get("lights", {}).get("green_count", 0))
    win_126 = payload["win_rates"]["126D"]["final_win_rate"]
    base_body = _build_digest_body(payload)

    daily_subject = f"📊【等燈燈每日戰情快報】{green_count}/3 燈｜6M 勝率 {win_126}%"
    try:
        _send_gmail_message(gmail_user, gmail_pass, recipient, daily_subject, base_body)
        print("[INFO] Daily brief email sent.")
    except Exception as e:
        print(f"[WARN] Failed to send daily brief email: {e}")

    so = payload.get("second_order", {})
    sp_so = so.get("SP500", {})
    ndx_so = so.get("NDX", {})
    triggered_so = [item for item in (sp_so, ndx_so) if item and item.get("is_alert")]

    if green_count >= 2 or triggered_so:
        reasons = []
        if green_count >= 2:
            reasons.append(f"一階 {green_count}/3 綠燈")
        for item in triggered_so:
            reasons.append(f"{item.get('asset')} {item.get('label')}")
        reason_str = " ＋ ".join(reasons)

        alert_subject = f"🚨🚨【等燈燈高戒備警報】{reason_str}｜6M 勝率 {win_126}%"
        alert_body = (
            f"⚠️ 觸發提醒原因：{reason_str}\n"
            "請打開儀表板檢視盤面結構、二次恐慌／止跌狀態與分批節奏！\n"
            "========================================\n\n"
            + base_body
        )
        try:
            _send_gmail_message(gmail_user, gmail_pass, recipient, alert_subject, alert_body)
            print("[INFO] High-alert email sent.")
        except Exception as e:
            print(f"[WARN] Failed to send high-alert email: {e}")


def main():
    os.makedirs(DATA_DIR, exist_ok=True)

    local_vix = load_local_vix()
    local_cnn = load_local_cnn()
    local_aaii = load_local_aaii()

    cnn_res = fetch_cnn_fear_greed(local_cnn)
    aaii_latest, aaii_series = fetch_aaii_sentiment(local_aaii)

    vix_yf = download_close_series("^VIX", start_date="1990-01-01")
    vix_series = pd.concat([local_vix, vix_yf])
    vix_series = vix_series[~vix_series.index.duplicated(keep="last")].sort_index()

    sp_series = download_close_series("^GSPC", start_date="1990-01-01")
    ndx_series = download_close_series("^NDX", start_date="1990-01-01")

    master_idx = sp_series.index.union(vix_series.index).sort_values()
    df = pd.DataFrame(index=master_idx)
    df.index.name = "Date"
    df["SP500"] = sp_series.reindex(master_idx).ffill()
    df["NDX"] = ndx_series.reindex(master_idx).ffill()
    df["SP500_DD"] = ((df["SP500"] / df["SP500"].cummax()) - 1.0) * 100.0
    df["VIX"] = vix_series.reindex(master_idx)
    df["CNN_FG"] = cnn_res["series"].reindex(master_idx)

    if not aaii_series.empty:
        aaii_union = master_idx.union(aaii_series.index).sort_values()
        df["AAII_Bearish"] = aaii_series.reindex(aaii_union).ffill(limit=10).reindex(master_idx)
    else:
        df["AAII_Bearish"] = np.nan

    df_export = df.reset_index()
    df_export["Date"] = df_export["Date"].dt.strftime("%Y-%m-%d")
    for col in ["SP500", "NDX", "SP500_DD", "VIX", "CNN_FG", "AAII_Bearish"]:
        df_export[col] = pd.to_numeric(df_export[col], errors="coerce").round(2)
    df_export.to_csv(CSV_PATH, index=False)

    vix_valid = vix_series.dropna()
    vix_now = round(float(vix_valid.iloc[-1]), 2) if not vix_valid.empty else 20.0
    vix_prev = round(float(vix_valid.iloc[-2]), 2) if len(vix_valid) >= 2 else vix_now

    cnn_now = cnn_res["score"]
    aaii_bear_now = aaii_latest["bearish"]

    cnn_level = "green" if cnn_now <= 25 else ("yellow" if cnn_now <= 45 else "red")
    vix_level = "green" if vix_now >= 30 else ("yellow" if vix_now >= 20 else "red")
    aaii_level = "green" if aaii_bear_now >= 50 else ("yellow" if aaii_bear_now >= 40 else "red")
    green_count = sum(1 for lvl in [cnn_level, vix_level, aaii_level] if lvl == "green")

    win_rates = compute_empirical_win_rates(df, cnn_now, vix_now, aaii_bear_now)
    so_sp = compute_second_order_summary(df, "SP500", "S&P 500 (SP500)")
    so_ndx = compute_second_order_summary(df, "NDX", "NASDAQ-100 (NDX)")

    sp_valid = df["SP500"].dropna()
    dd_valid = df["SP500_DD"].dropna()
    sp_now = round(float(sp_valid.iloc[-1]), 2) if not sp_valid.empty else 0.0
    dd_now = round(float(dd_valid.iloc[-1]), 2) if not dd_valid.empty else 0.0

    tz_tw = datetime.timezone(datetime.timedelta(hours=8))
    updated_str = datetime.datetime.now(tz_tw).strftime("%Y-%m-%d %H:%M UTC+8")

    payload = {
        "updated_at": updated_str,
        "alert_threshold": 90.0,
        "sp500": {
            "close": sp_now,
            "drawdown_pct": dd_now,
        },
        "cnn": {
            "score": cnn_now,
            "rating": cnn_res["rating"],
            "prev_close": cnn_res["prev_close"],
        },
        "vix": {
            "vix": vix_now,
            "vix_prev": vix_prev,
        },
        "aaii": aaii_latest,
        "lights": {
            "cnn_level": cnn_level,
            "vix_level": vix_level,
            "aaii_level": aaii_level,
            "green_count": green_count,
        },
        "win_rates": win_rates,
        "second_order": {
            "SP500": so_sp,
            "NDX": so_ndx,
        },
    }

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    generate_daily_brief_audio(payload)
    send_notifications(payload)
    print("[SUCCESS] Sentiment data, backtest CSV & daily brief audio updated.")


if __name__ == "__main__":
    main()
