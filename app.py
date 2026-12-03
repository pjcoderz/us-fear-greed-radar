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

# 既有「恐慌指數」匿名 5 點量表 Google Form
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

# 新增「恐慌指數二階思考」獨立 Google Sheet / Form（先留空預留，建好後填入）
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
        "card1_ext": "極端值：最低 {min_v:.1f} / 最高 {max_v:.1f}（目前恐慌百分位 {pct:.0f}%）",
        "card2_title": "2. CBOE VIX 波動率恐慌指數",
        "card2_sub": "前日收盤：{prev}（門檻 ≥ 30 亮綠燈）<br>單指標歷史勝率：<b>{win}%</b>",
        "card2_ext": "極端值：最低 {min_v:.2f} / 最高 {max_v:.2f}（目前恐慌百分位 {pct:.0f}%）",
        "card3_title": "3. AAII 散戶看空比例 ({date})",
        "card3_sub": "看多 {bull}% / 中立 {neut}%（多空差 {spread}%）<br>散戶極端看空加權：<b>+{bonus}%</b>",
        "card3_ext": "極端值：最低 {min_v:.1f}% / 最高 {max_v:.1f}%（目前看空百分位 {pct:.0f}%）",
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
            "3M": "近 3 個月",
            "6M": "近 6 個月",
            "1Y": "近 1 年",
            "3Y": "近 3 年",
            "5Y": "近 5 年",
            "2011+": "2011 年至今",
            "ALL": "全部歷史",
        },
        "chart_caption": (
            "同向門檻解讀：三條線皆為「越高＝越恐慌」，紅色虛線（100%）為逆向買點綠燈門檻"
            "（CNN_Fear ≥ 75 即原 CNN ≤ 25；VIX ≥ 30；AAII_Bearish ≥ 50%）。指標尚未發展或缺漏期間直接留白；"
            "滑鼠移過或手指點選任一日期，十字準星 Tooltip 會同步顯示該日「S&P 500 距前高回檔比例」。"
        ),
        "bench_expander": "📉 點開平行大盤價格走勢對照（S&P 500 / NASDAQ-100，與上方時間區間同步）",
        "bench_opts": ["S&P 500 (^GSPC)", "NASDAQ-100 (^NDX)"],
        "bench_caption": "純背景基準參考圖層（不參與情緒燈號運算），可垂直對照上方情緒未亮燈時的緩跌與三燈齊亮時的位置。",
        "bench_pending": "⏳ 平行指數收盤序列將於下一次 GitHub Actions 更新後顯示。",
        "so_title": "🧠 恐慌指數二階思考：第一波陷阱、二次恐慌與二次止跌",
        "so_subtitle": "先檢查近 20 日內是否出現雙燈／三燈恐慌背景，再檢視第一波搶反彈陷阱、二次下跌且更恐慌、二次止跌或確認轉強（嚴格 .shift(1) 防前視偏誤）。",
        "so_duality_banner": (
            "💡 <b>對照提示｜本頁的紅燈就是上一頁的綠燈，兩個指標一致——你相信第幾層思考？</b><br>"
            "上一頁看到恐慌亮綠燈時找逆向買點；這一頁反過來檢視第一波搶反彈可能變成失望性賣壓、"
            "二次下跌且更恐慌（甚至可能出現三度下跌），以及走到「二次止跌」或「確認轉強」的節奏差異。"
        ),
        "so_index_prompt": "選擇檢視標的（沿用既有資料）：",
        "so_index_opts": {"SP500": "S&P 500 (SP500)", "NDX": "NASDAQ-100 (NDX)"},
        "so_horizon_prompt": "選擇歷史驗證持有週期（預設 6 個月，可選 1 個月等）：",
        "so_range_prompt": "價格與通道圖表區間：",
        "so_states": {
            "first_wave_trap": (
                "🔴 陷阱燈 / 第一波恐慌",
                "badge-red",
                "本頁紅燈即上一頁綠燈方向：剛出現雙燈／三燈恐慌且 VIX 高位或急升，第一波搶反彈易套牢成失望性賣壓，先看是否二次下探，不盲目重壓。",
            ),
            "second_dip_panic": (
                "🟠 二次恐慌探底",
                "badge-yellow",
                "前一波亮燈後出現二次下跌（跌破近 10 日低點）且恐慌程度高於前一波，較接近情緒宣洩尾聲，但仍保留可能出現第三次下跌的警覺。",
            ),
            "second_stabilize": (
                "🟡 二次止跌",
                "badge-yellow",
                "經歷前一波亮燈與二次下探後，恐慌不再惡化且價格不再破底，進入「二次止跌」觀察與小額試探階段（仍須防範假止跌）。",
            ),
            "confirmed_reversal": (
                "🟢 確認轉強",
                "badge-green",
                "恐慌降溫且站穩前 20 日高點，結構確認轉強，依紀律跟進並設好防守。",
            ),
            "dormant": (
                "⚪ 休眠燈",
                "badge-yellow",
                "近期無雙燈／三燈恐慌背景且無二次探底或轉強訊號，維持常態觀察。",
            ),
        },
        "so_m_spot": "最新收盤價",
        "so_m_u10": "近 10 日高點 (shift 1)",
        "so_m_u20": "近 20 日高點 (shift 1)",
        "so_m_l10": "近 10 日低點 (shift 1)",
        "so_m_vix_chg": "VIX 日變動率",
        "so_hist_header": "📊 五種二階燈號歷史統計（{horizon_short} 正報酬勝率與平均報酬）",
        "so_log_header": "🕒 最近 10 筆非休眠燈號觸發紀錄",
        "so_log_cols": ["日期", "二階燈號", "收盤價", "VIX", "VIX 日變動", "往後 1 個月 (21D)", "選定週期 ({h})"],
        "so_snap_expander": "🔍 檢視目前將隨匿名投票記錄的「已檢視資料快照」",
        "brief_title": "🚦 等燈燈｜美股逆向情緒雷達快報",
        "brief_audio_badge": "🎧 60 秒語音戰情室 · 點擊 ▶ 立即收聽",
        "brief_audio_title": "🎙️ 60 秒語音戰情室｜今天美股燈亮了嗎？",
        "brief_audio_sub": "懶得看長文？直接按 ▶ 收聽今日恐慌三指標 白話解讀六個月勝率。",
        "brief_audio_lead": "今日燈號：{g_cnt} / 3 綠燈 ｜ 6 個月歷史勝率：{win_126:.1f}%",
        "brief_audio_pending": "⏳ 語音檔將於下一次 GitHub Actions 更新時自動產生，下方先為您呈現今日 1 分鐘語音播報內容：",
        "brief_download_btn": "⬇️ 一鍵下載戰情圖卡 (PNG)",
        "brief_copy_btn": "📋 一鍵複製文案與連結",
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
            "#### 2-2 恐慌指數二階思考相關文獻\n\n"
            "- **Marks, H. (2011).** *The most important thing: Uncommon sense for the thoughtful investor*. Columbia University Press.\n"
            "- **Soros, G. (1987).** *The alchemy of finance: Reading the mind of the market*. Wiley.\n"
            "- **Keynes, J. M. (1936).** *The general theory of employment, interest and money*. Macmillan.\n"
            "- **Hirshleifer, D., & Teoh, S. H. (2003).** Herd behaviour and cascading in capital markets: A review and synthesis. *European Financial Management*, *9*(1), 25–66. https://doi.org/10.1111/1468-036x.00207\n"
            "- **Kahneman, D., & Tversky, A. (1979).** Prospect theory: An analysis of decision under risk. *Econometrica*, *47*(2), 263–292. https://doi.org/10.2307/1914185\n"
            "- **Lo, A. W. (2004).** The adaptive markets hypothesis: Market efficiency from an evolutionary perspective. *The Journal of Portfolio Management*, *30*(5), 15–29. https://doi.org/10.3905/jpm.2004.442611\n"
            "- **Hamilton, J. D. (1989).** A new approach to the economic analysis of nonstationary time series and the business cycle. *Econometrica*, *57*(2), 357–384. https://doi.org/10.2307/1912559\n"
            "- **Whaley, R. E. (2009).** Understanding the VIX. *The Journal of Portfolio Management*, *35*(3), 98–105. https://doi.org/10.3905/JPM.2009.35.3.098\n"
            "- **Jegadeesh, N., & Titman, S. (1993).** Returns to buying winners and selling losers: Implications for stock market efficiency. *The Journal of Finance*, *48*(1), 65–91. https://doi.org/10.1111/j.1540-6261.1993.tb04702.x\n"
            "- **Donchian, R. D. (1957).** High percentage trading. *Commodity Year Book*（通道突破與海龜法則脈絡補充：海龜交易實驗以價格通道突破規則進行趨勢追蹤實證，建議搭配具體研究或 Donchian 通道文獻引註）。\n\n"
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
        "tab_dashboard": "📊 Live Sentiment & Win-Rate Dashboard",
        "tab_second": "🧠 Second-Order Thinking",
        "tab_brief": "⚡ Quick Takeaway & Card",
        "tab_academic": "📚 Academic Foundations & Literature",
        "horizon_prompt": "Select Forward Holding Horizon:",
        "horizons": {
            "126D": "6 Months (126 Trading Days) — Swing Benchmark",
            "252D": "1 Year (252 Trading Days) — Long-Term Mean Reversion",
            "63D": "3 Months (63 Trading Days) — Quarterly Rebound",
            "21D": "1 Month (21 Trading Days) — Short-Term Oversold",
        },
        "alert_triggered": "🚨 ≥ 90% High Win-Rate Email Alert Triggered!",
        "alert_waiting": "⏳ Fear Accumulating — Below 90% Alert Threshold",
        "win_banner_title": "🎯 {horizon} Empirical Win Rate: {status}",
        "green_lights_count": "Contrarian Green Lights: {count} / 3",
        "sample_stats": "Historical Analogous Days: <b>{samples} days</b> ｜ S&P 500 Avg Return: <b>{sp:+.2f}%</b> ｜ NASDAQ-100 Avg Return: <b>{ndx:+.2f}%</b>",
        "section_cards": "🚦 Real-Time Sentiment Indicator Signals",
        "card1_title": "1. CNN Fear & Greed Index",
        "card1_sub": "Rating: {rating} (Prev: {prev})<br>Standalone Win Rate: <b>{win}%</b>",
        "card1_ext": "Range: Min {min_v:.1f} / Max {max_v:.1f} (Fear Pct: {pct:.0f}th)",
        "card2_title": "2. CBOE VIX Volatility Index",
        "card2_sub": "Prev Close: {prev} (Green Light ≥ 30)<br>Standalone Win Rate: <b>{win}%</b>",
        "card2_ext": "Range: Min {min_v:.2f} / Max {max_v:.2f} (Fear Pct: {pct:.0f}th)",
        "card3_title": "3. AAII Retail Bearishness ({date})",
        "card3_sub": "Bullish {bull}% / Neutral {neut}% (Spread: {spread}%)<br>Extreme Bearish Bonus: <b>+{bonus}%</b>",
        "card3_ext": "Range: Min {min_v:.1f}% / Max {max_v:.1f}% (Bearish Pct: {pct:.0f}th)",
        "bearish_unit": "Bearish",
        "lights": {
            "cnn": {"green": "🟢 Extreme Fear (Buy Signal)", "yellow": "🟡 Fear Watch", "red": "🔴 Neutral / Greed"},
            "vix": {"green": "🟢 Panic Spike (Buy Signal)", "yellow": "🟡 Elevated Vol", "red": "🔴 Calm Market"},
            "aaii": {"green": "🟢 Retail Capitulation (Buy Signal)", "yellow": "🟡 Retail Bearish", "red": "🔴 Neutral / Bullish"},
        },
        "section_table": "📈 Multi-Horizon Empirical Win Rates & Forward Returns",
        "tbl_cols": ["Holding Horizon", "Composite Win Rate", "≥ 90% Alert", "CNN Win Rate", "VIX Win Rate", "AAII Bonus", "S&P 500 Avg Return", "NASDAQ-100 Avg Return", "Sample Size"],
        "yes": "✅ Yes",
        "days_unit": " days",
        "chart_header": "📈 Historical Fear Trend & Threshold Radar",
        "chart_modes": ["Daily: CNN Fear & VIX", "Weekly: CNN Fear & VIX & AAII Bearish (3-Series Weekly)"],
        "range_opts": ["3M", "6M", "1Y", "3Y", "5Y", "2011+", "ALL"],
        "range_labels": {
            "3M": "3M",
            "6M": "6M",
            "1Y": "1Y",
            "3Y": "3Y",
            "5Y": "5Y",
            "2011+": "2011+",
            "ALL": "All History",
        },
        "chart_caption": (
            "Aligned Threshold Guide: HIGHER = MORE FEAR, with 100% marking each contrarian green-light threshold"
            " (CNN_Fear ≥ 75 = raw CNN ≤ 25; VIX ≥ 30; AAII_Bearish ≥ 50%). Hover or tap any date to view crosshair values "
            "including S&P 500 drawdown from its all-time high."
        ),
        "bench_expander": "📉 Expand Parallel Index Price Chart (S&P 500 / NASDAQ-100, synced with range above)",
        "bench_opts": ["S&P 500 (^GSPC)", "NASDAQ-100 (^NDX)"],
        "bench_caption": "Pure background price reference layer (excluded from sentiment signal logic) for post-survey visual comparison.",
        "bench_pending": "⏳ Parallel index price series will appear after the next GitHub Actions run.",
        "so_title": "🧠 Second-Order Thinking: First-Wave Trap, Second Dip & Second Stabilization",
        "so_subtitle": "Checks prior 20-day 2/3-light fear context, then tracks first-wave dip trap, second dip with higher fear, second stabilization, or confirmed reversal (.shift(1)).",
        "so_duality_banner": (
            "💡 <b>Contrast Note | Red here often mirrors Green on Tab 1—which layer of thinking do you trust?</b><br>"
            "Tab 1 highlights contrarian green lights; this tab tests whether early dip-buyers face disappointment supply, "
            "a deeper second panic dip (with a possible third leg), or a second stabilization / confirmed turn."
        ),
        "so_index_prompt": "Select Index Series (Existing Data):",
        "so_index_opts": {"SP500": "S&P 500 (SP500)", "NDX": "NASDAQ-100 (NDX)"},
        "so_horizon_prompt": "Select Evaluation Horizon (Default 6M, 1M available):",
        "so_range_prompt": "Price & Channel Chart Range:",
        "so_states": {
            "first_wave_trap": ("🔴 FIRST-WAVE TRAP", "badge-red", "Mirrors Tab 1 green light: recent multi-light fear with high/rising VIX; early dip-buyers risk disappointment selling before a potential second dip."),
            "second_dip_panic": ("🟠 SECOND DIP PANIC", "badge-yellow", "Follows prior fear signal with a second price leg below 10D low and heightened fear; closer to capitulation, but a third leg remains possible."),
            "second_stabilize": ("🟡 SECOND STABILIZATION", "badge-yellow", "Fear stops worsening and price holds above recent lows after prior fear and second dip; early stabilization watch (false bottoms possible)."),
            "confirmed_reversal": ("🟢 CONFIRMED REVERSAL", "badge-green", "Fear cools (VIX < 25) with price clearing prior 20-day high."),
            "dormant": ("⚪ DORMANT", "badge-yellow", "No recent multi-light fear context or second-dip/reversal state; baseline observation."),
        },
        "so_m_spot": "Latest Close",
        "so_m_u10": "10D High (shift 1)",
        "so_m_u20": "20D High (shift 1)",
        "so_m_l10": "10D Low (shift 1)",
        "so_m_vix_chg": "VIX Daily % Chg",
        "so_hist_header": "📊 Second-Order Regime Stats ({horizon_short} Win Rate & Avg Return)",
        "so_log_header": "🕒 Last 10 Active Non-Dormant Signal Dates",
        "so_log_cols": ["Date", "Second-Order Light", "Close", "VIX", "VIX Chg", "Fwd 1M (21D)", "Selected ({h})"],
        "so_snap_expander": "🔍 Inspect 'Viewed Data Snapshot' Logged With Anonymous Survey",
        "brief_title": "🚦 Deng-Deng-Deng | US Contrarian Sentiment Brief",
        "brief_audio_badge": "🎧 60-Sec Audio War Room · Tap ▶ to Listen",
        "brief_audio_title": "🎙️ 60-Sec Audio War Room | Are Your Lights On Today?",
        "brief_audio_sub": "Skip the long read? Tap ▶ to hear today's 3 fear indicators and 6-month win rate in plain words.",
        "brief_audio_lead": "Lights Today: {g_cnt} / 3 Green ｜ 6M Historical Win Rate: {win_126:.1f}%",
        "brief_audio_pending": "⏳ Audio MP3 will be generated on the next GitHub Actions run. Here is today's 1-minute brief:",
        "brief_download_btn": "⬇️ Download Radar Card (PNG)",
        "brief_copy_btn": "📋 Copy Text & Link",
        "brief_copy_title": "📄 Editable Share Caption",
        "no_data": "⚠️ No dataset found yet. Please run Update Fear & Greed Data in GitHub Actions first.",
        "academic_md": (
            "### 1. Academic Rationale\n\n"
            "Empirical behavioral finance shows that extreme pessimism often triggers overreaction and subsequent mean reversion with positive forward return premia. "
            "This dashboard integrates implied volatility (CBOE VIX), survey-based retail sentiment (AAII), and composite market sentiment (CNN Fear & Greed).\n\n"
            "### 2. Core Academic References\n\n"
            "#### 2-1 Panic & Sentiment Index Literature\n\n"
            "- **Whaley, R. E. (2000).** The investor fear gauge. *The Journal of Portfolio Management*, *26*(3), 12–17. https://doi.org/10.3905/jpm.2000.319728\n"
            "- **Simon, D. P., & Wiggins, R. A. (2001).** S&P futures returns and contrary sentiment indicators. *Journal of Futures Markets*, *21*(5), 447–462. https://doi.org/10.1002/fut.1602\n"
            "- **Fisher, K. L., & Statman, M. (2000).** Investor sentiment and stock returns. *Financial Analysts Journal*, *56*(2), 16–23. https://doi.org/10.2469/faj.v56.n2.2340\n"
            "- **Baker, M., & Wurgler, J. (2006).** Investor sentiment and the cross-section of stock returns. *The Journal of Finance*, *61*(4), 1645–1680. https://doi.org/10.1111/j.1540-6261.2006.00885.x\n"
            "- **Da, Z., Engelberg, J., & Gao, P. (2015).** The sum of all FEARS: Investor sentiment and asset prices. *The Review of Financial Studies*, *28*(1), 1–32. https://doi.org/10.1093/rfs/hhu072\n\n"
            "#### 2-2 Second-Order Thinking & Volatility Literature\n\n"
            "- **Marks, H. (2011).** *The most important thing: Uncommon sense for the thoughtful investor*. Columbia University Press.\n"
            "- **Soros, G. (1987).** *The alchemy of finance: Reading the mind of the market*. Wiley.\n"
            "- **Keynes, J. M. (1936).** *The general theory of employment, interest and money*. Macmillan.\n"
            "- **Hirshleifer, D., & Teoh, S. H. (2003).** Herd behaviour and cascading in capital markets: A review and synthesis. *European Financial Management*, *9*(1), 25–66. https://doi.org/10.1111/1468-036x.00207\n"
            "- **Kahneman, D., & Tversky, A. (1979).** Prospect theory: An analysis of decision under risk. *Econometrica*, *47*(2), 263–292. https://doi.org/10.2307/1914185\n"
            "- **Lo, A. W. (2004).** The adaptive markets hypothesis: Market efficiency from an evolutionary perspective. *The Journal of Portfolio Management*, *30*(5), 15–29. https://doi.org/10.3905/jpm.2004.442611\n"
            "- **Hamilton, J. D. (1989).** A new approach to the economic analysis of nonstationary time series and the business cycle. *Econometrica*, *57*(2), 357–384. https://doi.org/10.2307/1912559\n"
            "- **Whaley, R. E. (2009).** Understanding the VIX. *The Journal of Portfolio Management*, *35*(3), 98–105. https://doi.org/10.3905/JPM.2009.35.3.098\n"
            "- **Jegadeesh, N., & Titman, S. (1993).** Returns to buying winners and selling losers: Implications for stock market efficiency. *The Journal of Finance*, *48*(1), 65–91. https://doi.org/10.1111/j.1540-6261.1993.tb04702.x\n"
            "- **Donchian, R. D. (1957).** High percentage trading. *Commodity Year Book* (channel breakout context alongside Turtle Trading rules).\n\n"
            "### 3. Disclaimer\n\n"
            "Built for academic research and educational illustration of behavioral finance models, not financial advice."
        ),
        "so_acad_section_title": "🧩 Second-Order Volatility & Breakout Extension: Pillars, Hypotheses & Case Studies",
        "so_acad_section_sub": "Core theoretical pillars, testable hypotheses (H1–H3), and historical episodes for behavioral research (not investment advice).",
    },
    "ja": {
        "lang_name": "日本語",
        "app_title": "📡 行動ファイナンス応用：米国株恐怖指数・実証勝率レーダー",
        "app_subtitle": "CNN Fear & Greed・CBOE VIX・AAII 個人投資家センチメントを統合した逆張り実証分析システム",
        "settings_header": "⚙️ システム設定 (Settings)",
        "theme_label": "🎨 背景テーマ",
        "themes": ["アイボリー", "ピュアホワイト", "ダークモード"],
        "font_label": "🔠 フォントサイズ (px)",
        "sidebar_note": "行動ファイナンスにおける投資家心理とリターン反転の実証研究を自動モニタリングツールとして実装しています。",
        "contact_header": "📬 プロジェクト・学術情報",
        "github_btn": "💻 GitHub リポジトリ",
        "contact_btn": "✉️ 作成者に連絡（フィードバック）",
        "contact_desc": "行動ファイナンスと投資心理の学術・教育向けダッシュボードです（開発者：pjcoderz）。",
        "meta_line": "最終更新：{updated} ｜ 累計訪問者数：{visitors:,} ｜ メール通知閾値：≥ {threshold}%",
        "tab_dashboard": "📊 リアルタイム指標・勝率ダッシュボード",
        "tab_second": "🧠 恐怖指数二階思考",
        "tab_brief": "⚡ 結論だけすぐ見る",
        "tab_academic": "📚 学術的根拠・参考文献",
        "horizon_prompt": "実証バックテストの保有期間を選択：",
        "horizons": {
            "126D": "6ヶ月 (126営業日) — 中期スイング基準",
            "252D": "1年 (252営業日) — 長期平均回帰",
            "63D": "3ヶ月 (63営業日) — 四半期リバウンド",
            "21D": "1ヶ月 (21営業日) — 短期売られすぎ",
        },
        "alert_triggered": "🚨 勝率90%以上の高勝率アラート条件を達成しました！",
        "alert_waiting": "⏳ 恐怖心理の蓄積中（90%通知閾値未満）",
        "win_banner_title": "🎯 {horizon} 歴史的実証勝率：{status}",
        "green_lights_count": "逆張り買いシグナル点灯数：{count} / 3 灯",
        "sample_stats": "過去の類似条件サンプル：<b>{samples} 営業日</b> ｜ S&P 500 平均リターン：<b>{sp:+.2f}%</b> ｜ NASDAQ-100 平均リターン：<b>{ndx:+.2f}%</b>",
        "section_cards": "🚦 三大市場センチメント指標シグナル",
        "card1_title": "1. CNN 恐怖と強欲指数",
        "card1_sub": "評価：{rating}（前日 {prev}）<br>単独指標の歴史的勝率：<b>{win}%</b>",
        "card1_ext": "極値：最小 {min_v:.1f} / 最大 {max_v:.1f}（現在恐怖パーセンタイル {pct:.0f}%）",
        "card2_title": "2. CBOE VIX 恐怖指数",
        "card2_sub": "前日終値：{prev}（閾値 ≥ 30 で緑点灯）<br>単独指標の歴史的勝率：<b>{win}%</b>",
        "card2_ext": "極値：最小 {min_v:.2f} / 最大 {max_v:.2f}（現在恐怖パーセンタイル {pct:.0f}%）",
        "card3_title": "3. AAII 個人投資家弱気比率 ({date})",
        "card3_sub": "強気 {bull}% / 中立 {neut}%（強弱スプレッド {spread}%）<br>極端な弱気補正：<b>+{bonus}%</b>",
        "card3_ext": "極値：最小 {min_v:.1f}% / 最大 {max_v:.1f}%（現在弱気パーセンタイル {pct:.0f}%）",
        "bearish_unit": "弱気",
        "lights": {
            "cnn": {"green": "🟢 極度の恐怖 (買い点灯)", "yellow": "🟡 恐怖警戒", "red": "🔴 中立・強欲"},
            "vix": {"green": "🟢 パニック急騰 (買い点灯)", "yellow": "🟡 ボラティリティ上昇", "red": "🔴 市場安定"},
            "aaii": {"green": "🟢 個人投資家総悲観 (買い点灯)", "yellow": "🟡 弱気優勢", "red": "🔴 強気・中立"},
        },
        "section_table": "📈 保有期間別・実証勝率および平均リターン比較表",
        "tbl_cols": ["保有期間", "総合勝率", "90%警報", "CNN勝率", "VIX勝率", "AAII補正", "S&P 500 平均リターン", "NASDAQ-100 平均リターン", "サンプル数"],
        "yes": "✅ 達成",
        "days_unit": " 日",
        "chart_header": "📈 過去の恐怖トレンド・閾値レーダー",
        "chart_modes": ["日足：CNN恐怖度 & VIX", "週足：CNN恐怖度 & VIX & AAII弱気（週次3指標同框）"],
        "range_opts": ["3M", "6M", "1Y", "3Y", "5Y", "2011+", "ALL"],
        "range_labels": {
            "3M": "3ヶ月",
            "6M": "6ヶ月",
            "1Y": "1年",
            "3Y": "3年",
            "5Y": "5年",
            "2011+": "2011年〜",
            "ALL": "全期間",
        },
        "chart_caption": (
            "同向閾値の見方：全指標を「高いほど恐怖」に統一し、100%ラインを逆張り買い点灯基準としました。"
            "ホバーまたはタップで十字線とともに「S&P 500 高値からの下落率」も確認できます。"
        ),
        "bench_expander": "📉 平行株価チャートを開く（S&P 500 / NASDAQ-100・上の表示期間と連動）",
        "bench_opts": ["S&P 500 (^GSPC)", "NASDAQ-100 (^NDX)"],
        "bench_caption": "センチメント判定には含めない純粋な背景参照チャートです。",
        "bench_pending": "⏳ 次回の GitHub Actions 実行後に平行株価データが表示されます。",
        "so_title": "🧠 恐怖指数二階思考：第一波トラップ・二次下落・二次底打ち",
        "so_subtitle": "直近20日の2/3灯背景を確認した上で、第一波トラップ、二次下落かつ恐怖増大、二次底打ち、確認反転を判定します（.shift(1)）。",
        "so_duality_banner": (
            "💡 <b>対照ヒント｜本ページの赤ランプは前ページの緑ランプに対応します——何層目の思考を信じますか？</b><br>"
            "前ページは逆張り買い点灯を示し、本ページは第一波の失望売り、二次下落（三番底の可能性含む）、二次底打ち・反転確認を見ます。"
        ),
        "so_index_prompt": "対象指数を選択（既存データ）：",
        "so_index_opts": {"SP500": "S&P 500 (SP500)", "NDX": "NASDAQ-100 (NDX)"},
        "so_horizon_prompt": "検証保有期間を選択（標準6ヶ月・1ヶ月も選択可）：",
        "so_range_prompt": "二階思考の表示期間：",
        "so_states": {
            "first_wave_trap": ("🔴 トラップ灯 / 第一波恐怖", "badge-red", "前ページの緑ランプ側：恐怖初動・高VIX局面。第一波の飛びつき買いは失望売りに変わりやすく、二次下落を確認したい段階。"),
            "second_dip_panic": ("🟠 二次恐怖探底", "badge-yellow", "先行点灯後の二次下落（10日安値割れ）かつ恐怖増大。底打ちに近づきつつも三番底の可能性に警戒。"),
            "second_stabilize": ("🟡 二次底打ち（二次止跌）", "badge-yellow", "恐怖悪化が止まり安値割れも回避。二次底打ちの観察・打診段階（ダマシ底にも注意）。"),
            "confirmed_reversal": ("🟢 確認反転", "badge-green", "恐怖低下（VIX 25未満）と20日高値超えを確認した局面。"),
            "dormant": ("⚪ 休眠灯", "badge-yellow", "直近の恐怖背景や二次下落・反転条件に該当しない通常観察局面。"),
        },
        "so_m_spot": "最新終値",
        "so_m_u10": "10日高値 (shift 1)",
        "so_m_u20": "20日高値 (shift 1)",
        "so_m_l10": "10日安値 (shift 1)",
        "so_m_vix_chg": "VIX 前日比",
        "so_hist_header": "📊 二階ランプ別・過去実績（{horizon_short} 勝率・平均リターン）",
        "so_log_header": "🕒 直近10回の非休眠ランプ発生日",
        "so_log_cols": ["日付", "二階ランプ", "終値", "VIX", "VIX変化率", "1ヶ月後 (21D)", "選択期間 ({h})"],
        "so_snap_expander": "🔍 匿名回答とともに記録される「閲覧データスナップショット」を確認",
        "brief_title": "🚦 等燈燈｜米国株逆張りセンチメント速報",
        "brief_audio_badge": "🎧 60秒音声ブリーフィング · ▶ で今すぐ再生",
        "brief_audio_title": "🎙️ 60秒音声ブリーフィング｜今日のランプは点灯した？",
        "brief_audio_sub": "長文はスキップ？▶ を押して恐怖3指標と6ヶ月勝率をわかりやすく聴く。",
        "brief_audio_lead": "本日の点灯：{g_cnt} / 3 緑ランプ ｜ 6ヶ月実証勝率：{win_126:.1f}%",
        "brief_audio_pending": "⏳ 次回の GitHub Actions 実行後に音声 MP3 が生成されます。",
        "brief_download_btn": "⬇️ 戦情カード (PNG) をダウンロード",
        "brief_copy_btn": "📋 テキストとURLをコピー",
        "brief_copy_title": "📄 SNS投稿用テキスト",
        "no_data": "⚠️ データファイルが未生成です。先に GitHub Actions から Update Fear & Greed Data を実行してください。",
        "academic_md": (
            "### 1. 研究背景と設計コンセプト\n\n"
            "行動ファイナンスの実証研究では、極度の悲観局面で市場が過剰反応を起こし、その後の数ヶ月から1年にかけて平均回帰と正のリターンプレミアムが生じることが示されています。"
            "本システムはインプライド・ボラティリティ（VIX）、個人投資家サーベイ（AAII）、複合市場センチメント（CNN Fear & Greed）を統合しています。\n\n"
            "### 2. 主要学術参考文献\n\n"
            "#### 2-1 恐慌指数関連文献\n\n"
            "- **Whaley, R. E. (2000).** The investor fear gauge. *The Journal of Portfolio Management*, *26*(3), 12–17. https://doi.org/10.3905/jpm.2000.319728\n"
            "- **Simon, D. P., & Wiggins, R. A. (2001).** S&P futures returns and contrary sentiment indicators. *Journal of Futures Markets*, *21*(5), 447–462. https://doi.org/10.1002/fut.1602\n"
            "- **Fisher, K. L., & Statman, M. (2000).** Investor sentiment and stock returns. *Financial Analysts Journal*, *56*(2), 16–23. https://doi.org/10.2469/faj.v56.n2.2340\n"
            "- **Baker, M., & Wurgler, J. (2006).** Investor sentiment and the cross-section of stock returns. *The Journal of Finance*, *61*(4), 1645–1680. https://doi.org/10.1111/j.1540-6261.2006.00885.x\n"
            "- **Da, Z., Engelberg, J., & Gao, P. (2015).** The sum of all FEARS: Investor sentiment and asset prices. *The Review of Financial Studies*, *28*(1), 1–32. https://doi.org/10.1093/rfs/hhu072\n\n"
            "#### 2-2 恐慌指数二階思考関連文献\n\n"
            "- **Marks, H. (2011).** *The most important thing: Uncommon sense for the thoughtful investor*. Columbia University Press.\n"
            "- **Soros, G. (1987).** *The alchemy of finance: Reading the mind of the market*. Wiley.\n"
            "- **Keynes, J. M. (1936).** *The general theory of employment, interest and money*. Macmillan.\n"
            "- **Hirshleifer, D., & Teoh, S. H. (2003).** Herd behaviour and cascading in capital markets: A review and synthesis. *European Financial Management*, *9*(1), 25–66. https://doi.org/10.1111/1468-036x.00207\n"
            "- **Kahneman, D., & Tversky, A. (1979).** Prospect theory: An analysis of decision under risk. *Econometrica*, *47*(2), 263–292. https://doi.org/10.2307/1914185\n"
            "- **Lo, A. W. (2004).** The adaptive markets hypothesis: Market efficiency from an evolutionary perspective. *The Journal of Portfolio Management*, *30*(5), 15–29. https://doi.org/10.3905/jpm.2004.442611\n"
            "- **Hamilton, J. D. (1989).** A new approach to the economic analysis of nonstationary time series and the business cycle. *Econometrica*, *57*(2), 357–384. https://doi.org/10.2307/1912559\n"
            "- **Whaley, R. E. (2009).** Understanding the VIX. *The Journal of Portfolio Management*, *35*(3), 98–105. https://doi.org/10.3905/JPM.2009.35.3.098\n"
            "- **Jegadeesh, N., & Titman, S. (1993).** Returns to buying winners and selling losers: Implications for stock market efficiency. *The Journal of Finance*, *48*(1), 65–91. https://doi.org/10.1111/j.1540-6261.1993.tb04702.x\n"
            "- **Donchian, R. D. (1957).** High percentage trading. *Commodity Year Book*（通道突破と海龜法則脈絡補充：海龜交易実験以價格通道突破規則進行趨勢追蹤實證）。\n\n"
            "### 3. 免責事項\n\n"
            "本アプリケーションは行動ファイナンスの実証モデルを学ぶための学術・教育用途であり、投資助言ではありません。"
        ),
        "so_acad_section_title": "🧩 二階思考・ボラティリティ構造拡張：四大理論・仮説・歴史事例",
        "so_acad_section_sub": "二階思考とブレイクアウト分析の主要理論、検証仮説（H1〜H3）、歴史的事例です（投資助言ではありません）。",
    },
}


def update_visitor_counter():
    os.makedirs("data", exist_ok=True)
    if "counted" not in st.session_state:
        count = 1000
        if os.path.exists(COUNTER_PATH):
            try:
                with open(COUNTER_PATH, "r", encoding="utf-8") as f:
                    count = int(f.read().strip())
            except Exception:
                count = 1000
        count += 1
        with open(COUNTER_PATH, "w", encoding="utf-8") as f:
            f.write(str(count))
        st.session_state["counted"] = True
        st.session_state["visitor_count"] = count
    return st.session_state.get("visitor_count", 1001)


def compute_extremes_summary(df_hist, cnn_val, vix_val, aaii_val):
    summary = {
        "cnn": {"min_v": float(cnn_val), "max_v": float(cnn_val), "pct": 50.0},
        "vix": {"min_v": float(vix_val), "max_v": float(vix_val), "pct": 50.0},
        "aaii": {"min_v": float(aaii_val), "max_v": float(aaii_val), "pct": 50.0},
    }
    if df_hist is None or df_hist.empty:
        return summary

    if "CNN_FG" in df_hist.columns:
        s_cnn = pd.to_numeric(df_hist["CNN_FG"], errors="coerce").dropna()
        if not s_cnn.empty:
            summary["cnn"]["min_v"] = float(s_cnn.min())
            summary["cnn"]["max_v"] = float(s_cnn.max())
            summary["cnn"]["pct"] = float((s_cnn <= float(cnn_val)).mean() * 100.0)

    if "VIX" in df_hist.columns:
        s_vix = pd.to_numeric(df_hist["VIX"], errors="coerce").dropna()
        if not s_vix.empty:
            summary["vix"]["min_v"] = float(s_vix.min())
            summary["vix"]["max_v"] = float(s_vix.max())
            summary["vix"]["pct"] = float((s_vix <= float(vix_val)).mean() * 100.0)

    if "AAII_Bearish" in df_hist.columns:
        s_aaii = pd.to_numeric(df_hist["AAII_Bearish"], errors="coerce").dropna()
        if not s_aaii.empty:
            summary["aaii"]["min_v"] = float(s_aaii.min())
            summary["aaii"]["max_v"] = float(s_aaii.max())
            summary["aaii"]["pct"] = float((s_aaii <= float(aaii_val)).mean() * 100.0)

    return summary


def compute_second_order_frame(df_hist, col_name="SP500"):
    """
    先檢查近 20 日內是否出現第一頁雙燈/三燈恐慌背景，再判斷：
    - first_wave_trap（陷阱燈 / 第一波恐慌）
    - second_dip_panic（二次恐慌探底，含保留三度下跌警覺）
    - second_stabilize（二次止跌）
    - confirmed_reversal（確認轉強）
    - dormant（休眠燈）
    所有高低點基準皆以 .shift(1) 避免前視偏誤。
    """
    if df_hist is None or df_hist.empty or col_name not in df_hist.columns:
        return pd.DataFrame()

    price = pd.to_numeric(df_hist[col_name], errors="coerce")
    vix = pd.to_numeric(df_hist.get("VIX", pd.Series(index=df_hist.index, dtype=float)), errors="coerce")
    cnn = pd.to_numeric(df_hist.get("CNN_FG", pd.Series(index=df_hist.index, dtype=float)), errors="coerce")
    aaii = pd.to_numeric(df_hist.get("AAII_Bearish", pd.Series(index=df_hist.index, dtype=float)), errors="coerce")

    g_cnn = (cnn <= 25.0).astype(int)
    g_vix = (vix >= 30.0).astype(int)
    g_aaii = (aaii >= 50.0).astype(int)
    green_cnt = g_cnn + g_vix + g_aaii
    has_prior_signal = (green_cnt.rolling(20, min_periods=1).max() >= 2) | (vix.rolling(20, min_periods=1).max() >= 28.0)

    out = pd.DataFrame(index=df_hist.index)
    out["Close"] = price
    out["VIX"] = vix
    out["Upper_10"] = price.rolling(10).max().shift(1)
    out["Upper_20"] = price.rolling(20).max().shift(1)
    out["Lower_10"] = price.rolling(10).min().shift(1)
    out["VIX_Pct_Chg"] = vix.pct_change()
    out["Prior_Panic_OK"] = has_prior_signal

    for code, days in [("21D", 21), ("63D", 63), ("126D", 126), ("252D", 252)]:
        out[f"Fwd_{code}"] = (price.shift(-days) / price - 1.0) * 100.0

    vix_prev1 = vix.shift(1)
    vix_prev2 = vix.shift(2)
    c_prev1 = price.shift(1)
    l10_prev1 = out["Lower_10"].shift(1)
    vix_max_10_prev = vix.rolling(10).max().shift(1)

    states = []
    for idx, r in out.iterrows():
        c = r["Close"]
        v = r["VIX"]
        dv = r["VIX_Pct_Chg"]
        u20 = r["Upper_20"]
        l10 = r["Lower_10"]
        prior_ok = bool(r["Prior_Panic_OK"]) if pd.notna(r["Prior_Panic_OK"]) else False

        v1 = vix_prev1.loc[idx] if idx in vix_prev1.index else np.nan
        v2 = vix_prev2.loc[idx] if idx in vix_prev2.index else np.nan
        c1 = c_prev1.loc[idx] if idx in c_prev1.index else np.nan
        l10_1 = l10_prev1.loc[idx] if idx in l10_prev1.index else np.nan
        vmax10 = vix_max_10_prev.loc[idx] if idx in vix_max_10_prev.index else np.nan

        if pd.isna(c):
            states.append("dormant")
            continue

        is_second_dip = (
            prior_ok
            and pd.notna(l10)
            and (c < l10)
            and (
                (pd.notna(v) and pd.notna(vmax10) and v >= vmax10)
                or (pd.notna(dv) and dv > 0.03)
            )
        )
        is_second_stab = (
            prior_ok
            and (not is_second_dip)
            and pd.notna(l10)
            and (c >= l10)
            and (pd.notna(c1) and pd.notna(l10_1) and c1 >= l10_1)
            and (
                (pd.notna(v) and pd.notna(v1) and v <= v1)
                or (pd.notna(v) and pd.notna(v1) and pd.notna(v2) and v < v1 and v1 < v2)
            )
            and (pd.isna(u20) or c <= u20)
        )
        is_confirmed = (
            prior_ok
            and pd.notna(u20)
            and (c > u20)
            and pd.notna(v)
            and (v < 25.0)
            and (pd.isna(dv) or dv <= 0.0)
        )
        is_first_trap = (
            prior_ok
            and (not is_second_dip)
            and (not is_second_stab)
            and (not is_confirmed)
            and (
                (pd.notna(v) and v >= 28.0)
                or (pd.notna(dv) and dv > 0.03)
            )
        )

        if is_second_dip:
            states.append("second_dip_panic")
        elif is_second_stab:
            states.append("second_stabilize")
        elif is_confirmed:
            states.append("confirmed_reversal")
        elif is_first_trap:
            states.append("first_wave_trap")
        else:
            states.append("dormant")

    out["State"] = states
    return out.dropna(subset=["Close"])


def load_cjk_font(size):
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJKtc-Bold.otf",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "C:/Windows/Fonts/msjhbd.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_dengdengdeng_chime_wav(wav_path):
    """合成開頭清脆『登、登、登』三連音提示音效"""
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
    sp_dd = payload.get("sp500", {}).get("drawdown_pct", 0.0)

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


@st.cache_data(show_spinner=False)
def synthesize_brief_audio_bytes(date_key, g_cnt, cnn_lvl, vix_lvl, aaii_lvl, cnn_val, vix_val, aaii_val, win_126, sp_avg, sp_dd):
    """前端即時合成（登、登、登 ＋ 主講稿 ＋ 快速警語）MP3 位元組"""
    try:
        import edge_tts

        dummy_payload = {
            "lights": {"green_count": g_cnt, "cnn_level": cnn_lvl, "vix_level": vix_lvl, "aaii_level": aaii_lvl},
            "cnn": {"score": cnn_val},
            "vix": {"vix": vix_val},
            "aaii": {"bearish": aaii_val},
            "win_rates": {"126D": {"final_win_rate": win_126, "sp_avg_ret": sp_avg}},
            "sp500": {"drawdown_pct": sp_dd},
        }
        main_script, disclaimer_script = build_brief_scripts(dummy_payload)

        with tempfile.TemporaryDirectory() as tmpdir:
            chime_wav = os.path.join(tmpdir, "chime.wav")
            main_mp3 = os.path.join(tmpdir, "main.mp3")
            disc_mp3 = os.path.join(tmpdir, "disclaimer.mp3")
            out_mp3 = os.path.join(tmpdir, "out.mp3")
            build_dengdengdeng_chime_wav(chime_wav)

            async def _run_tts():
                comm_main = edge_tts.Communicate(main_script, voice="zh-TW-HsiaoChenNeural", rate="+4%")
                await comm_main.save(main_mp3)
                comm_disc = edge_tts.Communicate(disclaimer_script, voice="zh-TW-HsiaoChenNeural", rate="+28%")
                await comm_disc.save(disc_mp3)

            asyncio.run(_run_tts())

            if not os.path.exists(main_mp3) or os.path.getsize(main_mp3) == 0:
                return None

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
                    out_mp3,
                ]
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                merged_ok = (res.returncode == 0 and os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 1000)

            target_path = out_mp3 if merged_ok else main_mp3
            with open(target_path, "rb") as f:
                return f.read()
    except Exception:
        pass
    return None


def generate_dengdengdeng_poster_png(data):
    """生成 3:4 (1080x1440) 米白黑框＋亮黃螢光筆記風爆款圖卡（固定鎖定 6 個月 126D）"""
    w, h = 1080, 1440
    cream_bg = "#FAF6EE"
    card_bg = "#FFFDF9"
    ink = "#111111"
    neon_yellow = "#F7FF00"
    green_pill = "#4ADE80"
    yellow_pill = "#FACC15"
    red_pill = "#F87171"

    img = Image.new("RGB", (w, h), color=cream_bg)
    draw = ImageDraw.Draw(img)

    f_pill = load_cjk_font(28)
    f_h1 = load_cjk_font(66)
    f_mega = load_cjk_font(124)
    f_sub_bold = load_cjk_font(34)
    f_status = load_cjk_font(32)
    f_card_lbl = load_cjk_font(30)
    f_card_val = load_cjk_font(62)
    f_card_tag = load_cjk_font(28)
    f_slogan = load_cjk_font(36)
    f_footer_title = load_cjk_font(32)
    f_footer_sub = load_cjk_font(25)

    cnn = data["cnn"]
    vix = data["vix"]
    aaii = data["aaii"]
    lights = data["lights"]
    stat_126 = data["win_rates"]["126D"]
    win_pct = f"{stat_126['final_win_rate']:.1f}%"
    g_cnt = lights["green_count"]
    sp_dd = data.get("sp500", {}).get("drawdown_pct", 0.0)
    date_only = str(data.get("updated_at", "")).split(" ")[0]

    top_text = f"等燈燈｜美股逆向情緒雷達 · 日期 {date_only}"
    tb = draw.textbbox((0, 0), top_text, font=f_pill)
    tw = tb[2] - tb[0]
    pill_w = tw + 68
    pill_x0 = (w - pill_w) // 2
    draw.rounded_rectangle([pill_x0, 44, pill_x0 + pill_w, 104], radius=30, fill=card_bg, outline=ink, width=4)
    draw.text((pill_x0 + 34, 56), top_text, font=f_pill, fill=ink)

    line1 = "【美股恐慌掃描】"
    line2 = f"6 個月歷史勝率 {win_pct}"

    b1 = draw.textbbox((0, 0), line1, font=f_h1)
    w1 = b1[2] - b1[0]
    x1 = (w - w1) // 2
    draw.rectangle([x1 - 16, 152, x1 + w1 + 16, 214], fill=neon_yellow)
    draw.text((x1, 134), line1, font=f_h1, fill=ink)

    b2 = draw.textbbox((0, 0), line2, font=f_h1)
    w2 = b2[2] - b2[0]
    x2 = (w - w2) // 2
    draw.rectangle([x2 - 16, 248, x2 + w2 + 16, 310], fill=neon_yellow)
    draw.text((x2, 230), line2, font=f_h1, fill=ink)

    mx0, my0, mx1, my1 = 64, 355, w - 64, 675
    draw.rounded_rectangle([mx0 + 10, my0 + 10, mx1 + 10, my1 + 10], radius=28, fill=ink)
    draw.rounded_rectangle([mx0, my0, mx1, my1], radius=28, fill=card_bg, outline=ink, width=5)

    draw.text((112, 388), win_pct, font=f_mega, fill=ink)
    draw.text((185, 558), "6 個月歷史勝率", font=f_sub_bold, fill=ink)

    status_map = {
        0: ("情緒冷靜：0 / 3 綠燈", "#E5E7EB"),
        1: ("警戒累積：1 / 3 綠燈", neon_yellow),
        2: ("雙燈警戒：2 / 3 綠燈", yellow_pill),
        3: ("三燈齊亮：3 / 3 綠燈", green_pill),
    }
    st_text, st_bg = status_map.get(g_cnt, ("警戒累積：1 / 3 綠燈", neon_yellow))
    sb = draw.textbbox((0, 0), st_text, font=f_status)
    sw = sb[2] - sb[0] + 64
    sx0 = mx1 - 44 - sw
    draw.rounded_rectangle([sx0, 415, mx1 - 44, 488], radius=36, fill=st_bg, outline=ink, width=4)
    draw.ellipse([sx0 + 22, 439, sx0 + 46, 463], fill=green_pill if g_cnt > 0 else "#9CA3AF", outline=ink, width=3)
    draw.text((sx0 + 56, 431), st_text, font=f_status, fill=ink)

    dd_str = f"S&P 500 距前高 {sp_dd:+.1f}%"
    db = draw.textbbox((0, 0), dd_str, font=f_sub_bold)
    draw.text((mx1 - 48 - (db[2] - db[0]), 535), dd_str, font=f_sub_bold, fill=ink)

    cnn_tag, vix_tag, aaii_tag = get_indicator_stage_labels(data)
    level_bg = {"green": green_pill, "yellow": neon_yellow, "red": red_pill}
    cards = [
        ("CNN 恐慌貪婪", f"{cnn['score']:.1f}", cnn_tag, level_bg[lights["cnn_level"]]),
        ("CBOE VIX", f"{vix['vix']:.1f}", vix_tag, level_bg[lights["vix_level"]]),
        ("AAII 散戶看空", f"{aaii['bearish']:.1f}%", aaii_tag, level_bg[lights["aaii_level"]]),
    ]

    gap = 24
    cw = (w - 128 - gap * 2) // 3
    cy0, cy1 = 710, 1055
    for idx, (c_title, c_val, c_tag, c_pill_bg) in enumerate(cards):
        cx0 = 64 + idx * (cw + gap)
        cx1 = cx0 + cw
        draw.rounded_rectangle([cx0 + 8, cy0 + 8, cx1 + 8, cy1 + 8], radius=24, fill=ink)
        draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=24, fill=card_bg, outline=ink, width=5)

        b_lbl = draw.textbbox((0, 0), c_title, font=f_card_lbl)
        draw.text((cx0 + (cw - (b_lbl[2] - b_lbl[0])) // 2, cy0 + 34), c_title, font=f_card_lbl, fill=ink)

        b_val = draw.textbbox((0, 0), c_val, font=f_card_val)
        draw.text((cx0 + (cw - (b_val[2] - b_val[0])) // 2, cy0 + 132), c_val, font=f_card_val, fill=ink)

        b_tag = draw.textbbox((0, 0), c_tag, font=f_card_tag)
        pw = (b_tag[2] - b_tag[0]) + 46
        px0 = cx0 + (cw - pw) // 2
        draw.rounded_rectangle([px0, cy0 + 250, px0 + pw, cy0 + 306], radius=28, fill=c_pill_bg, outline=ink, width=4)
        draw.text((px0 + 23, cy0 + 260), c_tag, font=f_card_tag, fill=ink)

    sy0, sy1 = 1095, 1192
    draw.rounded_rectangle([64 + 8, sy0 + 8, w - 64 + 8, sy1 + 8], radius=20, fill=ink)
    draw.rounded_rectangle([64, sy0, w - 64, sy1], radius=20, fill=neon_yellow, outline=ink, width=5)
    slogan = "新聞在賣驚嚇，數據在算機率——別猜了，等燈燈。"
    bs = draw.textbbox((0, 0), slogan, font=f_slogan)
    draw.text(((w - (bs[2] - bs[0])) // 2, sy0 + 24), slogan, font=f_slogan, fill=ink)

    fy0, fy1 = 1222, 1396
    draw.rounded_rectangle([64, fy0, w - 64, fy1], radius=20, fill=card_bg, outline=ink, width=4)

    qr = qrcode.QRCode(box_size=5, border=1)
    qr.add_data(APP_BRIEF_URL)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#111111", back_color="#FFFDF9").convert("RGB")
    qr_size = 138
    qr_img = qr_img.resize((qr_size, qr_size))
    img.paste(qr_img, (88, fy0 + (fy1 - fy0 - qr_size) // 2))

    tx_x = 88 + qr_size + 32
    draw.text((tx_x, fy0 + 24), "掃描 QR Code 或輸入短網址開啟「等燈燈」快報：", font=f_footer_title, fill=ink)
    draw.text((tx_x, fy0 + 76), APP_BRIEF_URL, font=f_footer_sub, fill=ink)
    draw.text((tx_x, fy0 + 120), "僅供行為財務學與投資情緒研究參考，非投資建議。", font=f_footer_sub, fill="#4B5563")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


def build_brief_share_text(data, lang="zh-TW"):
    cnn = data["cnn"]
    vix = data["vix"]
    aaii = data["aaii"]
    g_cnt = data["lights"]["green_count"]
    stat_126 = data["win_rates"]["126D"]
    sp_dd = data.get("sp500", {}).get("drawdown_pct", 0.0)
    date_only = str(data.get("updated_at", "")).split(" ")[0]

    if lang == "en":
        return (
            f"🚦 Deng-Deng-Deng | US Contrarian Sentiment Radar ({date_only})\n"
            f"Lights Today: {g_cnt} / 3 Green ｜ 6M Historical Win Rate: {stat_126['final_win_rate']:.1f}% (S&P 500 vs ATH: {sp_dd:+.1f}%)\n"
            f"• CNN Fear & Greed: {cnn['score']:.1f}\n"
            f"• CBOE VIX: {vix['vix']:.1f}\n"
            f"• AAII Bearish: {aaii['bearish']:.1f}%\n"
            f"👉 Listen & Download Radar Card: {APP_BRIEF_URL}\n"
            f"#BehavioralFinance #USStocks #VIX #ContrarianInvesting (Not financial advice)"
        )
    if lang == "ja":
        return (
            f"🚦 等燈燈｜米国株逆張りセンチメントレーダー（{date_only}）\n"
            f"本日の点灯：{g_cnt} / 3 緑ランプ ｜ 6ヶ月実証勝率：{stat_126['final_win_rate']:.1f}%（S&P 500 高値比 {sp_dd:+.1f}%）\n"
            f"• CNN Fear & Greed：{cnn['score']:.1f}\n"
            f"• CBOE VIX：{vix['vix']:.1f}\n"
            f"• AAII 個人投資家弱気：{aaii['bearish']:.1f}%\n"
            f"👉 音声ブリーフ＆戦情カードはこちら：{APP_BRIEF_URL}\n"
            f"#行動ファイナンス #米国株 #VIX #逆張り（投資助言ではありません）"
        )
    return (
        f"🚦 等燈燈｜美股逆向情緒雷達（{date_only}）\n"
        f"今天亮了 {g_cnt} / 3 盞綠燈｜6 個月歷史勝率：{stat_126['final_win_rate']:.1f}%（S&P 500 距前高 {sp_dd:+.1f}%）\n"
        f"• CNN 恐慌貪婪：{cnn['score']:.1f}\n"
        f"• CBOE VIX：{vix['vix']:.1f}\n"
        f"• AAII 散戶看空：{aaii['bearish']:.1f}%\n"
        f"我們不帶風向，我們分享趨勢；認同就分享，讓更多人站在你這邊。\n"
        f"👉 聽 1 分鐘語音＆下載戰情圖卡：{APP_BRIEF_URL}\n"
        f"#等燈燈 #美股 #行為財務學 #VIX #逆向投資（非投資建議）"
    )


def build_aligned_fear_chart(df_source, include_aaii=False):
    if df_source is None or df_source.empty:
        return None

    has_dd = "SP500_DD" in df_source.columns
    has_sp = "SP500" in df_source.columns

    records = []
    for idx, row in df_source.iterrows():
        dt_str = idx.strftime("%Y-%m-%d")

        if has_dd and pd.notna(row.get("SP500_DD")):
            dd_val = float(row["SP500_DD"])
            if has_sp and pd.notna(row.get("SP500")):
                sp_dd_text = f"{dd_val:+.2f}% (SP500: {float(row['SP500']):,.0f})"
            else:
                sp_dd_text = f"{dd_val:+.2f}%"
        else:
            sp_dd_text = "N/A"

        if "CNN_FG" in df_source.columns and pd.notna(row.get("CNN_FG")):
            raw_cnn = float(row["CNN_FG"])
            cnn_fear = 100.0 - raw_cnn
            records.append({
                "Date": dt_str,
                "Indicator": "CNN_Fear (100 - CNN)",
                "ThresholdPct": round((cnn_fear / 75.0) * 100.0, 1),
                "RawText": f"{raw_cnn:.1f} (Fear {cnn_fear:.1f} / 100)",
                "SP500_DD_Text": sp_dd_text,
            })
        else:
            records.append({
                "Date": dt_str,
                "Indicator": "CNN_Fear (100 - CNN)",
                "ThresholdPct": None,
                "RawText": "N/A",
                "SP500_DD_Text": sp_dd_text,
            })

        if "VIX" in df_source.columns and pd.notna(row.get("VIX")):
            raw_vix = float(row["VIX"])
            records.append({
                "Date": dt_str,
                "Indicator": "VIX",
                "ThresholdPct": round((raw_vix / 30.0) * 100.0, 1),
                "RawText": f"{raw_vix:.2f}",
                "SP500_DD_Text": sp_dd_text,
            })
        else:
            records.append({
                "Date": dt_str,
                "Indicator": "VIX",
                "ThresholdPct": None,
                "RawText": "N/A",
                "SP500_DD_Text": sp_dd_text,
            })

        if include_aaii:
            if "AAII_Bearish" in df_source.columns and pd.notna(row.get("AAII_Bearish")):
                raw_aaii = float(row["AAII_Bearish"])
                records.append({
                    "Date": dt_str,
                    "Indicator": "AAII_Bearish",
                    "ThresholdPct": round((raw_aaii / 50.0) * 100.0, 1),
                    "RawText": f"{raw_aaii:.1f}%",
                    "SP500_DD_Text": sp_dd_text,
                })
            else:
                records.append({
                    "Date": dt_str,
                    "Indicator": "AAII_Bearish",
                    "ThresholdPct": None,
                    "RawText": "N/A",
                    "SP500_DD_Text": sp_dd_text,
                })

    df_long = pd.DataFrame(records)
    if df_long["ThresholdPct"].dropna().empty:
        return None

    domain_list = ["CNN_Fear (100 - CNN)", "VIX"] + (["AAII_Bearish"] if include_aaii else [])
    range_list = ["#2563EB", "#D97706"] + (["#059669"] if include_aaii else [])

    nearest = alt.selection_point(
        nearest=True,
        on="pointerover",
        fields=["Date"],
        empty=False,
    )

    lines = (
        alt.Chart(df_long)
        .mark_line(strokeWidth=2.2)
        .encode(
            x=alt.X("Date:N", title=None, axis=alt.Axis(labelAngle=-35, tickCount=10)),
            y=alt.Y(
                "ThresholdPct:Q",
                title="Threshold Level (100% = Green Light)",
                scale=alt.Scale(domain=[0, 180], clamp=True),
            ),
            color=alt.Color(
                "Indicator:N",
                scale=alt.Scale(domain=domain_list, range=range_list),
                legend=alt.Legend(title=None, orient="top"),
            ),
        )
    )

    hover_layer = (
        alt.Chart(df_long)
        .mark_point(opacity=0, size=60)
        .encode(
            x=alt.X("Date:N"),
            y=alt.Y("ThresholdPct:Q"),
            tooltip=[
                alt.Tooltip("Date:N", title="Date"),
                alt.Tooltip("Indicator:N", title="Indicator"),
                alt.Tooltip("ThresholdPct:Q", title="Threshold %"),
                alt.Tooltip("RawText:N", title="Raw Value"),
                alt.Tooltip("SP500_DD_Text:N", title="S&P 500 vs ATH"),
            ],
        )
        .add_params(nearest)
    )

    crosshair_rule = (
        alt.Chart(df_long)
        .mark_rule(color="#64748B", strokeDash=[3, 3], strokeWidth=1.2)
        .encode(x=alt.X("Date:N"))
        .transform_filter(nearest)
    )

    active_points = (
        alt.Chart(df_long)
        .mark_circle(size=75)
        .encode(
            x=alt.X("Date:N"),
            y=alt.Y("ThresholdPct:Q"),
            color=alt.Color("Indicator:N", scale=alt.Scale(domain=domain_list, range=range_list)),
            opacity=alt.condition(nearest, alt.value(1), alt.value(0)),
        )
    )

    threshold_df = pd.DataFrame({"y": [100.0]})
    rule = (
        alt.Chart(threshold_df)
        .mark_rule(color="#DC2626", strokeDash=[5, 4], strokeWidth=2)
        .encode(y="y:Q")
    )

    return (lines + rule + crosshair_rule + active_points + hover_layer).properties(height=360)


def build_parallel_index_chart(df_source, col_name, label_name, line_color="#475569"):
    if df_source is None or df_source.empty or col_name not in df_source.columns:
        return None

    s = pd.to_numeric(df_source[col_name], errors="coerce")
    if s.dropna().empty:
        return None

    dd_s = ((s / s.cummax()) - 1.0) * 100.0
    rows = []
    for idx in df_source.index:
        dt_str = idx.strftime("%Y-%m-%d")
        val = s.loc[idx]
        dd_val = dd_s.loc[idx]
        rows.append({
            "Date": dt_str,
            "Price": round(float(val), 2) if pd.notna(val) else None,
            "DDText": f"{float(dd_val):+.2f}%" if pd.notna(dd_val) else "N/A",
        })

    df_idx = pd.DataFrame(rows)
    nearest = alt.selection_point(
        nearest=True,
        on="pointerover",
        fields=["Date"],
        empty=False,
    )

    line = (
        alt.Chart(df_idx)
        .mark_line(strokeWidth=2.0, color=line_color)
        .encode(
            x=alt.X("Date:N", title=None, axis=alt.Axis(labelAngle=-35, tickCount=10)),
            y=alt.Y("Price:Q", title=label_name, scale=alt.Scale(zero=False)),
        )
    )

    hover = (
        alt.Chart(df_idx)
        .mark_point(opacity=0, size=60)
        .encode(
            x=alt.X("Date:N"),
            y=alt.Y("Price:Q"),
            tooltip=[
                alt.Tooltip("Date:N", title="Date"),
                alt.Tooltip("Price:Q", title=label_name, format=",.2f"),
                alt.Tooltip("DDText:N", title="Drawdown vs Peak"),
            ],
        )
        .add_params(nearest)
    )

    rule = (
        alt.Chart(df_idx)
        .mark_rule(color="#64748B", strokeDash=[3, 3], strokeWidth=1.2)
        .encode(x=alt.X("Date:N"))
        .transform_filter(nearest)
    )

    dot = (
        alt.Chart(df_idx)
        .mark_circle(size=70, color=line_color)
        .encode(
            x=alt.X("Date:N"),
            y=alt.Y("Price:Q"),
            opacity=alt.condition(nearest, alt.value(1), alt.value(0)),
        )
    )

    return (line + rule + dot + hover).properties(height=250)


def render_survey_lab_block(
    *,
    container_key,
    session_voted_key,
    session_animal_key,
    selected_lang,
    data,
    cnn,
    vix,
    aaii,
    lights,
    win_rates,
    h_code,
    win_val,
    active_chart_range,
    viewed_snapshot_str,
    form_action_url,
    entry_map,
    extra_lead_note="",
):
    """可重用之 5 點量表行為研究投票區塊（支援第一分頁既有表單與二階思考獨立表單）"""
    survey_texts = {
        "zh-TW": {
            "badge": "🧪 行為實驗互動區 · 只要 10 秒",
            "title": "🗳️ 順手幫個忙：記錄您此刻的市場直覺（5 點量表）",
            "center_10s": "⏱️ 只要 <span class='sec-big'>10 秒</span>，順手留下一筆匿名研究紀錄！",
            "prompt_lead": "看完今日指標了嗎？如果這些數據對您有幫助，歡迎花 <span class='sec-big'>10 秒</span> 幫個忙填一下。",
            "invite": "💡 **您的真實反應對學術研究非常寶貴**——我們正在收集投資人看到恐慌指標與勝率後的第一直覺，完全自由參與、無需登入。",
            "pre_ethics": (
                "**研究倫理聲明（送出前請閱覽）**：本匿名調查探討檢視美股恐慌指標與歷史勝率後之「反身性」行為反應。"
                "不收集姓名、Email 或 IP，僅記錄時間戳記、當下檢視之數據快照與量表分數；採盲測設計不公開即時票數以防從眾偏誤，僅供學術探討，非投資建議。"
            ),
            "expander_label": "📜 檢視完整知情同意與資料記錄說明",
            "ethics_detail": (
                "1. **研究目的**：分別測量投資人檢視指標與歷史勝率後之「主觀情緒（1–5分）」與「操作傾向（1–5分）」。\n"
                "2. **檢視資料記錄**：為分析「看到什麼數據會產生什麼反應」，系統會一併記錄您當下檢視之指標數值、標的／週期／區間設定與狀態摘要，絕不記錄任何個人身分識別資訊。\n"
                "3. **自願與匿名**：參與完全自願，可隨時中止；資料僅儲存於研究者專屬 Google 試算表作彙整分析。\n"
                "4. **盲測防反身性**：填答後不顯示他人投票統計，避免資訊瀑布與從眾效應干擾研究效度。"
            ),
            "q1_label": "【題目一：主觀情緒感受】看到目前數據後，您此刻對美股的情緒偏向？",
            "q1_opts": {
                1: "1 分 — 極度恐慌 / 非常悲觀",
                2: "2 分 — 略感恐慌 / 偏悲觀",
                3: "3 分 — 中性平靜 / 看看聽聽（維持原狀）",
                4: "4 分 — 略感樂觀 / 偏貪婪",
                5: "5 分 — 極度樂觀 / 非常貪婪",
            },
            "q2_label": "【題目二：實際操作傾向】看到目前數據後，您接下來的資金操作傾向？",
            "q2_opts": {
                1: "1 分 — 傾向大幅減碼 / 賣出避險",
                2: "2 分 — 傾向小幅減碼 / 保守防禦",
                3: "3 分 — 按兵不動 / 觀望或堅持原本定見",
                4: "4 分 — 傾向分批試單 / 小幅逆向買進",
                5: "5 分 — 傾向積極加碼 / 大幅逆向買進",
            },
            "consent_chk": "我已閱讀上述研究倫理與資料記錄聲明，並同意以完全匿名方式參與本研究",
            "unlock_hint": "⏳ 請先點選上方兩題選項，並勾選研究倫理同意聲明，即可解鎖送出按鈕。",
            "submit": "✨ 匿名送出兩題量表",
            "unconfigured_note": "ℹ️ 此獨立分頁表單網址目前為「先留空預留」狀態；若尚未填入新表單網址，本次僅在前端完成匿名作答回饋，不會誤送出至其他表單。",
            "thank_line": "我們謝謝你 😊",
            "thank_sub": "您的匿名作答與當下檢視數據快照已記錄（採盲測設計，不公開即時統計；僅供學術探討，非投資建議）。",
        },
        "en": {
            "badge": "🧪 BEHAVIORAL LAB · ONLY 10 SECONDS",
            "title": "🗳️ Quick Favor: Record Your Market Intuition (5-Point Scale)",
            "center_10s": "⏱️ Takes just <span class='sec-big'>10 seconds</span> to help our research!",
            "prompt_lead": "Found today's indicators helpful? Spend <span class='sec-big'>10 seconds</span> contributing an anonymous data point!",
            "invite": "💡 **Your genuine reaction is invaluable for academic research.** We study investors' immediate intuition after viewing sentiment and win-rate data—voluntary and no login required.",
            "pre_ethics": (
                "**Research Ethics Notice (Please Read Before Submitting)**: This anonymous survey examines investor reflexivity after viewing market data. "
                "No names, emails, or IPs are collected—only timestamps, the viewed data snapshot, and scale ratings. Aggregate results remain blinded to prevent herding; for academic research only, not financial advice."
            ),
            "expander_label": "📜 View Full Informed Consent & Data Logging Details",
            "ethics_detail": (
                "1. **Purpose**: Separately measures subjective emotion (1–5) and action tendency (1–5) after viewing data.\n"
                "2. **Viewed Data Context**: Logs the displayed indicator values, selected view/horizon/range, and state summary without any personal identifiers.\n"
                "3. **Voluntary & Anonymous**: Participation is voluntary; responses go to the researcher's private Google Sheet for aggregate analysis.\n"
                "4. **Blinded Design**: Live tallies are hidden to prevent herding and information cascades."
            ),
            "q1_label": "[Q1: Subjective Emotion] After viewing the data, how do you feel about US equities?",
            "q1_opts": {
                1: "1 — Extreme Fear / Very Bearish",
                2: "2 — Mild Fear / Slightly Bearish",
                3: "3 — Neutral / Wait-and-See (Unchanged)",
                4: "4 — Mild Greed / Slightly Bullish",
                5: "5 — Extreme Greed / Very Bullish",
            },
            "q2_label": "[Q2: Action Tendency] After viewing the data, what is your intended portfolio action?",
            "q2_opts": {
                1: "1 — Strongly Reduce / Sell to Hedge",
                2: "2 — Slightly Trim / Stay Defensive",
                3: "3 — Hold Steady / Observe or Stick to Prior Plan",
                4: "4 — Scale In / Contrarian Buy Gradually",
                5: "5 — Strongly Add / Aggressive Contrarian Buy",
            },
            "consent_chk": "I have read the research ethics and data logging notice above and consent to participate anonymously",
            "unlock_hint": "⏳ Please answer both questions above and check the research ethics consent box to unlock submission.",
            "submit": "✨ Submit Anonymous Ratings",
            "unconfigured_note": "ℹ️ The dedicated Google Form URL for this tab is currently reserved/blank; until configured, no external POST is sent.",
            "thank_line": "Thank you 😊",
            "thank_sub": "Your anonymous response and viewed data snapshot have been recorded (blinded design, no live tallies; academic research only, not financial advice).",
        },
        "ja": {
            "badge": "🧪 行動実験エリア · たった 10 秒",
            "title": "🗳️ 研究へのご協力：現在の直感をお聞かせください（5段階尺度）",
            "center_10s": "⏱️ たった <span class='sec-big'>10 秒</span> で研究にご協力いただけます！",
            "prompt_lead": "本日の指標はお役に立ちましたか？<span class='sec-big'>10 秒</span> だけお時間をいただき、匿名データの記録にご協力ください！",
            "invite": "💡 **あなたの素直な反応が学術研究の貴重なデータになります。** 指標と実証勝率を見た直後の心理を調査しています（任意参加・ログイン不要）。",
            "pre_ethics": (
                "**研究倫理声明（送信前にお読みください）**：本匿名調査はデータ閲覧後の投資家の再帰性（リフレクシビティ）を検証します。"
                "氏名・メール・IPアドレスは収集せず、タイムスタンプ・閲覧データスナップショット・尺度スコアのみを記録します。群集バイアス防止のため集計結果は非公開とし、学術目的のみで投資助言ではありません。"
            ),
            "expander_label": "📜 インフォームドコンセントと記録データの詳細を見る",
            "ethics_detail": (
                "1. **研究目的**：データ閲覧後の「主観的感情（1〜5点）」と「行動傾向（1〜5点）」を分離測定します。\n"
                "2. **閲覧データの記録**：個人を特定する情報は含めず、閲覧中の指標値・選択条件・状態サマリーを記録します。\n"
                "3. **任意参加・匿名性**：参加は任意であり、データは研究者専用のGoogleスプレッドシートに集計分析用として保存されます。\n"
                "4. **ブラインド設計**：群集行動や情報カスケードを防ぐため、リアルタイム集計は非公開です。"
            ),
            "q1_label": "【質問1：主観的感情】現在のデータを見た後の米国株に対する心理状態は？",
            "q1_opts": {
                1: "1点 — 極度の恐怖 / 非常に弱気",
                2: "2点 — やや恐怖 / 弱気寄り",
                3: "3点 — 中立・様子見（変化なし）",
                4: "4点 — やや強欲 / 強気寄り",
                5: "5点 — 極度の強欲 / 非常に強気",
            },
            "q2_label": "【質問2：実際の行動傾向】現在のデータを見た後の資金配分・売買の意向は？",
            "q2_opts": {
                1: "1点 — 大幅にポジション縮小 / ヘッジ売り",
                2: "2点 — やや縮小 / 守備的に調整",
                3: "3点 — 静観・様子見（当初の方針を維持）",
                4: "4点 — 少しずつ逆張り買い / 打診買い",
                5: "5点 — 積極的に逆張り買い / 大幅買い増し",
            },
            "consent_chk": "上記の研究倫理・記録データ声明を読み、完全匿名での研究参加に同意します",
            "unlock_hint": "⏳ 上記2つの質問に回答し、研究倫理声明にチェックを入れると送信ボタンが有効になります。",
            "submit": "✨ 匿名で5段階評価を送信",
            "unconfigured_note": "ℹ️ このタブ専用の Google フォーム URL は「予約（空欄）」状態です。設定されるまでは外部送信を行いません。",
            "thank_line": "ありがとうございます 😊",
            "thank_sub": "匿名回答と閲覧データスナップショットを記録しました（ブラインド設計のため集計非公開・学術研究目的であり投資助言ではありません）。",
        },
    }[selected_lang]

    if session_voted_key not in st.session_state:
        st.session_state[session_voted_key] = False
    if session_animal_key not in st.session_state:
        st.session_state[session_animal_key] = random.choice(CUTE_ANIMALS)

    with st.container(key=container_key, border=True):
        st.markdown(
            "<div class='lab-badge-wrap'><span class='lab-badge'>" + survey_texts["badge"] + "</span></div>"
            "<div class='lab-hero-center'>" + survey_texts["center_10s"] + "</div>",
            unsafe_allow_html=True,
        )
        st.subheader(survey_texts["title"])
        st.markdown("<div style='text-align:center;'>" + survey_texts["prompt_lead"] + "</div>", unsafe_allow_html=True)
        if extra_lead_note:
            st.markdown(extra_lead_note, unsafe_allow_html=True)
        st.write("")
        st.markdown(survey_texts["invite"])
        st.info(survey_texts["pre_ethics"])
        with st.expander(survey_texts["expander_label"], expanded=False):
            st.markdown(survey_texts["ethics_detail"])

        if not form_action_url.strip():
            st.caption(survey_texts["unconfigured_note"])

        if not st.session_state[session_voted_key]:
            emo_score = st.radio(
                survey_texts["q1_label"],
                options=[1, 2, 3, 4, 5],
                index=None,
                key=f"{container_key}_q1",
                format_func=lambda x: survey_texts["q1_opts"][x],
            )
            act_score = st.radio(
                survey_texts["q2_label"],
                options=[1, 2, 3, 4, 5],
                index=None,
                key=f"{container_key}_q2",
                format_func=lambda x: survey_texts["q2_opts"][x],
            )

            agreed = st.checkbox(survey_texts["consent_chk"], value=False, key=f"{container_key}_agree")
            can_submit = (emo_score is not None) and (act_score is not None) and bool(agreed)

            if not can_submit:
                st.caption(survey_texts["unlock_hint"])

            if st.button(
                survey_texts["submit"],
                key=f"{container_key}_btn",
                disabled=not can_submit,
                type="primary",
                use_container_width=True,
            ):
                tz_tw = datetime.timezone(datetime.timedelta(hours=8))
                now_tw_str = datetime.datetime.now(tz_tw).strftime("%Y-%m-%d %H:%M:%S")
                emo_payload = str(emo_score) + " | " + survey_texts["q1_opts"][emo_score]
                act_payload = (
                    str(act_score)
                    + " | Horizon:"
                    + str(h_code)
                    + "(Win:"
                    + str(win_val)
                    + "%) | Range:"
                    + str(active_chart_range)
                    + " | "
                    + survey_texts["q2_opts"][act_score]
                )

                if form_action_url.strip():
                    raw_payload = {
                        entry_map.get("updated_at", ""): str(data.get("updated_at", "")),
                        entry_map.get("submitted_at", ""): now_tw_str,
                        entry_map.get("lang", ""): str(selected_lang),
                        entry_map.get("viewed_context", ""): viewed_snapshot_str,
                        entry_map.get("cnn_score", ""): str(cnn["score"]),
                        entry_map.get("cnn_level", ""): str(lights.get("cnn_level", "")),
                        entry_map.get("vix_val", ""): str(vix["vix"]),
                        entry_map.get("vix_level", ""): str(lights.get("vix_level", "")),
                        entry_map.get("aaii_bearish", ""): str(aaii["bearish"]),
                        entry_map.get("aaii_level", ""): str(lights.get("aaii_level", "")),
                        entry_map.get("green_count", ""): str(lights.get("green_count", "")),
                        entry_map.get("sp500_dd", ""): str(data.get("sp500", {}).get("drawdown_pct", "")),
                        entry_map.get("win_126d", ""): str(win_rates["126D"]["final_win_rate"]),
                        entry_map.get("emotion", ""): emo_payload,
                        entry_map.get("action", ""): act_payload,
                    }
                    form_data = {k: v for k, v in raw_payload.items() if k}
                    if form_data:
                        try:
                            req_lib.post(form_action_url.strip(), data=form_data, timeout=8)
                        except Exception:
                            pass

                st.session_state[session_animal_key] = random.choice(CUTE_ANIMALS)
                st.session_state[session_voted_key] = True
                st.rerun()
        else:
            icon_ch, name_zh, name_en, name_ja = st.session_state[session_animal_key]
            if selected_lang == "zh-TW":
                animal_label = name_zh
            elif selected_lang == "en":
                animal_label = name_en
            else:
                animal_label = name_ja

            st.success(
                icon_ch
                + " **"
                + animal_label
                + "**："
                + survey_texts["thank_line"]
                + "\n\n"
                + survey_texts["thank_sub"]
            )


with st.sidebar:
    lang_keys = ["zh-TW", "en", "ja"]
    selected_lang = st.selectbox(
        "🌐 Language / 語言 / 言語",
        options=lang_keys,
        format_func=lambda k: I18N[k]["lang_name"],
        index=0,
    )
    t = I18N[selected_lang]

    st.header(t["settings_header"])
    theme_idx = st.selectbox(
        t["theme_label"],
        options=[0, 1, 2],
        format_func=lambda i: t["themes"][i],
        index=0,
    )
    font_size = st.slider(t["font_label"], min_value=14, max_value=22, value=16, step=1)

    st.divider()
    st.subheader(t["contact_header"])
    st.caption(t["contact_desc"])
    st.link_button(t["github_btn"], GITHUB_REPO_URL, use_container_width=True)
    st.link_button(t["contact_btn"], CONTACT_FORM_URL, use_container_width=True)

    st.divider()
    st.caption(t["sidebar_note"])

THEME_PALETTES = [
    {
        "bg": "#FAF8F5",
        "card": "#FFFFFF",
        "text": "#1F2937",
        "border": "#E5E7EB",
        "lab_bg": "#E0E7FF",
        "lab_text": "#1E1B4B",
        "lab_border": "#4338CA",
        "lab_badge_bg": "#4338CA",
        "lab_badge_fg": "#FFFFFF",
        "time_highlight": "#3730A3",
        "info_bg": "#F8FAFC",
    },
    {
        "bg": "#FFFFFF",
        "card": "#F9FAFB",
        "text": "#111827",
        "border": "#E5E7EB",
        "lab_bg": "#E0F2FE",
        "lab_text": "#0C4A6E",
        "lab_border": "#0369A1",
        "lab_badge_bg": "#0369A1",
        "lab_badge_fg": "#FFFFFF",
        "time_highlight": "#075985",
        "info_bg": "#F8FAFC",
    },
    {
        "bg": "#0F172A",
        "card": "#1E293B",
        "text": "#F8FAFC",
        "border": "#334155",
        "lab_bg": "#1E1B4B",
        "lab_text": "#EEF2FF",
        "lab_border": "#818CF8",
        "lab_badge_bg": "#6366F1",
        "lab_badge_fg": "#FFFFFF",
        "time_highlight": "#A5B4FC",
        "info_bg": "#172554",
    },
]
style = THEME_PALETTES[theme_idx]

css_block = (
    "<style>"
    ".stApp { background-color: " + style["bg"] + "; color: " + style["text"] + "; font-size: " + str(font_size) + "px; }"
    ".radar-card { background-color: " + style["card"] + "; border: 1px solid " + style["border"] + "; border-radius: 14px; padding: 18px 20px; margin-bottom: 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.04); }"
    ".metric-big { font-size: " + str(font_size + 14) + "px; font-weight: 800; margin: 6px 0; }"
    ".ext-foot { margin-top: 8px; padding-top: 8px; border-top: 1px dashed " + style["border"] + "; font-size: " + str(max(12, font_size - 3)) + "px; opacity: 0.8; }"
    ".badge-green { background-color: #DCFCE7; color: #166534 !important; padding: 4px 10px; border-radius: 999px; font-weight: 700; font-size: " + str(font_size - 2) + "px; }"
    ".badge-yellow { background-color: #FEF9C3; color: #854D0E !important; padding: 4px 10px; border-radius: 999px; font-weight: 700; font-size: " + str(font_size - 2
