import asyncio
import datetime
import io
import json
import math
import os
import random
import shutil
import struct
import subprocess
import tempfile
import urllib.parse
import wave
import altair as alt
import numpy as np
import pandas as pd
import qrcode
import requests as req_lib
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(
    page_title="Behavioral Sentiment & Win-Rate Radar",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

JSON_PATH = os.path.join("data", "sentiment_data.json")
CSV_PATH = os.path.join("data", "history_backtest.csv")
COUNTER_PATH = os.path.join("data", "visitor_count.txt")
AUDIO_PATH = os.path.join("data", "daily_brief.mp3")

GITHUB_REPO_URL = "https://github.com/pjcoderz/us-fear-greed-radar"
CONTACT_FORM_URL = "https://forms.gle/cPhF8jTsEaycnrGdA"
APP_BRIEF_URL = "https://tinyurl.com/4scx4u6y"

GOOGLE_FORM_ACTION_URL = "https://docs.google.com/forms/d/e/1FAIpQLSdxa5tF6jrC5MfpoTq1hfWZsL7QlbocaH904YZuCBjlY8R8Kw/formResponse"
ENTRY_DATA_UPDATED_AT = "entry.1667262174"
ENTRY_SUBMITTED_AT_TW = "entry.362756493"
ENTRY_UI_LANG = "entry.509349001"
ENTRY_CNN_SCORE = "entry.1732884419"
ENTRY_CNN_LEVEL = "entry.2041025852"
ENTRY_VIX_VAL = "entry.1817425156"
ENTRY_VIX_LEVEL = "entry.129011597"
ENTRY_AAII_BEARISH = "entry.144200608"
ENTRY_AAII_LEVEL = "entry.1683267038"
ENTRY_GREEN_LIGHTS_COUNT = "entry.1942575859"
ENTRY_SP500_DRAWDOWN_PCT = "entry.144207227"
ENTRY_WIN_RATE_126D = "entry.236479312"
ENTRY_EMOTION_5PT = "entry.531612080"
ENTRY_ACTION_5PT = "entry.93261106"

SECOND_ORDER_FORM_ACTION_URL = ""
SECOND_ORDER_ENTRY_SUBMITTED_AT_TW = ""
SECOND_ORDER_ENTRY_DATA_UPDATED_AT = ""
SECOND_ORDER_ENTRY_UI_LANG = ""
SECOND_ORDER_ENTRY_VIEWED_CONTEXT = ""
SECOND_ORDER_ENTRY_EMOTION_5PT = ""
SECOND_ORDER_ENTRY_ACTION_5PT = ""

CUTE_ANIMALS = [
    ("🦫", "水豚", "Capybara", "カピバラ"),
    ("🦊", "小狐狸", "Little Fox", "キツネ"),
    ("🦉", "貓頭鷹", "Owl", "フクロウ"),
    ("🦔", "小刺蝟", "Hedgehog", "ハリネズミ"),
    ("🐢", "小海龜", "Sea Turtle", "ウミガメ"),
    ("🐧", "小企鵝", "Penguin", "ペンギン"),
]

SO_WINDOW_OPTIONS = [
    ("1M", 21, "近 1 個月", "只看最近約 21 個交易日，抓剛發生的超短線急殺波段"),
    ("6M", 126, "近 6 個月", "看半年內的波段格局（預設基準）"),
    ("1Y", 252, "近 1 年", "看一整年的中期循環格局"),
    ("3Y", 756, "近 3 年", "放大到三年多空循環看大波段"),
    ("5Y", 1260, "近 5 年", "涵蓋完整景氣週期的大格局視角"),
    ("ALL", None, "全部歷史", "攤開所有歷史資料檢視最長週期背景"),
]

SO_GAP_OPTIONS = [
    (5, "5 個交易日（1 週）", "自第一波恐慌高點（搶進日）隔天起算，最晚 1 週內（週選擇權節奏）再出現恐慌回測都算同一輪"),
    (21, "21 個交易日（1 個月）", "自第一波恐慌高點（搶進日）隔天起算，1 個月內（月選擇權到期窗口）再出現恐慌高點都算同一輪"),
    (42, "42 個交易日（2 個月）", "自第一波恐慌高點（搶進日）隔天起算，最長容許 2 個月內（主力避險賣權存續上限）的二次探底（預設基準）"),
    (63, "63 個交易日（1 季）", "自第一波恐慌高點（搶進日）隔天起算，放寬到 1 季內（季選擇權結算循環），超過一季就切斷不算"),
]

SO_HOLD_OPTIONS = [
    (21, "1 個月（21 交易日）", "任一二階燈號亮起進場後，往後抱滿 1 個月看短期修復"),
    (63, "3 個月（63 交易日）", "任一二階燈號亮起進場後，往後抱滿 1 季看波段修復"),
    (126, "6 個月（126 交易日）", "任一二階燈號亮起進場後，往後抱滿半年看中期波段（預設基準）"),
    (252, "1 年（252 交易日）", "任一二階燈號亮起進場後，往後抱滿 1 年看長期均值回歸"),
]

I18N = {
    "zh-TW": {
        "lang_name": "繁體中文",
        "app_title": "📡 行為財務學應用：美股恐慌指標與實證勝率雷達",
        "app_subtitle": "整合 CNN Fear & Greed、CBOE VIX 與 AAII 散戶情緒調查之逆向投資量化實證系統",
        "settings_header": "⚙️ 系統設定 (Settings)",
        "theme_label": "🎨 背景色系",
        "themes": ["護眼米白", "極簡純白", "深邃暗黑"],
        "font_label": "🔠 全站字體大小 (px)",
        "sidebar_note": "本系統將行為財務學中「投資人情緒與報酬反轉」之實證研究轉化為自動化監控工具。",
        "contact_header": "📬 專案與學術說明",
        "github_btn": "💻 GitHub 專案原始碼",
        "contact_btn": "✉️ 聯絡作者（回饋表單）",
        "contact_desc": "本系統僅供行為財務學與投資情緒研究探討（開發者：pjcoderz）。",
        "meta_line": "資料更新：{updated} ｜ 累積瀏覽人次：{visitors:,} ｜ 寄信警報門檻：≥ {threshold}%",
        "tab_dashboard": "📊 即時指標與勝率儀表板",
        "tab_second": "🧠 恐慌指數二階思考",
        "tab_brief": "⚡ 點這裡直接看結論",
        "tab_academic": "📚 學術理論基礎與參考文獻",
        "horizon_prompt": "選擇實證回測持有週期：",
        "horizons": {
            "126D": "6 個月 (126 交易日) — 中期波段基準",
            "252D": "1 年 (252 交易日) — 長期均值回歸",
            "63D": "3 個月 (63 交易日) — 季度反彈觀察",
            "21D": "1 個月 (21 交易日) — 短期情緒超賣",
        },
        "alert_triggered": "🚨 已達 90% 以上高勝率寄信門檻！",
        "alert_waiting": "⏳ 恐慌累積中，尚未達 90% 寄信門檻",
        "win_banner_title": "🎯 {horizon} 歷史實證上漲勝率：{status}",
        "green_lights_count": "逆向買點綠燈數：{count} / 3 燈",
        "sample_stats": "歷史相似條件樣本：<b>{samples} 個交易日</b> ｜ S&P 500 平均報酬：<b>{sp:+.2f}%</b> ｜ NASDAQ-100 平均報酬：<b>{ndx:+.2f}%</b>",
        "section_cards": "🚦 三大市場情緒指標即時燈號",
        "card1_title": "1. CNN 恐慌與貪婪指數",
        "card1_sub": "原始評級：{rating}（前日 {prev}）<br>單指標歷史勝率：<b>{win}%</b>",
        "card1_ext": "極端值：最低 {min_v:.1f} / 最大 {max_v:.1f}（目前恐慌百分位 {pct:.0f}%）",
        "card2_title": "2. CBOE VIX 波動率恐慌指數",
        "card2_sub": "前日收盤：{prev}（門檻 ≥ 30 亮綠燈）<br>單指標歷史勝率：<b>{win}%</b>",
        "card2_ext": "極端值：最低 {min_v:.2f} / 最大 {max_v:.2f}（目前恐慌百分位 {pct:.0f}%）",
        "card3_title": "3. AAII 散戶看空比例 ({date})",
        "card3_sub": "看多 {bull}% / 中立 {neut}%（多空差 {spread}%）<br>散戶極端看空加權：<b>+{bonus}%</b>",
        "card3_ext": "極端值：最低 {min_v:.1f}% / 最大 {max_v:.1f}%（目前看空百分位 {pct:.0f}%）",
        "bearish_unit": "看空",
        "lights": {
            "cnn": {"green": "🟢 極度恐慌 (買點亮燈)", "yellow": "🟡 恐慌觀察", "red": "🔴 中性/貪婪"},
            "vix": {"green": "🟢 恐慌噴出 (買點亮燈)", "yellow": "🟡 波動升溫", "red": "🔴 市場平靜"},
            "aaii": {"green": "🟢 散戶投降 (買點亮燈)", "yellow": "🟡 散戶偏空", "red": "🔴 散戶偏多/中性"},
        },
        "section_table": "📈 多週期實證回測勝率與報酬對照表",
        "tbl_cols": ["持有週期", "綜合勝率", "達 90% 警報", "CNN 勝率", "VIX 勝率", "AAII 加權", "S&P 500 平均報酬", "NASDAQ-100 平均報酬", "歷史樣本數"],
        "yes": "✅ 是",
        "days_unit": " 天",
        "chart_header": "📈 歷史恐慌趨勢與門檻雷達圖",
        "chart_modes": ["日線：CNN 恐慌度 & VIX（每日）", "週線：CNN 恐慌度 & VIX & AAII 看空（每週三指標同框）"],
        "range_opts": ["3M", "6M", "1Y", "3Y", "5Y", "2011+", "ALL"],
        "range_labels": {
            "1M": "近 1 個月",
            "3M": "近 3 個月",
            "6M": "近 6 個月",
            "1Y": "近 1 年",
            "3Y": "近 3 年",
            "5Y": "近 5 年",
            "2011+": "2011 年至今",
            "ALL": "全部歷史",
        },
        "show_caption_toggle": "顯示圖說解讀",
        "chart_caption": (
            "同向門檻解讀：三條線皆為「越高＝越恐慌」，紅色虛線（100%）為逆向買點綠燈門檻"
            "（CNN_Fear ≥ 75 即原 CNN ≤ 25；VIX ≥ 30；AAII_Bearish ≥ 50%）。指標尚未發展或缺漏期間直接留白；"
            "滑鼠移過或手指點選任一日期，十字準星 Tooltip 會同步顯示該日「該指數距前高回檔比例」。"
        ),
        "bench_expander": "📉 點開平行大盤價格走勢對照（同日十字準星連動，與上方時間區間同步）",
        "bench_opts": ["S&P 500 (^GSPC)", "NASDAQ-100 (^NDX)"],
        "bench_caption": (
            "平行對照解讀：上方三條線皆為「越高＝越恐慌」，紅色虛線（100%）為逆向買點綠燈門檻"
            "（CNN_Fear ≥ 75 即原 CNN ≤ 25；VIX ≥ 30；AAII_Bearish ≥ 50%），缺漏期間直接留白。"
            "下方大盤走勢為純背景基準參考圖層（不參與情緒燈號運算），Y 軸已依選定區間高低點縮放（保留真實點位）以凸顯波段轉折；"
            "實心點大小代表當日亮燈數（1/2/3 燈），外圈標示區間最高點（深綠圈）與最低點（橘紅圈）；"
            "滑鼠移過或點選可看上下同日垂直準星與懸浮視窗（含該指數距前高回檔比例與 🟢 達標指標）。"
        ),
        "bench_pending": "⏳ 平行指數收盤序列將於下一次 GitHub Actions 更新後顯示。",
        "so_title": "🧠 恐慌指數二階思考：雙燈以上且價格弱勢定第一波（搶進日錨點），隔天起算追蹤二次探底與止跌",
        "so_subtitle": "第一波須同時滿足「兩燈以上全亮」且「指數下跌或處於近 10 日相對低點」，並以恐慌最高峰／搶進日（Day 0）為錨點；隔天（Day 1）起至距離上限內，若燈數先降溫（< 2 燈）後再度增加、且當天指數下跌，即觸發第二波驗算（破第一波低點＝二次恐慌探底、防三度下跌；守住＝二次止跌）。",
        "so_contrast_banner": (
            "💡 **兩頁對做提示｜你相信第幾層思考？**\n\n"
            "本頁的 **🔴 第一波恐慌**，往往正對應上一頁的 **🟢 逆向買點綠燈**——兩個指標看同一組市場變化，"
            "但解讀完全相反：一階在恐慌時找逆向買點，二階則把大家搶進的**第一波恐慌高點（Day 0）**當成心理與選擇權錨點，從隔天起觀察是否出現**降溫後綠燈再起＋價格同步下跌**的第二波考驗（破第一波低點＝二次恐慌探底並防範三度下跌；守住不破底＝二次止跌）。"
        ),
        "so_index_prompt": "選擇檢視標的（沿用既有資料）：",
        "so_index_opts": {"SP500": "S&P 500 (SP500)", "NDX": "NASDAQ-100 (NDX)"},
        "so_hist_header": "📊 二階燈號區間統計（{range_lbl}｜{horizon} 正報酬比例與平均報酬）",
        "so_log_header": "🕒 最近 10 筆非休眠燈號觸發紀錄（{range_lbl} 區間內）",
        "so_snap_expander": "🔍 檢視目前將隨匿名投票記錄的「已檢視資料快照」",
        "brief_title": "🚦 等燈燈｜美股逆向情緒雷達快報",
        "brief_audio_badge": "🎧 60 秒語音戰情室 · 點擊 ▶ 立即收聽",
        "brief_audio_title": "🎙️ 60 秒語音戰情室｜今天美股燈亮了嗎？",
        "brief_audio_sub": "懶得看長文？直接按 ▶ 收聽今日恐慌三指標 白話解讀六個月勝率。",
        "brief_audio_lead": "今日燈號：{g_cnt} / 3 綠燈 ｜ 6 個月歷史勝率：{win_126:.1f}%",
        "brief_audio_pending": "⏳ 語音檔將於下一次 GitHub Actions 更新時自動產生，下方先為您呈現今日 1 分鐘語音播報內容：",
        "brief_download_btn": "⬇️ 一鍵下載戰情圖卡 (PNG)",
        "brief_copy_btn": "📋 複製文案與連結",
        "brief_copy_title": "📄 完整可編輯分享文案",
        "no_data": "⚠️ 尚未產生資料檔，請先至 GitHub Actions 手動執行一次 Update Fear & Greed Data。",
        "academic_md": (
            "### 一、研究背景與設計理念\n\n"
            "行為財務學實證研究指出，投資人在極度悲觀時容易產生過度反應，使價格偏離基本面並在後續數月至一年出現均值回歸與正報酬溢酬。"
            "本系統整合隱含波動率（CBOE VIX）、散戶調查情緒（AAII）與複合市場情緒（CNN Fear & Greed）進行實證回測。\n\n"
            "### 二、核心學術參考文獻\n\n"
            "#### 2-1 恐慌指數相關文獻\n\n"
            "- **Whaley, R. E. (2000).** The investor fear gauge. *The Journal of Portfolio Management*, *26*(3), 12–17. https://doi.org/10.3905/jpm.2000.319728\n"
            "- **Simon, D. P., & Wiggins, R. A. (2001).** S&P futures returns and contrary sentiment indicators. *Journal of Futures Markets*, *21*(5), 447–462. https://doi.org/10.1002/fut.1602\n"
            "- **Fisher, K. L., & Statman, M. (2000).** Investor sentiment and stock returns. *Financial Analysts Journal*, *56*(2), 16–23. https://doi.org/10.2469/faj.v56.n2.2340\n"
            "- **Baker, M., & Wurgler, J. (2006).** Investor sentiment and the cross-section of stock returns. *The Journal of Finance*, *61*(4), 1645–1680. https://doi.org/10.1111/j.1540-6261.2006.00885.x\n"
            "- **Da, Z., Engelberg, J., & Gao, P. (2015).** The sum of all FEARS: Investor sentiment and asset prices. *The Review of Financial Studies*, *28*(1), 1–32. https://doi.org/10.1093/rfs/hhu072\n\n"
            "#### 2-2 恐慌指數二階思考與選擇權避險期限文獻\n\n"
            "- **Bollen, N. P. B., & Whaley, R. E. (2004).** Does net buying pressure affect the shape of implied volatility functions? *The Journal of Finance*, *59*(2), 711–753.\n"
            "- **Ni, S. X., Pearson, N. D., & Poteshman, A. M. (2005).** Stock price clustering on option expiration dates. *Journal of Financial Economics*, *78*(1), 49–87.\n"
            "- **Mixon, S. (2007).** The implied volatility term structure of stock index options. *Journal of Empirical Finance*, *14*(3), 333–354.\n"
            "- **Gârleanu, N., Pedersen, L. H., & Poteshman, A. M. (2009).** Demand-based option pricing. *The Review of Financial Studies*, *22*(10), 4259–4299.\n"
            "- **Baltussen, G., Da, Z., Lammers, S., & Martens, M. (2021).** Hedging demand and market intraday momentum. *Journal of Financial Economics*, *142*(1), 377–403.\n"
            "- **Marks, H. (2011).** *The most important thing: Uncommon sense for the thoughtful investor*. Columbia University Press.\n"
            "- **Soros, G. (1987).** *The alchemy of finance: Reading the mind of the market*. Wiley.\n"
            "- **Keynes, J. M. (1936).** *The general theory of employment, interest and money*. Macmillan.\n"
            "- **Hirshleifer, D., & Teoh, S. H. (2003).** Herd behaviour and cascading in capital markets: A review and synthesis. *European Financial Management*, *9*(1), 25–66. https://doi.org/10.1111/1468-036x.00207\n"
            "- **Kahneman, D., & Tversky, A. (1979).** Prospect theory: An analysis of decision under risk. *Econometrica*, *47*(2), 263–292. https://doi.org/10.2307/1914185\n"
            "- **Lo, A. W. (2004).** The adaptive markets hypothesis: Market efficiency from an evolutionary perspective. *The Journal of Portfolio Management*, *30*(5), 15–29. https://doi.org/10.3905/jpm.2004.442611\n"
            "- **Hamilton, J. D. (1989).** A new approach to the economic analysis of nonstationary time series and the business cycle. *Econometrica*, *57*(2), 357–384. https://doi.org/10.1912559\n"
            "- **Whaley, R. E. (2009).** Understanding the VIX. *The Journal of Portfolio Management*, *35*(3), 98–105. https://doi.org/10.3905/JPM.2009.35.3.098\n"
            "- **Jegadeesh, N., & Titman, S. (1993).** Returns to buying winners and selling losers: Implications for stock market efficiency. *The Journal of Finance*, *48*(1), 65–91. https://doi.org/10.1111/j.1540-6261.1993.tb04702.x\n"
            "- **Donchian, R. D. (1957).** High percentage trading. *Commodity Year Book*.\n\n"
            "### 三、研究限制聲明\n\n"
            "本系統為行為財務學實證模型之教育與研究應用，歷史條件機率不保證未來必然獲利，非投資建議。"
        ),
        "so_acad_section_title": "🧩 二階思考與波動率結構擴充：四大理論、假說與歷史案例",
        "so_acad_section_sub": "以下整理二階波動率與突破框架之核心文獻、可驗證假說（H1–H3）及歷史戰役案例（僅供行為財務學研究探討，非投資建議）。",
    },
    "en": {
        "lang_name": "English",
        "app_title": "📡 Behavioral Finance in Action: US Sentiment & Win-Rate Radar",
        "app_subtitle": "An Empirical Contrarian Dashboard Integrating CNN Fear & Greed, CBOE VIX, and AAII Sentiment Survey",
        "settings_header": "⚙️ Settings",
        "theme_label": "🎨 Color Theme",
        "themes": ["Warm Paper", "Clean White", "Deep Dark"],
        "font_label": "🔠 Base Font Size (px)",
        "sidebar_note": "Translates empirical Behavioral Finance research on investor sentiment and return reversals into an automated monitor.",
        "contact_header": "📬 Project & Academic Info",
        "github_btn": "💻 GitHub Repository",
        "contact_btn": "✉️ Contact Author (Feedback Form)",
        "contact_desc": "Academic and educational dashboard on behavioral sentiment and return reversals (Author: pjcoderz).",
        "meta_line": "Updated: {updated} ｜ Visitors: {visitors:,} ｜ Email Alert Threshold: ≥ {threshold}%",
        "tab_dashboard": "📊 Live Indicators & Win-Rate",
        "tab_second": "🧠 Second-Order Panic Thinking",
        "tab_brief": "⚡ Quick Conclusion",
        "tab_academic": "📚 Theoretical Background & References",
        "horizon_prompt": "Select Empirical Holding Horizon:",
        "horizons": {
            "126D": "6 Months (126 Trading Days) — Core Swing Benchmark",
            "252D": "1 Year (252 Trading Days) — Long-Term Mean Reversion",
            "63D": "3 Months (63 Trading Days) — Quarterly Rebound",
            "21D": "1 Month (21 Trading Days) — Short-Term Oversold",
        },
        "alert_triggered": "🚨 High Win-Rate Alert Triggered (≥ 90%)!",
        "alert_waiting": "⏳ Accumulating Fear — Below 90% Alert Threshold",
        "win_banner_title": "🎯 {horizon} Empirical Win Rate: {status}",
        "green_lights_count": "Contrarian Green Lights: {count} / 3",
        "sample_stats": "Historical Analogues: <b>{samples} trading days</b> ｜ S&P 500 Avg Return: <b>{sp:+.2f}%</b> ｜ NASDAQ-100 Avg Return: <b>{ndx:+.2f}%</b>",
        "section_cards": "🚦 Real-Time Market Sentiment Traffic Lights",
        "card1_title": "1. CNN Fear & Greed Index",
        "card1_sub": "Rating: {rating} (Prev {prev})<br>Single-Indicator Win Rate: <b>{win}%</b>",
        "card1_ext": "Range: Min {min_v:.1f} / Max {max_v:.1f} (Current Fear Percentile {pct:.0f}%)",
        "card2_title": "2. CBOE VIX Volatility Index",
        "card2_sub": "Prev Close: {prev} (Green Light ≥ 30)<br>Single-Indicator Win Rate: <b>{win}%</b>",
        "card2_ext": "Range: Min {min_v:.2f} / Max {max_v:.2f} (Current Fear Percentile {pct:.0f}%)",
        "card3_title": "3. AAII Bearish Sentiment ({date})",
        "card3_sub": "Bullish {bull}% / Neutral {neut}% (Spread {spread}%)<br>Extreme Bearish Bonus: <b>+{bonus}%</b>",
        "card3_ext": "Range: Min {min_v:.1f}% / Max {max_v:.1f}% (Current Bearish Percentile {pct:.0f}%)",
        "bearish_unit": "Bearish",
        "lights": {
            "cnn": {"green": "🟢 Extreme Fear (Buy Signal)", "yellow": "🟡 Fear Watch", "red": "🔴 Neutral / Greed"},
            "vix": {"green": "🟢 Volatility Spike (Buy Signal)", "yellow": "🟡 Elevated Vol", "red": "🔴 Calm Market"},
            "aaii": {"green": "🟢 Retail Capitulation (Buy Signal)", "yellow": "🟡 Retail Bearish", "red": "🔴 Bullish / Neutral"},
        },
        "section_table": "📈 Multi-Horizon Empirical Win Rates & Forward Returns",
        "tbl_cols": ["Horizon", "Composite Win Rate", "≥90% Alert", "CNN Win Rate", "VIX Win Rate", "AAII Bonus", "S&P 500 Avg Return", "NASDAQ-100 Avg Return", "Historical Samples"],
        "yes": "✅ Yes",
        "days_unit": " days",
        "chart_header": "📈 Historical Panic Trend & Threshold Radar",
        "chart_modes": ["Daily: CNN Fear & VIX (Every Trading Day)", "Weekly: CNN Fear & VIX & AAII Bearish (All 3 Together)"],
        "range_opts": ["3M", "6M", "1Y", "3Y", "5Y", "2011+", "ALL"],
        "range_labels": {
            "1M": "1M",
            "3M": "3M",
            "6M": "6M",
            "1Y": "1Y",
            "3Y": "3Y",
            "5Y": "5Y",
            "2011+": "2011+",
            "ALL": "ALL",
        },
        "show_caption_toggle": "Show Chart Caption",
        "chart_caption": (
            "Unified Threshold Interpretation: Higher = More Panic across all three lines. "
            "The red dashed line (100%) marks the contrarian green-light threshold (CNN_Fear ≥ 75, VIX ≥ 30, AAII_Bearish ≥ 50%). "
            "Missing historical periods are left blank; hover or tap any date to inspect index drawdown from prior peak."
        ),
        "bench_expander": "📉 Expand Parallel Equity Benchmark (Synced Crosshair, Same Time Range)",
        "bench_opts": ["S&P 500 (^GSPC)", "NASDAQ-100 (^NDX)"],
        "bench_caption": (
            "Unified Threshold Interpretation: Higher = More Panic across all three lines; red dashed line (100%) marks the contrarian green-light threshold "
            "(CNN_Fear ≥ 75, VIX ≥ 30, AAII_Bearish ≥ 50%). Bottom chart is a pure background reference (not used in signal calculation) with Y-axis scaled to window min/max (non-zero). "
            "Dot size reflects active green lights (1/2/3); outer rings mark window high (green ring) and low (orange-red ring). "
            "Hover/tap for synced vertical crosshair and tooltip (including index drawdown from prior peak and 🟢 triggered thresholds)."
        ),
        "bench_pending": "⏳ Parallel index series will appear after the next GitHub Actions update.",
        "so_title": "🧠 Second-Order Panic Thinking: ≥2 Lights + Price Weakness Anchors Wave 1 (Day 0), Tracking Retest From Day 1",
        "so_subtitle": "Wave 1 requires ≥2 green lights alongside a price drop or 10-day relative low, anchored at the Wave 1 panic peak (Day 0). From Day 1 up to the horizon cap, if lights cool (<2) and then rise again on a down day, Wave 2 triggers (break Wave 1 low = Secondary Capitulation; hold = Secondary Stabilization).",
        "so_contrast_banner": (
            "💡 **Two-Tab Contrarian Contrast｜Which Order of Thinking Do You Trust?**\n\n"
            "**🔴 Wave 1 Panic** here often coincides with **🟢 Contrarian Buy Lights** on Tab 1—same market data, opposite lens: "
            "First-order buys extreme fear immediately; second-order anchors on the **Wave 1 panic peak / dip-buying day (Day 0)** and watches from Day 1 whether cooling lights re-ignite on a down day (break Wave 1 low = Secondary Panic Capitulation; hold = Secondary Stabilization)."
        ),
        "so_index_prompt": "Select Benchmark Index (Existing Data):",
        "so_index_opts": {"SP500": "S&P 500 (SP500)", "NDX": "NASDAQ-100 (NDX)"},
        "so_hist_header": "📊 Second-Order Light Stats ({range_lbl}｜{horizon} Positive Return Rate & Avg Return)",
        "so_log_header": "🕒 Last 10 Active Second-Order Triggers (Within {range_lbl})",
        "so_snap_expander": "🔍 Inspect Viewed Data Snapshot Attached to Anonymous Vote",
        "brief_title": "🚦 Deng-Deng Radar｜US Contrarian Sentiment Brief",
        "brief_audio_badge": "🎧 60-Sec Audio Briefing · Press ▶ to Listen",
        "brief_audio_title": "🎙️ 60-Sec Audio Briefing｜Are the US Contrarian Lights On Today?",
        "brief_audio_sub": "Skip the long text — press ▶ for a plain-language breakdown of today's 3 panic gauges and 6-month win rate.",
        "brief_audio_lead": "Today's Lights: {g_cnt} / 3 Green ｜ 6-Month Historical Win Rate: {win_126:.1f}%",
        "brief_audio_pending": "⏳ Audio file will be generated on the next GitHub Actions run. Here is today's 1-minute script:",
        "brief_download_btn": "⬇️ Download Summary Card (PNG)",
        "brief_copy_btn": "📋 Copy Share Text & Link",
        "brief_copy_title": "📄 Editable Share Post",
        "no_data": "⚠️ Data files not generated yet. Please run 'Update Fear & Greed Data' in GitHub Actions once.",
        "academic_md": (
            "### 1. Research Background & Design Philosophy\n\n"
            "Empirical behavioral finance demonstrates that extreme investor pessimism induces overreaction, pushing asset prices below fundamental value and generating positive mean-reversion premia over subsequent 1-to-12-month horizons. "
            "This dashboard synthesizes implied volatility (CBOE VIX), retail survey sentiment (AAII), and composite market sentiment (CNN Fear & Greed).\n\n"
            "### 2. Core Academic References\n\n"
            "#### 2-1 Investor Sentiment & Fear Gauge Literature\n\n"
            "- **Whaley, R. E. (2000).** The investor fear gauge. *The Journal of Portfolio Management*, *26*(3), 12–17. https://doi.org/10.3905/jpm.2000.319728\n"
            "- **Simon, D. P., & Wiggins, R. A. (2001).** S&P futures returns and contrary sentiment indicators. *Journal of Futures Markets*, *21*(5), 447–462. https://doi.org/10.1002/fut.1602\n"
            "- **Fisher, K. L., & Statman, M. (2000).** Investor sentiment and stock returns. *Financial Analysts Journal*, *56*(2), 16–23. https://doi.org/10.2469/faj.v56.n2.2340\n"
            "- **Baker, M., & Wurgler, J. (2006).** Investor sentiment and the cross-section of stock returns. *The Journal of Finance*, *61*(4), 1645–1680. https://doi.org/10.1111/j.1540-6261.2006.00885.x\n"
            "- **Da, Z., Engelberg, J., & Gao, P. (2015).** The sum of all FEARS: Investor sentiment and asset prices. *The Review of Financial Studies*, *28*(1), 1–32. https://doi.org/10.1093/rfs/hhu072\n\n"
            "#### 2-2 Second-Order Volatility & Option Hedging Horizon Literature\n\n"
            "- **Bollen, N. P. B., & Whaley, R. E. (2004).** Does net buying pressure affect the shape of implied volatility functions? *The Journal of Finance*, *59*(2), 711–753.\n"
            "- **Ni, S. X., Pearson, N. D., & Poteshman, A. M. (2005).** Stock price clustering on option expiration dates. *Journal of Financial Economics*, *78*(1), 49–87.\n"
            "- **Mixon, S. (2007).** The implied volatility term structure of stock index options. *Journal of Empirical Finance*, *14*(3), 333–354.\n"
            "- **Gârleanu, N., Pedersen, L. H., & Poteshman, A. M. (2009).** Demand-based option pricing. *The Review of Financial Studies*, *22*(10), 4259–4299.\n"
            "- **Baltussen, G., Da, Z., Lammers, S., & Martens, M. (2021).** Hedging demand and market intraday momentum. *Journal of Financial Economics*, *142*(1), 377–403.\n"
            "- **Marks, H. (2011).** *The most important thing: Uncommon sense for the thoughtful investor*. Columbia University Press.\n"
            "- **Soros, G. (1987).** *The alchemy of finance: Reading the mind of the market*. Wiley.\n"
            "- **Keynes, J. M. (1936).** *The general theory of employment, interest and money*. Macmillan.\n"
            "- **Hirshleifer, D., & Teoh, S. H. (2003).** Herd behaviour and cascading in capital markets: A review and synthesis. *European Financial Management*, *9*(1), 25–66. https://doi.org/10.1111/1468-036x.00207\n"
            "- **Kahneman, D., & Tversky, A. (1979).** Prospect theory: An analysis of decision under risk. *Econometrica*, *47*(2), 263–292. https://doi.org/10.2307/1914185\n"
            "- **Lo, A. W. (2004).** The adaptive markets hypothesis: Market efficiency from an evolutionary perspective. *The Journal of Portfolio Management*, *30*(5), 15–29. https://doi.org/10.3905/jpm.2004.442611\n"
            "- **Hamilton, J. D. (1989).** A new approach to the economic analysis of nonstationary time series and the business cycle. *Econometrica*, *57*(2), 357–384. https://doi.org/10.1912559\n"
            "- **Whaley, R. E. (2009).** Understanding the VIX. *The Journal of Portfolio Management*, *35*(3), 98–105. https://doi.org/10.3905/JPM.2009.35.3.098\n"
            "- **Jegadeesh, N., & Titman, S. (1993).** Returns to buying winners and selling losers: Implications for stock market efficiency. *The Journal of Finance*, *48*(1), 65–91. https://doi.org/10.1111/j.1540-6261.1993.tb04702.x\n"
            "- **Donchian, R. D. (1957).** High percentage trading. *Commodity Year Book*.\n\n"
            "### 三、研究限制聲明\n\n"
            "本系統為行為財務學實證模型之教育與研究應用，歷史條件機率不保證未來必然獲利，非投資建議。"
        ),
        "so_acad_section_title": "🧩 二階思考與波動率結構擴充：四大理論、假說與歷史案例",
        "so_acad_section_sub": "以下整理二階波動率與突破框架之核心文獻、可驗證假說（H1–H3）及歷史戰役案例（僅供行為財務學研究探討，非投資建議）。",
    },
    "ja": {
        "lang_name": "日本語",
        "app_title": "📡 行動ファイナンス応用：米国株恐怖指数・実証勝率レーダー",
        "app_subtitle": "CNN Fear & Greed・CBOE VIX・AAII個人投資家センチメントを統合した逆張り定量実証システム",
        "settings_header": "⚙️ システム設定 (Settings)",
        "theme_label": "🎨 背景テーマ",
        "themes": ["目に優しいアイボリー", "ミニマルホワイト", "ディープダーク"],
        "font_label": "🔠 フォントサイズ (px)",
        "sidebar_note": "行動ファイナンスにおける「投資家心理とリターン反転」の実証研究を自動監視ツールへ実装しました。",
        "contact_header": "📬 プロジェクト・学術情報",
        "github_btn": "💻 GitHub ソースコード",
        "contact_btn": "✉️ 作者へ連絡（フィードバック）",
        "contact_desc": "行動ファイナンスおよび投資家心理の研究・教育目的のシステムです（開発者：pjcoderz）。",
        "meta_line": "データ更新：{updated} ｜ 累計閲覧数：{visitors:,} ｜ メール警報基準：≥ {threshold}%",
        "tab_dashboard": "📊 リアルタイム指標・勝率",
        "tab_second": "🧠 恐怖指数の二階思考",
        "tab_brief": "⚡ 結論をすぐ見る",
        "tab_academic": "📚 学術理論背景・参考文献",
        "horizon_prompt": "実証バックテスト保有期間を選択：",
        "horizons": {
            "126D": "6ヶ月 (126営業日) — 中期スイング基準",
            "252D": "1年 (252営業日) — 長期平均回帰",
            "63D": "3ヶ月 (63営業日) — 四半期リバウンド",
            "21D": "1ヶ月 (21営業日) — 短期売られ過ぎ",
        },
        "alert_triggered": "🚨 90%以上の高勝率メール警報基準に到達！",
        "alert_waiting": "⏳ 恐怖蓄積中（90%警報基準未満）",
        "win_banner_title": "🎯 {horizon} 歴史的実証勝率：{status}",
        "green_lights_count": "逆張り買い青信号数：{count} / 3 灯",
        "sample_stats": "過去の類似条件サンプル：<b>{samples} 営業日</b> ｜ S&P 500 平均リターン：<b>{sp:+.2f}%</b> ｜ NASDAQ-100 平均リターン：<b>{ndx:+.2f}%</b>",
        "section_cards": "🚦 三大市場センチメント指標シグナル",
        "card1_title": "1. CNN Fear & Greed 指数",
        "card1_sub": "評価：{rating}（前日 {prev}）<br>単一指標の歴史勝率：<b>{win}%</b>",
        "card1_ext": "極値：最小 {min_v:.1f} / 最大 {max_v:.1f}（現在恐怖パーセンタイル {pct:.0f}%）",
        "card2_title": "2. CBOE VIX ボラティリティ恐怖指数",
        "card2_sub": "前日終値：{prev}（基準 ≥ 30 で青信号）<br>単一指標の歴史勝率：<b>{win}%</b>",
        "card2_ext": "極値：最小 {min_v:.2f} / 最大 {max_v:.2f}（現在恐怖パーセンタイル {pct:.0f}%）",
        "card3_title": "3. AAII 個人投資家弱気比率 ({date})",
        "card3_sub": "強気 {bull}% / 中立 {neut}%（強弱差 {spread}%）<br>極端弱気ボーナス：<b>+{bonus}%</b>",
        "card3_ext": "極値：最小 {min_v:.1f}% / 最大 {max_v:.1f}%（現在弱気パーセンタイル {pct:.0f}%）",
        "bearish_unit": "弱気",
        "lights": {
            "cnn": {"green": "🟢 極度の恐怖 (買いシグナル)", "yellow": "🟡 恐怖警戒", "red": "🔴 中立/強欲"},
            "vix": {"green": "🟢 恐怖急騰 (買いシグナル)", "yellow": "🟡 変動上昇", "red": "🔴 市場安定"},
            "aaii": {"green": "🟢 個人総悲観 (買いシグナル)", "yellow": "🟡 個人弱気", "red": "🔴 強気/中立"},
        },
        "section_table": "📈 多期間バックテスト勝率・リターン一覧",
        "tbl_cols": ["保有期間", "総合勝率", "90%警報", "CNN勝率", "VIX勝率", "AAII加算", "S&P 500平均リターン", "NASDAQ-100平均リターン", "過去サンプル数"],
        "yes": "✅ はい",
        "days_unit": " 日",
        "chart_header": "📈 歴史的恐怖トレンド・閾値レーダー",
        "chart_modes": ["日足：CNN恐怖度 & VIX（毎営業日）", "週足：CNN恐怖度 & VIX & AAII弱気比率（3指標同時表示）"],
        "range_opts": ["3M", "6M", "1Y", "3Y", "5Y", "2011+", "ALL"],
        "range_labels": {
            "1M": "1ヶ月",
            "3M": "3ヶ月",
            "6M": "6ヶ月",
            "1Y": "1年",
            "3Y": "3年",
            "5Y": "5年",
            "2011+": "2011年〜",
            "ALL": "全期間",
        },
        "show_caption_toggle": "チャート解説を表示",
        "chart_caption": (
            "統一閾値の見方：3本とも「上に行くほど恐怖が強い」ことを示し、赤破線（100%）が逆張り買い基準"
            "（CNN_Fear ≥ 75、VIX ≥ 30、AAII_Bearish ≥ 50%）です。未整備期間は空白表示、カーソルを合わせると当該指数の高値からの下落率を表示します。"
        ),
        "bench_expander": "📉 並行株価指数チャートを開く（クロスヘア連動・上の期間と同期）",
        "bench_opts": ["S&P 500 (^GSPC)", "NASDAQ-100 (^NDX)"],
        "bench_caption": (
            "統一閾値の見方：3本とも「上に行くほど恐怖が強い」ことを示し、赤破線（100%）が逆張り買い基準（CNN_Fear ≥ 75、VIX ≥ 30、AAII_Bearish ≥ 50%）です。"
            "下段チャートは背景基準レイヤー（シグナル計算には不使用）で、Y軸は期間高低点に合わせて調整しています。"
            "ドットサイズは点灯数（1/2/3灯）、外枠は期間最高値（緑枠）と最安値（オレンジ枠）を示し、カーソル連動で下落率と🟢点灯指標を表示します。"
        ),
        "bench_pending": "⏳ 次回の GitHub Actions 更新後に指数チャートが表示されます。",
        "so_title": "🧠 恐怖指数の二階思考：2灯以上＋価格弱気で第1波（押し目買い日）を固定し、翌日から二番底・下げ止まりを追跡",
        "so_subtitle": "第1波は「2灯以上点灯」かつ「指数下落または直近10日相対安値」を満たし、恐怖ピーク日（Day 0）を起点とします。翌日（Day 1）から上限日数以内に一旦冷却（<2灯）した後に再び点灯数が増え、かつ当日指数が下落した場合に第2波を判定します（第1波安値割れ＝二番底警戒／維持＝二番底下げ止まり）。",
        "so_contrast_banner": (
            "💡 **2タブ対比ヒント｜何階層の思考を信じますか？**\n\n"
            "本ページの **🔴 第1波パニック** は、前ページの **🟢 逆張り買い青信号** と同じ市場変化を逆の視点から捉えています："
            "一階は恐怖で即座に逆張りし、二階は押し目買いが集中した**第1波ピーク日（Day 0）**を起点に、翌日から冷却後の再点灯＋価格下落（二番底割れか下げ止まりか）を検証します。"
        ),
        "so_index_prompt": "検証対象インデックスを選択（既存データ使用）：",
        "so_index_opts": {"SP500": "S&P 500 (SP500)", "NDX": "NASDAQ-100 (NDX)"},
        "so_hist_header": "📊 二階シグナル区間統計（{range_lbl}｜{horizon} プラスリターン比率と平均リターン）",
        "so_log_header": "🕒 直近10件のアクティブ二階シグナル履歴（{range_lbl} 期間内）",
        "so_snap_expander": "🔍 匿名投票に添付される「閲覧データスナップショット」を確認",
        "brief_title": "🚦 灯々レーダー｜米国株逆張りセンチメント速報",
        "brief_audio_badge": "🎧 60秒音声ブリーフィング · ▶ を押して再生",
        "brief_audio_title": "🎙️ 60秒音声ブリーフィング｜今日、米国株の買いランプは点灯した？",
        "brief_audio_sub": "長文を読む時間がない方へ。▶ を押して今日の3大恐怖指標と6ヶ月勝率を音声でチェック。",
        "brief_audio_lead": "本日の点灯数：{g_cnt} / 3 青信号 ｜ 6ヶ月歴史勝率：{win_126:.1f}%",
        "brief_audio_pending": "⏳ 音声ファイルは次回の GitHub Actions 更新時に自動生成されます。本日の1分原稿はこちら：",
        "brief_download_btn": "⬇️ サマリー画像カード保存 (PNG)",
        "brief_copy_btn": "📋 シェア文面とリンクをコピー",
        "brief_copy_title": "📄 編集可能なシェア文面",
        "no_data": "⚠️ データファイルが未生成です。GitHub Actions で Update Fear & Greed Data を実行してください。",
        "academic_md": (
            "### 1. 研究背景と設計理念\n\n"
            "行動ファイナンスの実証研究では、投資家の極端な悲観が過剰反応を引き起こし、数ヶ月〜1年後に平均回帰と正のリターンプレミアムが生まれることが示されています。"
            "本システムは CBOE VIX、AAII 個人投資家調査、CNN Fear & Greed を統合して実証バックテストを行います。\n\n"
            "### 2. 主要学術参考文献\n\n"
            "#### 2-1 恐怖指数・投資家心理に関する文献\n\n"
            "- **Whaley, R. E. (2000).** The investor fear gauge. *The Journal of Portfolio Management*, *26*(3), 12–17. https://doi.org/10.3905/jpm.2000.319728\n"
            "- **Simon, D. P., & Wiggins, R. A. (2001).** S&P futures returns and contrary sentiment indicators. *Journal of Futures Markets*, *21*(5), 447–462. https://doi.org/10.1002/fut.1602\n"
            "- **Fisher, K. L., & Statman, M. (2000).** Investor sentiment and stock returns. *Financial Analysts Journal*, *56*(2), 16–23. https://doi.org/10.2469/faj.v56.n2.2340\n"
            "- **Baker, M., & Wurgler, J. (2006).** Investor sentiment and the cross-section of stock returns. *The Journal of Finance*, *61*(4), 1645–1680. https://doi.org/10.1111/j.1540-6261.2006.00885.x\n"
            "- **Da, Z., Engelberg, J., & Gao, P. (2015).** The sum of all FEARS: Investor sentiment and asset prices. *The Review of Financial Studies*, *28*(1), 1–32. https://doi.org/10.1093/rfs/hhu072\n\n"
            "#### 2-2 二階思考・ボラティリティ構造・オプションヘッジ期限に関する文献\n\n"
            "- **Bollen, N. P. B., & Whaley, R. E. (2004).** Does net buying pressure affect the shape of implied volatility functions? *The Journal of Finance*, *59*(2), 711–753.\n"
            "- **Ni, S. X., Pearson, N. D., & Poteshman, A. M. (2005).** Stock price clustering on option expiration dates. *Journal of Financial Economics*, *78*(1), 49–87.\n"
            "- **Mixon, S. (2007).** The implied volatility term structure of stock index options. *Journal of Empirical Finance*, *14*(3), 333–354.\n"
            "- **Gârleanu, N., Pedersen, L. H., & Poteshman, A. M. (2009).** Demand-based option pricing. *The Review of Financial Studies*, *22*(10), 4259–4299.\n"
            "- **Baltussen, G., Da, Z., Lammers, S., & Martens, M. (2021).** Hedging demand and market intraday momentum. *Journal of Financial Economics*, *142*(1), 377–403.\n"
            "- **Marks, H. (2011).** *The most important thing: Uncommon sense for the thoughtful investor*. Columbia University Press.\n"
            "- **Soros, G. (1987).** *The alchemy of finance: Reading the mind of the market*. Wiley.\n"
            "- **Keynes, J. M. (1936).** *The general theory of employment, interest and money*. Macmillan.\n"
            "- **Hirshleifer, D., & Teoh, S. H. (2003).** Herd behaviour and cascading in capital markets: A review and synthesis. *European Financial Management*, *9*(1), 25–66. https://doi.org/10.1111/1468-036x.00207\n"
            "- **Kahneman, D., & Tversky, A. (1979).** Prospect theory: An analysis of decision under risk. *Econometrica*, *47*(2), 263–292. https://doi.org/10.2307/1914185\n"
            "- **Lo, A. W. (2004).** The adaptive markets hypothesis: Market efficiency from an evolutionary perspective. *The Journal of Portfolio Management*, *30*(5), 15–29. https://doi.org/10.3905/jpm.2004.442611\n"
            "- **Hamilton, J. D. (1989).** A new approach to the economic analysis of nonstationary time series and the business cycle. *Econometrica*, *57*(2), 357–384. https://doi.org/10.1912559\n"
            "- **Whaley, R. E. (2009).** Understanding the VIX. *The Journal of Portfolio Management*, *35*(3), 98–105. https://doi.org/10.3905/JPM.2009.35.3.098\n"
            "- **Jegadeesh, N., & Titman, S. (1993).** Returns to buying winners and selling losers: Implications for stock market efficiency. *The Journal of Finance*, *48*(1), 65–91. https://doi.org/10.1111/j.1540-6261.1993.tb04702.x\n"
            "- **Donchian, R. D. (1957).** High percentage trading. *Commodity Year Book*.\n\n"
            "### 三、研究上の免責事項\n\n"
            "本システムは行動ファイナンスの教育・研究目的の実証モデルであり、過去の条件付き確率は将来の利益を保証するものではなく、投資助言ではありません。"
        ),
        "so_acad_section_title": "🧩 二階ボラティリティとブレイクアウト拡張：理論・仮説・歴史事例",
        "so_acad_section_sub": "二階ボラティリティ構造の主要文献、検証可能仮説（H1–H3）、および歴史的市場事例（行動ファイナンス研究目的のみ、投資助言ではありません）。",
    },
}


def get_cnn_col(df: pd.DataFrame) -> str | None:
    if df is None or df.empty:
        return None
    for col in ("CNN_FG", "CNN_Score", "CNN"):
        if col in df.columns:
            return col
    return None


def get_visitor_count() -> int:
    os.makedirs(os.path.dirname(COUNTER_PATH), exist_ok=True)
    if "counted_visitor" not in st.session_state:
        count = 1280
        if os.path.exists(COUNTER_PATH):
            try:
                with open(COUNTER_PATH, "r", encoding="utf-8") as f:
                    count = int(f.read().strip())
            except Exception:
                count = 1280
        count += 1
        try:
            with open(COUNTER_PATH, "w", encoding="utf-8") as f:
                f.write(str(count))
        except Exception:
            pass
        st.session_state["counted_visitor"] = count
    return st.session_state["counted_visitor"]


@st.cache_data(ttl=300)
def load_data():
    if not os.path.exists(JSON_PATH):
        return None, None
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    df = pd.read_csv(CSV_PATH) if os.path.exists(CSV_PATH) else pd.DataFrame()
    if not df.empty and "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.sort_values("Date").reset_index(drop=True)
    return data, df


def get_taiwan_now_str() -> str:
    tz_tw = datetime.timezone(datetime.timedelta(hours=8))
    return datetime.datetime.now(tz_tw).strftime("%Y-%m-%d %H:%M:%S (UTC+8)")


def classify_levels(cnn_score: float, vix_val: float, aaii_bearish: float) -> tuple[str, str, str, int]:
    if cnn_score <= 25:
        cnn_lvl = "極度恐慌 (≤25)"
        g1 = 1
    elif cnn_score <= 40:
        cnn_lvl = "恐慌觀察 (26-40)"
        g1 = 0
    else:
        cnn_lvl = "中性/貪婪 (>40)"
        g1 = 0

    if vix_val >= 30:
        vix_lvl = "恐慌噴出 (≥30)"
        g2 = 1
    elif vix_val >= 22:
        vix_lvl = "波動升溫 (22-29.9)"
        g2 = 0
    else:
        vix_lvl = "市場平靜 (<22)"
        g2 = 0

    if aaii_bearish >= 50:
        aaii_lvl = "散戶投降 (≥50%)"
        g3 = 1
    elif aaii_bearish >= 40:
        aaii_lvl = "散戶偏空 (40-49.9%)"
        g3 = 0
    else:
        aaii_lvl = "散戶偏多/中性 (<40%)"
        g3 = 0

    return cnn_lvl, vix_lvl, aaii_lvl, g1 + g2 + g3


def compute_sp500_drawdown(df: pd.DataFrame) -> float | None:
    if df is None or df.empty or "SP500" not in df.columns:
        return None
    s = pd.to_numeric(df["SP500"], errors="coerce").dropna()
    if s.empty:
        return None
    curr = float(s.iloc[-1])
    peak = float(s.max())
    if peak <= 0:
        return None
    return round((curr / peak - 1.0) * 100.0, 2)


def submit_survey_to_google_form(payload: dict) -> tuple[bool, str]:
    try:
        resp = req_lib.post(GOOGLE_FORM_ACTION_URL, data=payload, timeout=10)
        if resp.status_code in (200, 302):
            return True, "OK"
        return False, f"HTTP {resp.status_code}"
    except Exception as e:
        return False, str(e)


def submit_second_order_survey(payload: dict) -> tuple[bool, str]:
    if not SECOND_ORDER_FORM_ACTION_URL.strip():
        return False, "UNCONFIGURED"
    try:
        resp = req_lib.post(SECOND_ORDER_FORM_ACTION_URL.strip(), data=payload, timeout=10)
        if resp.status_code in (200, 302):
            return True, "OK"
        return False, f"HTTP {resp.status_code}"
    except Exception as e:
        return False, str(e)


def get_lang_idx(lang_code: str) -> int:
    return {"zh-TW": 0, "en": 1, "ja": 2}.get(lang_code, 0)


def filter_df_by_range(df: pd.DataFrame, rng: str) -> pd.DataFrame:
    if df.empty or rng == "ALL":
        return df.copy()
    max_d = df["Date"].max()
    if rng == "2011+":
        return df[df["Date"] >= pd.Timestamp("2011-01-01")].copy()
    days_map = {"1M": 31, "3M": 92, "6M": 183, "1Y": 366, "3Y": 365 * 3 + 1, "5Y": 365 * 5 + 2}
    cutoff = max_d - pd.Timedelta(days=days_map.get(rng, 366))
    return df[df["Date"] >= cutoff].copy()


def build_second_order_series(
    df: pd.DataFrame,
    price_col: str = "SP500",
    max_gap_days: int = 42,
    lang: str = "zh-TW",
) -> pd.DataFrame:
    if df is None or df.empty or price_col not in df.columns:
        return pd.DataFrame()

    work = df.copy().sort_values("Date").reset_index(drop=True)
    work["Price"] = pd.to_numeric(work[price_col], errors="coerce")
    work = work.dropna(subset=["Price"]).reset_index(drop=True)
    if len(work) < 10:
        return pd.DataFrame()

    cnn_col = get_cnn_col(work)
    vix_s = pd.to_numeric(work["VIX"], errors="coerce") if "VIX" in work.columns else pd.Series(np.nan, index=work.index)
    cnn_s = (
        pd.to_numeric(work[cnn_col], errors="coerce")
        if cnn_col is not None
        else pd.Series(np.nan, index=work.index)
    )
    aaii_s = (
        pd.to_numeric(work["AAII_Bearish"], errors="coerce")
        if "AAII_Bearish" in work.columns
        else pd.Series(np.nan, index=work.index)
    )

    g_cnn = (cnn_s <= 25).fillna(False).astype(int)
    g_vix = (vix_s >= 30).fillna(False).astype(int)
    g_aaii = (aaii_s >= 50).fillna(False).astype(int)
    lights_cnt = g_cnn + g_vix + g_aaii

    cnn_fear = (100.0 - cnn_s).clip(lower=0, upper=100)
    vix_scaled = (vix_s / 30.0 * 75.0).clip(lower=0, upper=150)
    aaii_scaled = (aaii_s / 50.0 * 75.0).clip(lower=0, upper=150)
    panic_comp = pd.concat([cnn_fear, vix_scaled, aaii_scaled], axis=1).mean(axis=1).fillna(0.0)

    price_arr = work["Price"].to_numpy(dtype=float)
    lights_arr = lights_cnt.to_numpy(dtype=int)
    panic_arr = panic_comp.to_numpy(dtype=float)

    n = len(work)
    prev_price = np.roll(price_arr, 1)
    prev_price[0] = price_arr[0]
    is_price_down = price_arr < prev_price

    rolling_min_10 = pd.Series(price_arr).rolling(10, min_periods=1).min().to_numpy(dtype=float)
    is_rel_low = price_arr <= (rolling_min_10 * 1.005)
    is_price_weak = is_price_down | is_rel_low

    w1_cond = (lights_arr >= 2) & is_price_weak

    light_codes = []
    light_labels = []
    reason_texts = []
    w1_low_ref = np.full(n, np.nan)
    w1_high_ref = np.full(n, np.nan)
    anchor_date_ref = [""] * n

    in_wave1 = False
    has_wave1 = False
    w1_high = np.nan
    w1_low = np.nan
    anchor_idx = -1
    anchor_panic = -1.0
    anchor_date_str = ""

    cooled_down = False
    min_lights_after_anchor = 3
    second_wave_detected = False
    second_wave_broke = False
    w2_peak_panic = -1.0

    for i in range(n):
        p = price_arr[i]
        l_cnt = int(lights_arr[i])
        pan = float(panic_arr[i])
        d_str = work["Date"].iloc[i].strftime("%Y-%m-%d")
        gap_from_anchor = (i - anchor_idx) if anchor_idx >= 0 else 999999

        if has_wave1 and (not in_wave1) and gap_from_anchor > max_gap_days:
            has_wave1 = False
            cooled_down = False
            second_wave_detected = False
            second_wave_broke = False
            w2_peak_panic = -1.0

        if w1_cond[i] and (not has_wave1 or in_wave1):
            if not in_wave1:
                in_wave1 = True
                has_wave1 = True
                w1_high = p
                w1_low = p
                anchor_idx = i
                anchor_panic = pan
                anchor_date_str = d_str
                cooled_down = False
                min_lights_after_anchor = l_cnt
                second_wave_detected = False
                second_wave_broke = False
                w2_peak_panic = -1.0
            else:
                w1_high = max(w1_high, p)
                w1_low = min(w1_low, p)
                if p <= w1_low or pan >= anchor_panic:
                    anchor_idx = i
                    anchor_panic = pan
                    anchor_date_str = d_str

            code = "W1_PANIC"
            lbl = (
                "🔴 第一波恐慌（慎防搶反彈失敗）"
                if lang == "zh-TW"
                else ("🔴 Wave 1 Panic (Caution on Early Dip-Buy)" if lang == "en" else "🔴 第1波パニック（押し目買い失敗警戒）")
            )
            rsn = (
                f"第一波亮起 {l_cnt}/3 綠燈且價格轉弱（低點 {w1_low:,.2f}｜搶進錨點 Day 0：{anchor_date_str}），先防搶反彈變失望賣壓"
                if lang == "zh-TW"
                else f"Wave 1 triggered ({l_cnt}/3 lights + price weakness, Low {w1_low:,.2f}, Anchor Day 0: {anchor_date_str})."
            )

        else:
            if in_wave1:
                in_wave1 = False
                cooled_down = l_cnt < 2
                min_lights_after_anchor = l_cnt if cooled_down else 2

            if not has_wave1:
                code = "DORMANT"
                lbl = (
                    "⚪ 休眠燈（等待雙燈＋價格弱勢）"
                    if lang == "zh-TW"
                    else ("⚪ Dormant (Awaiting ≥2 Lights + Weakness)" if lang == "en" else "⚪ 休眠ランプ（2灯＋弱気待ち）")
                )
                rsn = (
                    f"目前綠燈 {l_cnt}/3 燈（或距前波搶進錨點已超過 {max_gap_days} 交易日上限），尚未形成新一輪第一波恐慌"
                    if lang == "zh-TW"
                    else f"Currently {l_cnt}/3 lights (or beyond {max_gap_days}-day cap from Wave 1 anchor)."
                )
            else:
                gap_days = i - anchor_idx

                if l_cnt < 2:
                    if not cooled_down:
                        cooled_down = True
                        min_lights_after_anchor = l_cnt
                    else:
                        min_lights_after_anchor = min(min_lights_after_anchor, l_cnt)

                w2_trigger_today = (
                    (1 <= gap_days <= max_gap_days)
                    and cooled_down
                    and (l_cnt > min_lights_after_anchor)
                    and bool(is_price_down[i])
                )

                if w2_trigger_today:
                    second_wave_detected = True
                    w2_peak_panic = max(w2_peak_panic, pan)
                    if p < w1_low:
                        second_wave_broke = True

                if second_wave_detected and p < w1_low:
                    second_wave_broke = True

                if second_wave_detected:
                    if second_wave_broke or p < w1_low:
                        code = "W2_BREAK"
                        lbl = (
                            "🟠 二次恐慌探底（留心三度下跌）"
                            if lang == "zh-TW"
                            else ("🟠 Secondary Panic Capitulation (3rd Leg Risk)" if lang == "en" else "🟠 二番底パニック（三番底警戒）")
                        )
                        rsn = (
                            f"距錨點 {anchor_date_str} 第 {gap_days} 交易日，降溫後綠燈再起（{min_lights_after_anchor}→{l_cnt} 燈）且價格下跌破第一波低點（{p:,.2f} < {w1_low:,.2f}）"
                            if lang == "zh-TW"
                            else f"Day {gap_days} from anchor {anchor_date_str}: lights rose ({min_lights_after_anchor}->{l_cnt}) on down day and broke Wave 1 low ({p:,.2f} < {w1_low:,.2f})."
                        )
                    else:
                        code = "W2_HOLD"
                        lbl = (
                            "🟡 二次止跌（守住第一波低點）"
                            if lang == "zh-TW"
                            else ("🟡 Secondary Stabilization (Held Wave 1 Low)" if lang == "en" else "🟡 二番底下げ止まり（第1波安値維持）")
                        )
                        rsn = (
                            f"距錨點 {anchor_date_str} 第 {gap_days} 交易日，降溫後綠燈再起（{min_lights_after_anchor}→{l_cnt} 燈）且價格下跌，但守住第一波低點（{p:,.2f} ≥ {w1_low:,.2f}）"
                            if lang == "zh-TW"
                            else f"Day {gap_days} from anchor {anchor_date_str}: lights rose ({min_lights_after_anchor}->{l_cnt}) on down day while holding Wave 1 low ({p:,.2f} >= {w1_low:,.2f})."
                        )
                else:
                    code = "DORMANT"
                    lbl = (
                        "⚪ 休眠燈（觀察降溫與二次考驗中）"
                        if lang == "zh-TW"
                        else ("⚪ Dormant (Monitoring Cooling & Retest)" if lang == "en" else "⚪ 休眠ランプ（冷却・二番底監視中）")
                    )
                    cool_txt = (
                        f"已降溫至 {min_lights_after_anchor} 燈，等待綠燈回升＋價格下跌"
                        if cooled_down
                        else f"目前仍維持 {l_cnt}/3 燈，尚未降溫至 < 2 燈"
                    )
                    rsn = (
                        f"距第一波錨點 {anchor_date_str} 第 {gap_days}/{max_gap_days} 交易日（第一波低點 {w1_low:,.2f}）；{cool_txt}"
                        if lang == "zh-TW"
                        else f"Day {gap_days}/{max_gap_days} from Wave 1 anchor {anchor_date_str} (Low {w1_low:,.2f})."
                    )

        light_codes.append(code)
        light_labels.append(lbl)
        reason_texts.append(rsn)
        w1_low_ref[i] = w1_low if has_wave1 else np.nan
        w1_high_ref[i] = w1_high if has_wave1 else np.nan
        anchor_date_ref[i] = anchor_date_str if has_wave1 else ""

    out = work.copy()
    out["Lights_Count"] = lights_arr
    out["Panic_Comp"] = np.round(panic_arr, 2)
    out["SO_Code"] = light_codes
    out["SO_Label"] = light_labels
    out["SO_Reason"] = reason_texts
    out["W1_Low"] = w1_low_ref
    out["W1_High"] = w1_high_ref
    out["Anchor_Date"] = anchor_date_ref
    return out


def compute_second_order_stats(so_df: pd.DataFrame, hold_days: int = 126, lang: str = "zh-TW") -> pd.DataFrame:
    if so_df is None or so_df.empty:
        return pd.DataFrame()
    prices = so_df["Price"].to_numpy(dtype=float)
    n = len(prices)
    fwd_ret = np.full(n, np.nan)
    for i in range(n - hold_days):
        if prices[i] > 0:
            fwd_ret[i] = (prices[i + hold_days] / prices[i] - 1.0) * 100.0
    tmp = so_df.copy()
    tmp["Fwd_Ret"] = fwd_ret

    order = ["W1_PANIC", "W2_BREAK", "W2_HOLD", "DORMANT"]
    names = {
        "zh-TW": {
            "W1_PANIC": "🔴 第一波恐慌（慎防搶反彈失敗）",
            "W2_BREAK": "🟠 二次恐慌探底（留心三度下跌）",
            "W2_HOLD": "🟡 二次止跌（守住第一波低點）",
            "DORMANT": "⚪ 休眠燈（非恐慌主波段）",
        },
        "en": {
            "W1_PANIC": "🔴 Wave 1 Panic (Caution on Early Dip-Buy)",
            "W2_BREAK": "🟠 Secondary Panic Capitulation (3rd Leg Risk)",
            "W2_HOLD": "🟡 Secondary Stabilization (Held Wave 1 Low)",
            "DORMANT": "⚪ Dormant (Non-Panic Regime)",
        },
        "ja": {
            "W1_PANIC": "🔴 第1波パニック（押し目買い失敗警戒）",
            "W2_BREAK": "🟠 二番底パニック（三番底警戒）",
            "W2_HOLD": "🟡 二番底下げ止まり（第1波安値維持）",
            "DORMANT": "⚪ 休眠ランプ（通常期間）",
        },
    }.get(lang, {})

    rows = []
    for code in order:
        sub_all = tmp[tmp["SO_Code"] == code]
        sub_valid = sub_all.dropna(subset=["Fwd_Ret"])
        cnt_all = len(sub_all)
        cnt_valid = len(sub_valid)
        if cnt_valid > 0:
            win_rate = f"{(sub_valid['Fwd_Ret'] > 0).mean() * 100:.1f}%"
            avg_ret = f"{sub_valid['Fwd_Ret'].mean():+.2f}%"
            med_ret = f"{sub_valid['Fwd_Ret'].median():+.2f}%"
        else:
            win_rate = "—"
            avg_ret = "—"
            med_ret = "—"
        rows.append(
            {
                "二階燈號狀態" if lang == "zh-TW" else "Signal State": names.get(code, code),
                "區間出現天數" if lang == "zh-TW" else "Days in Range": f"{cnt_all:,}",
                "可驗證樣本數" if lang == "zh-TW" else "Valid Samples": f"{cnt_valid:,}",
                "後續正報酬比例" if lang == "zh-TW" else "Win Rate": win_rate,
                "平均報酬率" if lang == "zh-TW" else "Avg Return": avg_ret,
                "中位數報酬率" if lang == "zh-TW" else "Median Return": med_ret,
            }
        )
    return pd.DataFrame(rows)


def generate_summary_card_png(
    updated_at: str,
    g_cnt: int,
    win_126: float,
    cnn_score: float,
    cnn_lvl: str,
    vix_val: float,
    vix_lvl: str,
    aaii_bear: float,
    aaii_lvl: str,
    sp_ret_126: float,
    ndx_ret_126: float,
    drawdown_pct: float | None,
) -> bytes:
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), "#FAF8F5")
    draw = ImageDraw.Draw(img)

    font_paths = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    font_file = next((p for p in font_paths if os.path.exists(p)), None)

    def get_font(size: int):
        if font_file:
            try:
                return ImageFont.truetype(font_file, size=size)
            except Exception:
                pass
        return ImageFont.load_default()

    f_badge = get_font(28)
    f_title = get_font(48)
    f_sub = get_font(26)
    f_big = get_font(86)
    f_h2 = get_font(34)
    f_body = get_font(28)
    f_small = get_font(23)

    draw.rounded_rectangle([(36, 36), (W - 36, H - 36)], radius=32, fill="#FFFFFF", outline="#E2DDD5", width=3)

    if g_cnt >= 2:
        banner_bg, banner_fg, status_txt = "#DCFCE7", "#14532D", f"逆向買點亮起：{g_cnt} / 3 綠燈"
    elif g_cnt == 1:
        banner_bg, banner_fg, status_txt = "#FEF3C7", "#78350F", "恐慌累積觀察：1 / 3 綠燈"
    else:
        banner_bg, banner_fg, status_txt = "#F1F5F9", "#334155", "市場情緒尚穩：0 / 3 綠燈"

    draw.text((76, 76), "等燈燈 · 美股恐慌三指標與實證勝率雷達", fill="#0F172A", font=f_title)
    draw.text((76, 142), f"資料更新：{updated_at}", fill="#64748B", font=f_sub)

    draw.rounded_rectangle([(76, 202), (W - 76, 468)], radius=24, fill=banner_bg)
    draw.text((112, 228), status_txt, fill=banner_fg, font=f_h2)
    draw.text((112, 286), f"6 個月歷史勝率：{win_126:.1f}%", fill=banner_fg, font=f_big)
    dd_txt = f" ｜ S&P 500 距前高回檔：{drawdown_pct:+.2f}%" if drawdown_pct is not None else ""
    draw.text(
        (112, 404),
        f"歷史相似條件平均報酬：S&P 500 {sp_ret_126:+.2f}% ｜ NASDAQ-100 {ndx_ret_126:+.2f}%{dd_txt}",
        fill=banner_fg,
        font=f_small,
    )

    cards = [
        ("1. CNN 恐慌與貪婪指數", f"{cnn_score:.1f} / 100", cnn_lvl, "買點綠燈門檻：≤ 25"),
        ("2. CBOE VIX 波動率恐慌指數", f"{vix_val:.2f}", vix_lvl, "買點綠燈門檻：≥ 30"),
        ("3. AAII 散戶看空比例", f"{aaii_bear:.1f}%", aaii_lvl, "買點綠燈門檻：≥ 50%"),
    ]
    y_cursor = 504
    for title, val, lvl, thresh in cards:
        is_g = "≤25" in lvl or "≥30" in lvl or "≥50%" in lvl
        c_bg = "#F0FDF4" if is_g else "#F8FAFC"
        c_bd = "#86EFAC" if is_g else "#CBD5E1"
        draw.rounded_rectangle([(76, y_cursor), (W - 76, y_cursor + 178)], radius=20, fill=c_bg, outline=c_bd, width=2)
        draw.text((108, y_cursor + 24), title, fill="#334155", font=f_body)
        draw.text((108, y_cursor + 74), val, fill="#0F172A", font=f_title)
        draw.text((108, y_cursor + 134), thresh, fill="#64748B", font=f_small)
        draw.text((540, y_cursor + 82), lvl, fill="#15803D" if is_g else "#475569", font=f_h2)
        y_cursor += 202

    qr = qrcode.QRCode(box_size=5, border=2)
    qr.add_data(APP_BRIEF_URL)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF").convert("RGB").resize((160, 160))
    img.paste(qr_img, (W - 248, 1132))

    draw.text((76, 1142), "掃碼開啟互動雷達與 60 秒語音戰情室", fill="#0F172A", font=f_body)
    draw.text((76, 1188), APP_BRIEF_URL, fill="#2563EB", font=f_sub)
    draw.text((76, 1236), "行為財務學實證研究工具 · 非投資建議", fill="#64748B", font=f_small)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_fallback_brief_audio(script_text: str) -> bytes | None:
    try:
        import edge_tts

        async def _synth(out_file: str):
            comm = edge_tts.Communicate(script_text, voice="zh-TW-HsiaoChenNeural", rate="+4%")
            await comm.save(out_file)

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
            tmp_mp3 = tf.name
        asyncio.run(_synth(tmp_mp3))
        if os.path.exists(tmp_mp3) and os.path.getsize(tmp_mp3) > 512:
            with open(tmp_mp3, "rb") as f:
                data = f.read()
            os.remove(tmp_mp3)
            return data
    except Exception:
        pass
    return None


def main():
    visitor_count = get_visitor_count()
    data, df = load_data()
    cnn_col = get_cnn_col(df)

    with st.sidebar:
        st.header("🌐 Language / 語言 / 言語")
        lang = st.selectbox(
            "Language",
            options=["zh-TW", "en", "ja"],
            format_func=lambda k: I18N[k]["lang_name"],
            index=0,
            label_visibility="collapsed",
        )
        t = I18N[lang]

        st.divider()
        st.header(t["settings_header"])
        theme_choice = st.radio(t["theme_label"], t["themes"], index=0)
        font_size = st.slider(t["font_label"], min_value=14, max_value=22, value=16, step=1)

        st.divider()
        st.caption(t["sidebar_note"])
        st.subheader(t["contact_header"])
        st.link_button(t["github_btn"], GITHUB_REPO_URL, use_container_width=True)
        st.link_button(t["contact_btn"], CONTACT_FORM_URL, use_container_width=True)
        st.caption(t["contact_desc"])

    theme_idx = t["themes"].index(theme_choice)
    if theme_idx == 0:
        bg_main, bg_card, text_main, text_sub, border_col = "#FAF8F5", "#FFFFFF", "#1E293B", "#475569", "#E2DDD5"
    elif theme_idx == 1:
        bg_main, bg_card, text_main, text_sub, border_col = "#FFFFFF", "#F8FAFC", "#0F172A", "#475569", "#CBD5E1"
    else:
        bg_main, bg_card, text_main, text_sub, border_col = "#0F172A", "#1E293B", "#F8FAFC", "#CBD5E1", "#334155"

    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {bg_main};
            color: {text_main};
            font-size: {font_size}px;
        }}
        .metric-card {{
            background-color: {bg_card};
            border: 1px solid {border_col};
            border-radius: 14px;
            padding: 18px 20px;
            margin-bottom: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.04);
        }}
        .metric-card h4 {{
            margin: 0 0 8px 0;
            color: {text_main};
            font-size: 1.05em;
        }}
        .metric-val {{
            font-size: 1.85em;
            font-weight: 800;
            margin: 4px 0 8px 0;
            color: {text_main};
        }}
        .metric-sub {{
            font-size: 0.88em;
            color: {text_sub};
            line-height: 1.5;
        }}
        .so-card {{
            background-color: {bg_card};
            border: 1px solid {border_col};
            border-radius: 12px;
            padding: 14px 16px;
            min-height: 138px;
            height: 100%;
            box-sizing: border-box;
            overflow-wrap: anywhere;
            word-break: break-word;
            line-height: 1.48;
            margin-bottom: 10px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title(t["app_title"])
    st.caption(t["app_subtitle"])

    if data is None:
        st.warning(t["no_data"])
        return

    updated_at = data.get("updated_at", "N/A")
    threshold = data.get("alert_threshold", 90)
    st.caption(t["meta_line"].format(updated=updated_at, visitors=visitor_count, threshold=threshold))

    cnn = data.get("cnn", {})
    vix = data.get("vix", {})
    aaii = data.get("aaii", {})
    win_rates = data.get("win_rates", {})

    cnn_score = float(cnn.get("score", 50))
    vix_val = float(vix.get("current", 18))
    aaii_bear = float(aaii.get("bearish", 30))
    cnn_lvl, vix_lvl, aaii_lvl, g_cnt = classify_levels(cnn_score, vix_val, aaii_bear)
    drawdown_pct = compute_sp500_drawdown(df)

    tab1, tab2, tab3, tab4 = st.tabs([t["tab_dashboard"], t["tab_second"], t["tab_brief"], t["tab_academic"]])

    # =========================================================================
    # TAB 1: 即時指標與勝率儀表板
    # =========================================================================
    with tab1:
        horizon_key = st.selectbox(
            t["horizon_prompt"],
            options=["126D", "252D", "63D", "21D"],
            format_func=lambda k: t["horizons"][k],
            index=0,
        )
        hw = win_rates.get(horizon_key, {})
        comp_win = float(hw.get("composite_win_rate", 0))
        sp_avg = float(hw.get("sp500_avg_return", 0))
        ndx_avg = float(hw.get("ndx_avg_return", 0))
        samples_n = int(hw.get("samples", 0))

        is_alert = comp_win >= threshold
        banner_bg = "#DCFCE7" if is_alert else ("#FEF3C7" if g_cnt >= 1 else bg_card)
        banner_fg = "#14532D" if is_alert else ("#78350F" if g_cnt >= 1 else text_main)
        status_msg = t["alert_triggered"] if is_alert else t["alert_waiting"]

        st.markdown(
            f"""
            <div style="background:{banner_bg}; color:{banner_fg}; border:1px solid {border_col}; border-radius:16px; padding:20px 24px; margin:10px 0 18px 0;">
                <div style="font-size:1.1em; font-weight:700;">{t['win_banner_title'].format(horizon=horizon_key, status=status_msg)}</div>
                <div style="font-size:2.35em; font-weight:900; margin:6px 0;">{comp_win:.1f}% <span style="font-size:0.48em; font-weight:700;">（{t['green_lights_count'].format(count=g_cnt)}）</span></div>
                <div style="font-size:0.95em;">{t['sample_stats'].format(samples=samples_n, sp=sp_avg, ndx=ndx_avg)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.subheader(t["section_cards"])
        c1, c2, c3 = st.columns(3)

        cnn_light = t["lights"]["cnn"]["green" if cnn_score <= 25 else ("yellow" if cnn_score <= 40 else "red")]
        vix_light = t["lights"]["vix"]["green" if vix_val >= 30 else ("yellow" if vix_val >= 22 else "red")]
        aaii_light = t["lights"]["aaii"]["green" if aaii_bear >= 50 else ("yellow" if aaii_bear >= 40 else "red")]

        with c1:
            cnn_ext = ""
            if df is not None and not df.empty and cnn_col is not None:
                cs = pd.to_numeric(df[cnn_col], errors="coerce").dropna()
                if not cs.empty:
                    pct = (cs >= cnn_score).mean() * 100
                    cnn_ext = f"<br><span style='font-size:0.85em;'>{t['card1_ext'].format(min_v=cs.min(), max_v=cs.max(), pct=pct)}</span>"
            st.markdown(
                f"""
                <div class="metric-card">
                    <h4>{t['card1_title']}</h4>
                    <div style="font-weight:700; margin-bottom:4px;">{cnn_light}</div>
                    <div class="metric-val">{cnn_score:.1f} <span style="font-size:0.45em; font-weight:500;">/ 100</span></div>
                    <div class="metric-sub">{t['card1_sub'].format(rating=cnn.get('rating', 'N/A'), prev=cnn.get('previous_close', 'N/A'), win=hw.get('cnn_win_rate', 0))}{cnn_ext}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with c2:
            vix_ext = ""
            if df is not None and not df.empty and "VIX" in df.columns:
                vs = pd.to_numeric(df["VIX"], errors="coerce").dropna()
                if not vs.empty:
                    pct = (vs <= vix_val).mean() * 100
                    vix_ext = f"<br><span style='font-size:0.85em;'>{t['card2_ext'].format(min_v=vs.min(), max_v=vs.max(), pct=pct)}</span>"
            st.markdown(
                f"""
                <div class="metric-card">
                    <h4>{t['card2_title']}</h4>
                    <div style="font-weight:700; margin-bottom:4px;">{vix_light}</div>
                    <div class="metric-val">{vix_val:.2f}</div>
                    <div class="metric-sub">{t['card2_sub'].format(prev=vix.get('previous_close', 'N/A'), win=hw.get('vix_win_rate', 0))}{vix_ext}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with c3:
            aaii_ext = ""
            if df is not None and not df.empty and "AAII_Bearish" in df.columns:
                as_ = pd.to_numeric(df["AAII_Bearish"], errors="coerce").dropna()
                if not as_.empty:
                    pct = (as_ <= aaii_bear).mean() * 100
                    aaii_ext = f"<br><span style='font-size:0.85em;'>{t['card3_ext'].format(min_v=as_.min(), max_v=as_.max(), pct=pct)}</span>"
            st.markdown(
                f"""
                <div class="metric-card">
                    <h4>{t['card3_title'].format(date=aaii.get('date', 'N/A'))}</h4>
                    <div style="font-weight:700; margin-bottom:4px;">{aaii_light}</div>
                    <div class="metric-val">{aaii_bear:.1f}% <span style="font-size:0.45em; font-weight:500;">{t['bearish_unit']}</span></div>
                    <div class="metric-sub">{t['card3_sub'].format(bull=aaii.get('bullish', 0), neut=aaii.get('neutral', 0), spread=aaii.get('bull_bear_spread', 0), bonus=hw.get('aaii_bonus', 0))}{aaii_ext}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.subheader(t["section_table"])
        tbl_rows = []
        for hk in ["21D", "63D", "126D", "252D"]:
            item = win_rates.get(hk, {})
            cw = float(item.get("composite_win_rate", 0))
            tbl_rows.append(
                [
                    hk,
                    f"{cw:.1f}%",
                    t["yes"] if cw >= threshold else "—",
                    f"{item.get('cnn_win_rate', 0)}%",
                    f"{item.get('vix_win_rate', 0)}%",
                    f"+{item.get('aaii_bonus', 0)}%",
                    f"{float(item.get('sp500_avg_return', 0)):+.2f}%",
                    f"{float(item.get('ndx_avg_return', 0)):+.2f}%",
                    f"{int(item.get('samples', 0)):,}{t['days_unit']}",
                ]
            )
        st.dataframe(pd.DataFrame(tbl_rows, columns=t["tbl_cols"]), use_container_width=True, hide_index=True)

        if df is not None and not df.empty:
            st.subheader(t["chart_header"])
            col_m, col_r, col_idx_top = st.columns([1.25, 1.05, 1.1])
            with col_m:
                chart_mode = st.radio("Mode", t["chart_modes"], index=0, horizontal=True, label_visibility="collapsed")
            with col_r:
                rng = st.radio(
                    "Range",
                    t["range_opts"],
                    index=2,
                    format_func=lambda k: t["range_labels"][k],
                    horizontal=True,
                    label_visibility="collapsed",
                )
            with col_idx_top:
                b_choice = st.radio(
                    "Benchmark",
                    t["bench_opts"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="t1_top_bench_choice",
                )

            show_t1_caption = st.checkbox(t["show_caption_toggle"], value=True, key="t1_show_caption")

            sub = filter_df_by_range(df, rng)
            if chart_mode == t["chart_modes"][1]:
                sub = sub.set_index("Date").resample("W-FRI").last().reset_index()

            b_col = "SP500" if b_choice == t["bench_opts"][0] else "NDX"
            if b_col in sub.columns:
                idx_s = pd.to_numeric(sub[b_col], errors="coerce")
                cum_peak = idx_s.cummax()
                idx_drawdown = ((idx_s / cum_peak - 1.0) * 100.0).round(2)
            elif "SP500" in sub.columns:
                sp_s = pd.to_numeric(sub["SP500"], errors="coerce")
                cum_peak = sp_s.cummax()
                idx_drawdown = ((sp_s / cum_peak - 1.0) * 100.0).round(2)
            else:
                idx_drawdown = pd.Series(np.nan, index=sub.index)

            plot_df = pd.DataFrame({"Date": sub["Date"], "Idx_Drawdown": idx_drawdown})
            if cnn_col is not None and cnn_col in sub.columns:
                plot_df["CNN_Fear (%)"] = (100.0 - pd.to_numeric(sub[cnn_col], errors="coerce")) / 75.0 * 100.0
            if "VIX" in sub.columns:
                plot_df["VIX (%)"] = pd.to_numeric(sub["VIX"], errors="coerce") / 30.0 * 100.0
            if chart_mode == t["chart_modes"][1] and "AAII_Bearish" in sub.columns:
                plot_df["AAII_Bearish (%)"] = pd.to_numeric(sub["AAII_Bearish"], errors="coerce") / 50.0 * 100.0

            val_cols = [c for c in ["CNN_Fear (%)", "VIX (%)", "AAII_Bearish (%)"] if c in plot_df.columns]
            melted = plot_df.melt(
                id_vars=["Date", "Idx_Drawdown"],
                value_vars=val_cols,
                var_name="Indicator",
                value_name="Threshold_Pct",
            ).dropna(subset=["Threshold_Pct"])

            shared_hover = alt.selection_point(
                name="t1_shared_hover",
                nearest=True,
                on="pointerover",
                fields=["Date"],
                empty=False,
            )

            top_chart = None
            if not melted.empty:
                line = (
                    alt.Chart(melted)
                    .mark_line(strokeWidth=2.2)
                    .encode(
                        x=alt.X("Date:T", title=""),
                        y=alt.Y("Threshold_Pct:Q", title="門檻達成比例 (% | 100% = 綠燈門檻)"),
                        color=alt.Color(
                            "Indicator:N",
                            scale=alt.Scale(
                                domain=["CNN_Fear (%)", "VIX (%)", "AAII_Bearish (%)"],
                                range=["#2563EB", "#DC2626", "#16A34A"],
                            ),
                        ),
                    )
                )
                rule = (
                    alt.Chart(pd.DataFrame({"y": [100]}))
                    .mark_rule(color="#EF4444", strokeDash=[6, 4], strokeWidth=1.8)
                    .encode(y="y:Q")
                )
                selectors = (
                    alt.Chart(melted)
                    .mark_point()
                    .encode(x="Date:T", opacity=alt.value(0))
                    .add_params(shared_hover)
                )
                points = line.mark_point(size=65).encode(
                    opacity=alt.condition(shared_hover, alt.value(1), alt.value(0)),
                    tooltip=[
                        alt.Tooltip("Date:T", title="日期", format="%Y-%m-%d"),
                        alt.Tooltip("Indicator:N", title="指標"),
                        alt.Tooltip("Threshold_Pct:Q", title="門檻比例(%)", format=".1f"),
                        alt.Tooltip("Idx_Drawdown:Q", title="該指數距前高回檔比例(%)", format="+.2f"),
                    ],
                )
                rules = (
                    alt.Chart(melted)
                    .mark_rule(color="#94A3B8", strokeDash=[3, 3])
                    .encode(x="Date:T")
                    .transform_filter(shared_hover)
                )
                top_chart = alt.layer(line, rule, selectors, points, rules).properties(height=330)

            with st.expander(t["bench_expander"], expanded=False):
                if b_col in sub.columns and sub[b_col].dropna().shape[0] > 1:
                    price_raw = pd.to_numeric(sub[b_col], errors="coerce")
                    cnn_raw = (
                        pd.to_numeric(sub[cnn_col], errors="coerce")
                        if (cnn_col is not None and cnn_col in sub.columns)
                        else pd.Series(np.nan, index=sub.index)
                    )
                    vix_raw = (
                        pd.to_numeric(sub["VIX"], errors="coerce")
                        if "VIX" in sub.columns
                        else pd.Series(np.nan, index=sub.index)
                    )
                    aaii_raw = (
                        pd.to_numeric(sub["AAII_Bearish"], errors="coerce")
                        if "AAII_Bearish" in sub.columns
                        else pd.Series(np.nan, index=sub.index)
                    )

                    cnn_fear_s = 100.0 - cnn_raw
                    g1_s = (cnn_fear_s >= 75).fillna(False).astype(int)
                    g2_s = (vix_raw >= 30).fillna(False).astype(int)
                    g3_s = (aaii_raw >= 50).fillna(False).astype(int)
                    lights_s = g1_s + g2_s + g3_s

                    b_df = pd.DataFrame(
                        {
                            "Date": sub["Date"],
                            "Price": price_raw,
                            "Idx_Drawdown": idx_drawdown,
                            "Lights_Count": lights_s,
                            "CNN_Fear_Val": cnn_fear_s.round(1),
                            "VIX_Fear_Val": vix_raw.round(2),
                            "AAII_Bear_Val": aaii_raw.round(1),
                        }
                    ).dropna(subset=["Price"]).reset_index(drop=True)

                    if not b_df.empty:
                        p_min = float(b_df["Price"].min())
                        p_max = float(b_df["Price"].max())
                        pad = max((p_max - p_min) * 0.06, p_max * 0.01)
                        y_dom = [p_min - pad, p_max + pad]

                        max_idx = int(b_df["Price"].idxmax())
                        min_idx = int(b_df["Price"].idxmin())
                        ext_flags = [""] * len(b_df)
                        if max_idx == min_idx:
                            ext_flags[max_idx] = "區間最高／最低點外圈"
                        else:
                            ext_flags[max_idx] = "區間最高點外圈"
                            ext_flags[min_idx] = "區間最低點外圈"
                        b_df["Ext_Tag"] = ext_flags

                        b_df["CNN_Tip"] = [
                            f"{'🟢' if r['CNN_Fear_Val'] >= 75 else '⚪'} {r['CNN_Fear_Val']:.1f}"
                            if pd.notna(r["CNN_Fear_Val"])
                            else "⚪ N/A"
                            for _, r in b_df.iterrows()
                        ]
                        b_df["VIX_Tip"] = [
                            f"{'🟢' if r['VIX_Fear_Val'] >= 30 else '⚪'} {r['VIX_Fear_Val']:.2f}"
                            if pd.notna(r["VIX_Fear_Val"])
                            else "⚪ N/A"
                            for _, r in b_df.iterrows()
                        ]
                        b_df["AAII_Tip"] = [
                            f"{'🟢' if r['AAII_Bear_Val'] >= 50 else '⚪'} {r['AAII_Bear_Val']:.1f}%"
                            if pd.notna(r["AAII_Bear_Val"])
                            else "⚪ N/A"
                            for _, r in b_df.iterrows()
                        ]

                        b_area = (
                            alt.Chart(b_df)
                            .mark_area(
                                line={"color": "#0EA5E9", "strokeWidth": 2.2},
                                color=alt.Gradient(
                                    gradient="linear",
                                    stops=[
                                        alt.GradientStop(color="rgba(14,165,233,0.24)", offset=0),
                                        alt.GradientStop(color="rgba(14,165,233,0.02)", offset=1),
                                    ],
                                    x1=1,
                                    x2=1,
                                    y1=1,
                                    y2=0,
                                ),
                            )
                            .encode(
                                x=alt.X("Date:T", title=""),
                                y=alt.Y("Price:Q", title=b_choice, scale=alt.Scale(domain=y_dom, zero=False)),
                            )
                        )

                        lit_pts_df = b_df[b_df["Lights_Count"] >= 1].copy()
                        lit_pts = (
                            alt.Chart(lit_pts_df)
                            .mark_circle(color="#16A34A", opacity=0.88)
                            .encode(
                                x="Date:T",
                                y="Price:Q",
                                size=alt.Size(
                                    "Lights_Count:Q",
                                    title="亮燈數",
                                    legend=None,
                                    scale=alt.Scale(domain=[1, 3], range=[45, 190]),
                                ),
                            )
                        )

                        ext_pts_df = b_df[b_df["Ext_Tag"] != ""].copy()
                        ext_rings = (
                            alt.Chart(ext_pts_df)
                            .mark_point(shape="circle", size=240, strokeWidth=3.0, fillOpacity=0)
                            .encode(
                                x="Date:T",
                                y="Price:Q",
                                stroke=alt.Color(
                                    "Ext_Tag:N",
                                    legend=None,
                                    scale=alt.Scale(
                                        domain=["區間最高點外圈", "區間最低點外圈", "區間最高／最低點外圈"],
                                        range=["#0F766E", "#EA580C", "#7C3AED"],
                                    ),
                                ),
                            )
                        )

                        b_selectors = (
                            alt.Chart(b_df)
                            .mark_point()
                            .encode(x="Date:T", opacity=alt.value(0))
                            .add_params(shared_hover)
                        )
                        b_hover_pt = (
                            alt.Chart(b_df)
                            .mark_circle(size=80, color="#0284C7")
                            .encode(
                                x="Date:T",
                                y="Price:Q",
                                opacity=alt.condition(shared_hover, alt.value(1), alt.value(0)),
                                tooltip=[
                                    alt.Tooltip("Date:T", title="日期", format="%Y-%m-%d"),
                                    alt.Tooltip("Price:Q", title=f"{b_choice} 收盤", format=",.2f"),
                                    alt.Tooltip("Idx_Drawdown:Q", title="該指數距前高回檔比例(%)", format="+.2f"),
                                    alt.Tooltip("CNN_Tip:N", title="CNN恐慌度(越高越恐慌, ≥75)"),
                                    alt.Tooltip("VIX_Tip:N", title="VIX恐慌度(越高越恐慌, ≥30)"),
                                    alt.Tooltip("AAII_Tip:N", title="AAII看空%(越高越恐慌, ≥50%)"),
                                    alt.Tooltip("Ext_Tag:N", title="區間高低點標記"),
                                ],
                            )
                        )
                        b_rules = (
                            alt.Chart(b_df)
                            .mark_rule(color="#94A3B8", strokeDash=[3, 3])
                            .encode(x="Date:T")
                            .transform_filter(shared_hover)
                        )
                        bot_chart = alt.layer(b_area, lit_pts, ext_rings, b_selectors, b_hover_pt, b_rules).properties(
                            height=250
                        )

                        if top_chart is not None:
                            merged_chart = (
                                alt.vconcat(top_chart, bot_chart, spacing=14)
                                .resolve_scale(x="shared")
                                .interactive(bind_y=False)
                            )
                            st.altair_chart(merged_chart, use_container_width=True)
                            if show_t1_caption:
                                st.caption(t["bench_caption"])
                            st.session_state["t1_vconcat_rendered"] = True
                        else:
                            st.altair_chart(bot_chart.interactive(bind_y=False), use_container_width=True)
                            if show_t1_caption:
                                st.caption(t["bench_caption"])
                    else:
                        st.info(t["bench_pending"])
                else:
                    st.info(t["bench_pending"])

            if not st.session_state.pop("t1_vconcat_rendered", False) and top_chart is not None:
                st.altair_chart(top_chart.interactive(bind_y=False), use_container_width=True)
                if show_t1_caption:
                    st.caption(t["chart_caption"])

    # =========================================================================
    # TAB 2: 恐慌指數二階思考
    # =========================================================================
    with tab2:
        st.subheader(t["so_title"])
        st.caption(t["so_subtitle"])
        st.info(t["so_contrast_banner"])

        col_idx, col_win, col_gap, col_hold = st.columns([1.0, 1.1, 1.35, 1.25])
        with col_idx:
            so_idx = st.selectbox(
                t["so_index_prompt"],
                options=["SP500", "NDX"],
                format_func=lambda k: t["so_index_opts"][k],
                index=0,
            )
        with col_win:
            so_win_key = st.selectbox(
                "觀察時間視窗（Window）：",
                options=[x[0] for x in SO_WINDOW_OPTIONS],
                format_func=lambda k: next(f"{x[0]} — {x[2]}" for x in SO_WINDOW_OPTIONS if x[0] == k),
                index=1,
            )
        with col_gap:
            so_gap_days = st.selectbox(
                "第二波追蹤距離上限（自搶進日隔天起算）：",
                options=[x[0] for x in SO_GAP_OPTIONS],
                format_func=lambda k: next(x[1] for x in SO_GAP_OPTIONS if x[0] == k),
                index=2,
            )
        with col_hold:
            so_hold_days = st.selectbox(
                "二階燈號進場後持有週期：",
                options=[x[0] for x in SO_HOLD_OPTIONS],
                format_func=lambda k: next(x[1] for x in SO_HOLD_OPTIONS if x[0] == k),
                index=2,
            )

        so_full = build_second_order_series(df, price_col=so_idx, max_gap_days=so_gap_days, lang=lang)
        if so_full.empty:
            st.warning(t["bench_pending"])
        else:
            so_sub = filter_df_by_range(so_full, so_win_key)
            if so_sub.empty:
                so_sub = so_full.tail(126).copy()

            latest_row = so_sub.iloc[-1]
            curr_code = latest_row["SO_Code"]
            curr_lbl = latest_row["SO_Label"]
            curr_rsn = latest_row["SO_Reason"]
            curr_price = float(latest_row["Price"])
            w1_low_val = latest_row["W1_Low"]
            anchor_dt_val = latest_row["Anchor_Date"]

            badge_styles = {
                "W1_PANIC": ("#FEE2E2", "#7F1D1D", "#FCA5A5"),
                "W2_BREAK": ("#FFEDD5", "#7C2D12", "#FDBA74"),
                "W2_HOLD": ("#FEF9C3", "#713F12", "#FDE047"),
                "DORMANT": (bg_card, text_main, border_col),
            }
            b_bg, b_fg, b_bd = badge_styles.get(curr_code, (bg_card, text_main, border_col))
            w1_ref_txt = (
                f" ｜ 第一波低點參考：<b>{w1_low_val:,.2f}</b>（搶進錨點 Day 0：{anchor_dt_val}）"
                if pd.notna(w1_low_val)
                else ""
            )

            st.markdown(
                f"""
                <div style="background:{b_bg}; color:{b_fg}; border:1.5px solid {b_bd}; border-radius:16px; padding:18px 22px; margin:8px 0 16px 0;">
                    <div style="font-size:0.95em; font-weight:700;">🎯 最新交易日（{latest_row['Date'].strftime('%Y-%m-%d')}）二階狀態｜{so_idx} 收盤 {curr_price:,.2f}{w1_ref_txt}</div>
                    <div style="font-size:1.75em; font-weight:900; margin:6px 0;">{curr_lbl}</div>
                    <div style="font-size:0.95em; line-height:1.55;">{curr_rsn}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown(
                """
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap:12px; margin-bottom:16px;">
                    <div class="so-card">
                        <b>🔴 第一波恐慌（搶進日錨點）</b><br>
                        <span style="font-size:0.88em;">同時滿足「綠燈 ≥ 2 燈」且「指數下跌或處於近 10 日相對低點」，以恐慌最高峰／搶進日（Day 0）為起算錨點。</span>
                    </div>
                    <div class="so-card">
                        <b>🟠 二次恐慌探底（留心三度下跌）</b><br>
                        <span style="font-size:0.88em;">錨點隔天起至距離上限內，綠燈先降溫（< 2 燈）後再增加、且當天指數下跌並跌破第一波低點。</span>
                    </div>
                    <div class="so-card">
                        <b>🟡 二次止跌（守住第一波低點）</b><br>
                        <span style="font-size:0.88em;">錨點隔天起至距離上限內，降溫後綠燈再起且當天指數下跌，但價格成功守住第一波低點不破。</span>
                    </div>
                    <div class="so-card">
                        <b>⚪ 休眠燈（等待與觀察中）</b><br>
                        <span style="font-size:0.88em;">尚未出現雙燈＋價格弱勢第一波，或已超過設定的選擇權距離上限，視為獨立事件。</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            base_line = (
                alt.Chart(so_sub)
                .mark_line(color="#64748B", strokeWidth=2)
                .encode(
                    x=alt.X("Date:T", title=""),
                    y=alt.Y("Price:Q", title=f"{so_idx} 收盤價", scale=alt.Scale(zero=False)),
                    tooltip=[
                        alt.Tooltip("Date:T", title="日期", format="%Y-%m-%d"),
                        alt.Tooltip("Price:Q", title=so_idx, format=",.2f"),
                        alt.Tooltip("Lights_Count:Q", title="綠燈數"),
                        alt.Tooltip("SO_Label:N", title="二階燈號"),
                        alt.Tooltip("SO_Reason:N", title="判讀依據"),
                    ],
                )
            )
            active_pts = so_sub[so_sub["SO_Code"] != "DORMANT"].copy()
            pts_layer = (
                alt.Chart(active_pts)
                .mark_circle(size=78, opacity=0.92)
                .encode(
                    x="Date:T",
                    y="Price:Q",
                    color=alt.Color(
                        "SO_Code:N",
                        title="二階燈號",
                        scale=alt.Scale(
                            domain=["W1_PANIC", "W2_BREAK", "W2_HOLD"],
                            range=["#DC2626", "#F97316", "#EAB308"],
                        ),
                    ),
                    tooltip=[
                        alt.Tooltip("Date:T", title="日期", format="%Y-%m-%d"),
                        alt.Tooltip("Price:Q", title=so_idx, format=",.2f"),
                        alt.Tooltip("Lights_Count:Q", title="綠燈數"),
                        alt.Tooltip("SO_Label:N", title="二階燈號"),
                        alt.Tooltip("SO_Reason:N", title="判讀依據"),
                    ],
                )
            )
            st.altair_chart(alt.layer(base_line, pts_layer).properties(height=360).interactive(bind_y=False), use_container_width=True)

            win_lbl = next(x[2] for x in SO_WINDOW_OPTIONS if x[0] == so_win_key)
            hold_lbl = next(x[1] for x in SO_HOLD_OPTIONS if x[0] == so_hold_days)
            st.subheader(t["so_hist_header"].format(range_lbl=win_lbl, horizon=hold_lbl))
            stats_df = compute_second_order_stats(so_sub, hold_days=so_hold_days, lang=lang)
            st.dataframe(stats_df, use_container_width=True, hide_index=True)

            st.subheader(t["so_log_header"].format(range_lbl=win_lbl))
            recent_active = active_pts.sort_values("Date", ascending=False).head(10)
            if recent_active.empty:
                st.info("目前選定的時間視窗內尚無第一波或第二波觸發紀錄，可切換至「近 1 年」或「近 3 年」檢視歷史波段。")
            else:
                log_show = pd.DataFrame(
                    {
                        "日期": recent_active["Date"].dt.strftime("%Y-%m-%d"),
                        so_idx: recent_active["Price"].map(lambda v: f"{v:,.2f}"),
                        "綠燈數": recent_active["Lights_Count"].map(lambda v: f"{v} / 3"),
                        "二階燈號": recent_active["SO_Label"],
                        "判讀與錨點紀錄": recent_active["SO_Reason"],
                    }
                )
                st.dataframe(log_show, use_container_width=True, hide_index=True)

    # =========================================================================
    # TAB 3: 點這裡直接看結論（60 秒語音戰情室 + 圖卡下載）
    # =========================================================================
    with tab3:
        st.subheader(t["brief_title"])
        hw_126 = win_rates.get("126D", {})
        win_126 = float(hw_126.get("composite_win_rate", 0))
        sp_126 = float(hw_126.get("sp500_avg_return", 0))
        ndx_126 = float(hw_126.get("ndx_avg_return", 0))

        script_text = (
            f"大家好，歡迎收聽等燈燈美股逆向雷達快報。"
            f"今天是 {updated_at}。"
            f"目前美股三大恐慌指標中，一共亮起了 {g_cnt} 顆逆向買點綠燈。"
            f"第一，CNN 恐慌與貪婪指數目前是 {cnn_score:.1f} 分，屬於 {cnn_lvl}。"
            f"第二，CBOE VIX 波動率指數收在 {vix_val:.2f}，屬於 {vix_lvl}。"
            f"第三，AAII 散戶看空比例為 {aaii_bear:.1f}%，屬於 {aaii_lvl}。"
            f"綜合歷史實證回測，在目前的情緒條件下，未來 6 個月的歷史上漲勝率為 {win_126:.1f}%，"
            f"S&P 500 平均報酬為 {sp_126:+.2f}%。以上為行為財務學研究分享，非投資建議。"
        )

        st.markdown(
            f"""
            <div class="metric-card">
                <div style="font-size:0.88em; font-weight:700; color:#2563EB;">{t['brief_audio_badge']}</div>
                <h4 style="margin-top:6px;">{t['brief_audio_title']}</h4>
                <div class="metric-sub">{t['brief_audio_sub']}</div>
                <div style="font-weight:800; margin-top:10px; font-size:1.05em;">{t['brief_audio_lead'].format(g_cnt=g_cnt, win_126=win_126)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if os.path.exists(AUDIO_PATH) and os.path.getsize(AUDIO_PATH) > 512:
            with open(AUDIO_PATH, "rb") as af:
                st.audio(af.read(), format="audio/mp3")
        else:
            fallback_mp3 = generate_fallback_brief_audio(script_text)
            if fallback_mp3:
                st.audio(fallback_mp3, format="audio/mp3")
            else:
                st.info(t["brief_audio_pending"])
                st.write(script_text)

        png_bytes = generate_summary_card_png(
            updated_at=updated_at,
            g_cnt=g_cnt,
            win_126=win_126,
            cnn_score=cnn_score,
            cnn_lvl=cnn_lvl,
            vix_val=vix_val,
            vix_lvl=vix_lvl,
            aaii_bear=aaii_bear,
            aaii_lvl=aaii_lvl,
            sp_ret_126=sp_126,
            ndx_ret_126=ndx_126,
            drawdown_pct=drawdown_pct,
        )
        col_dl, col_txt = st.columns([1, 1.2])
        with col_dl:
            st.download_button(
                t["brief_download_btn"],
                data=png_bytes,
                file_name=f"us_fear_radar_{datetime.date.today().strftime('%Y%m%d')}.png",
                mime="image/png",
                use_container_width=True,
            )
            st.image(png_bytes, use_container_width=True)
        with col_txt:
            st.markdown(f"#### {t['brief_copy_title']}")
            share_post = (
                f"別猜了！今天美股「逆向買點綠燈」亮了 {g_cnt} / 3 顆 🚦\n\n"
                f"📊 歷史相似恐慌條件下，未來 6 個月上漲勝率：{win_126:.1f}%\n"
                f"• CNN 恐慌與貪婪指數：{cnn_score:.1f}（{cnn_lvl}）\n"
                f"• CBOE VIX 波動率：{vix_val:.2f}（{vix_lvl}）\n"
                f"• AAII 散戶看空比例：{aaii_bear:.1f}%（{aaii_lvl}）\n\n"
                f"🎧 60 秒語音戰情室與完整二階思考雷達：\n{APP_BRIEF_URL}\n"
                f"（行為財務學實證研究工具，非投資建議）"
            )
            st.text_area("Share text", value=share_post, height=280, label_visibility="collapsed")

    # =========================================================================
    # TAB 4: 學術理論基礎與參考文獻
    # =========================================================================
    with tab4:
        st.markdown(t["academic_md"])
        st.divider()
        st.subheader(t["so_acad_section_title"])
        st.caption(t["so_acad_section_sub"])
        st.markdown(
            """
            - **H1（反身性與二次探底假說，Soros, 1987；Kaminski & Lo, 2014）**：當第一波恐慌高點（Day 0）吸引逆向買盤進場後，若在避險期限內情緒降溫後再度回升且價格跌破第一波低點（🟠 二次恐慌探底），首波搶反彈者的停損賣壓易引發進一步下探。
            - **H2（二次止跌與賣壓耗盡假說，Kahneman & Tversky, 1979；Whaley, 2009）**：若第二波情緒回升且價格回測時成功守住第一波低點（🟡 二次止跌），代表低檔承接買盤有效吸收籌碼，後續中期正報酬機率顯著提升。
            - **H3（選擇權避險期限結構假說，Bollen & Whaley, 2004；Ni et al., 2005）**：機構與做市商在第一波恐慌高點建立之保護性賣權存續期間（5 / 21 / 42 / 63 交易日），構成觀察二次回測是否仍處於同一輪避險循環的天然時間邊界。
            """
        )


if __name__ == "__main__":
    main()
