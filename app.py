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
        "so_title": "🧠 恐慌指數二階思考：反身性、突破確認與波動率分歧",
        "so_subtitle": "沿用既有 S&P 500 與 NASDAQ-100 歷史序列（嚴格 .shift(1) 防前視偏誤），檢視「一階恐慌接刀」與「二階波動率收斂突破」之差異。",
        "so_index_prompt": "選擇檢視標的（沿用既有資料）：",
        "so_index_opts": {"SP500": "S&P 500 (SP500)", "NDX": "NASDAQ-100 (NDX)"},
        "so_range_prompt": "二階歷史觀察區間：",
        "so_states": {
            "trap": ("🔴 陷阱燈 (TRAP ALERT)", "badge-red", "VIX 高位急升或波動擴張，一階接刀／賣 Put 易遭二次反身性擠壓，宜嚴控風險。"),
            "bull_trap": ("⚠️ 假突破警告 (BULL TRAP)", "badge-yellow", "價格越過前 10 日高點但 VIX 同步走高，需防範對沖需求升高與假突破反轉。"),
            "full_breakout": ("🟢 獵殺燈 (FULL BREAKOUT)", "badge-green", "突破前 20 日高點且 VIX 回落、處於相對低檔，動能與波動率結構較一致。"),
            "scout": ("🟡 試單燈 (SCOUT ENTRY)", "badge-yellow", "站上近 10 日高點且 VIX 轉弱回落，屬早期動能轉換觀察區間。"),
            "dormant": ("⚪ 休眠燈 (DORMANT / CHOP)", "badge-yellow", "尚未觸發突破或極端波動條件，維持既有觀察節奏，不盲目猜底追高。"),
        },
        "so_m_spot": "最新收盤價",
        "so_m_u10": "近 10 日高點 (shift 1)",
        "so_m_u20": "近 20 日高點 (shift 1)",
        "so_m_l10": "近 10 日低點 (shift 1)",
        "so_m_vix_chg": "VIX 日變動率",
        "so_hist_header": "📊 二階狀態歷史統計與近期訊號紀錄（20D 往後平均報酬）",
        "so_log_header": "🕒 最近 10 筆非休眠狀態觸發紀錄",
        "so_log_cols": ["日期", "二階狀態", "收盤價", "VIX", "VIX 日變動", "往後 10 日報酬", "往後 20 日報酬"],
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
        "#### 2-2 恐慌指數Level-K思考相關文獻\n\n"
        "- **Marks, H. (2011).** *The most important thing: Uncommon sense for the thoughtful investor*. Columbia University Press.\n"
        "- **Soros, G. (1987).** *The alchemy of finance: Reading the mind of the market*. Wiley.\n"
        "- **Hirshleifer, D., & Teoh, S. H. (2003).** Herd behaviour and cascading in capital markets: A review and synthesis. *European Financial Management*, *9*(1), 25–66. https://doi.org/10.1111/1468-036x.00207\n"
        "- **Kahneman, D., & Tversky, A. (1979).** Prospect theory: An analysis of decision under risk. *Econometrica*, *47*(2), 263–292. https://doi.org/10.2307/1914185\n"
        "- **Lo, A. W. (2004).** The adaptive markets hypothesis: Market efficiency from an evolutionary perspective. *The Journal of Portfolio Management*, *30*(5), 15–29. https://doi.org/10.3905/jpm.2004.442611\n"
        "- **Hamilton, J. D. (1989).** A new approach to the economic analysis of nonstationary time series and the business cycle. *Econometrica*, *57*(2), 357–384. https://doi.org/10.2307/1912559\n"
        "- **Whaley, R. E. (2009).** Understanding the VIX. *The Journal of Portfolio Management*, *35*(3), 98–105. https://doi.org/10.3905/JPM.2009.35.3.098\n"
        "- **Jegadeesh, N., & Titman, S. (1993).** Returns to buying winners and selling losers: Implications for stock market efficiency. *The Journal of Finance*, *48*(1), 65–91. https://doi.org/10.1111/j.1540-6261.1993.tb04702.x\n"
            "- **Allen, F., Morris, S., & Shin, H. S. (2006).** Beauty contests and iterated expectations in asset markets. *The Review of Financial Studies*, 19(3), 719-752. https://doi.org\n"
"- **Banerjee, S., Kaniel, R., & Kremer, I. (2009).** Price drift as an outcome of differences in higher-order beliefs. *The Review of Financial Studies*, 22(9), 3707-3734. https://doi.org\n"
"- **Egan, D., Merkle, C., & Weber, M. (2014).** Second-order beliefs and the individual investor. *Journal of Economic Behavior & Organization*, 107, 652-666. https://doi.org\n"
"- **Zhou, H. (2022).** Informed speculation with k-level reasoning. *Journal of Economic Theory*, 200, 105384. https://doi.org/10.1016/j.jet.2021.105384\n"
"- **Gorodnichenko, Y., & Yin, X. (2024).** Higher-order beliefs and risky asset holdings. *NBER Working Paper*, No. 32680. https://doi.org\n\n"
            "- **Kahneman, D., & Tversky, A. (1979).** Prospect theory: An analysis of decision under risk. *Econometrica*, 47(2), 263–291. https://doi.org\n"
            "- **De Bondt, W. F. M., & Thaler, R. (1985).** Does the stock market overreact? *The Journal of Finance*, 40(3), 793–805. https://doi.org\n"
            "- **Benartzi, S., & Thaler, R. H. (1995).** Myopic loss aversion and the equity premium puzzle. *The Quarterly Journal of Economics*, 110(1), 73–92. https://doi.org\n"
            "- **Shleifer, A., & Vishny, R. W. (1997).** The limits of arbitrage. *The Journal of Finance*, 52(1), 35–55. https://doi.org\n"
            "- **Abreu, D., & Brunnermeier, M. K. (2002).** Synchronization risk and delayed arbitrage. *Journal of Financial Economics*, 66(2–3), 341–360. https://doi.org/10.1016/S0304-405X(02)00227-1\n"
            "- **Brunnermeier, M. K., & Pedersen, L. H. (2005).** Predatory trading. *The Journal of Finance*, 60(4), 1825–1863. https://doi.org\n"
            "- **Stein, J. C. (2009).** Presidential address: Sophisticated investors and market efficiency. *The Journal of Finance*, 64(4), 1517–1548. https://doi.org\n"
            "- **Lou, D., & Polk, C. (2022).** Comomentum: Inferring arbitrage activity from return correlations. *The Review of Financial Studies*, 35(7), 3272–3302. https://doi.org\n\n"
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
        "so_title": "🧠 Second-Order Thinking: Reflexivity, Breakouts & Volatility Divergence",
        "so_subtitle": "Uses existing S&P 500 and NASDAQ-100 series with strict .shift(1) lag to avoid look-ahead bias.",
        "so_index_prompt": "Select Index Series (Existing Data):",
        "so_index_opts": {"SP500": "S&P 500 (SP500)", "NDX": "NASDAQ-100 (NDX)"},
        "so_range_prompt": "Second-Order Lookback Window:",
        "so_states": {
            "trap": ("🔴 TRAP ALERT", "badge-red", "Elevated VIX with rapid spike/expansion; crowded first-order dip-buying faces reflexive squeeze risk."),
            "bull_trap": ("⚠️ BULL TRAP", "badge-yellow", "Price clears 10-day prior high while VIX rises, signaling potential hedging divergence."),
            "full_breakout": ("🟢 FULL BREAKOUT", "badge-green", "Price clears 20-day prior high alongside VIX contraction and sub-25 VIX."),
            "scout": ("🟡 SCOUT ENTRY", "badge-yellow", "Price clears 10-day prior high with VIX cooling; early momentum transition."),
            "dormant": ("⚪ DORMANT / CHOP", "badge-yellow", "No breakout or extreme volatility trigger active; maintain neutral research observation."),
        },
        "so_m_spot": "Latest Close",
        "so_m_u10": "10D High (shift 1)",
        "so_m_u20": "20D High (shift 1)",
        "so_m_l10": "10D Low (shift 1)",
        "so_m_vix_chg": "VIX Daily % Chg",
        "so_hist_header": "📊 Second-Order Regime Stats & 20D Forward Return",
        "so_log_header": "🕒 Last 10 Active Non-Dormant Signal Dates",
        "so_log_cols": ["Date", "Regime", "Close", "VIX", "VIX Chg", "Fwd 10D", "Fwd 20D"],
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
            "- **Whaley, R. E. (2000).** The Investor Fear Gauge. *The Journal of Portfolio Management*, 26(3), 12-17. https://doi.org/10.3905/jpm.2000.319728\n"
            "- **Simon, D. P., & Wiggins, R. A. (2001).** S&P futures returns and contrary sentiment indicators. *Journal of Futures Markets*, 21(5), 447-462. https://doi.org/10.1002/fut.1602\n"
            "- **Fisher, K. L., & Statman, M. (2000).** Investor sentiment and stock returns. *Financial Analysts Journal*, 56(2), 16-23. https://doi.org/10.2469/faj.v56.n2.2340\n"
            "- **Baker, M., & Wurgler, J. (2006).** Investor sentiment and the cross-section of stock returns. *The Journal of Finance*, 61(4), 1645-1680. https://doi.org/10.1111/j.1540-6261.2006.00885.x\n"
            "- **Da, Z., Engelberg, J., & Gao, P. (2015).** The sum of all FEARS: Investor sentiment and asset prices. *The Review of Financial Studies*, 28(1), 1-32. https://doi.org/10.1093/rfs/hhu072\n\n"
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
        "so_title": "🧠 恐怖指数二階思考：再帰性・ブレイクアウト・ボラティリティ乖離",
        "so_subtitle": "既存 S&P 500 / NASDAQ-100 系列と .shift(1) を用いた二階思考レジーム分析です。",
        "so_index_prompt": "対象指数を選択（既存データ）：",
        "so_index_opts": {"SP500": "S&P 500 (SP500)", "NDX": "NASDAQ-100 (NDX)"},
        "so_range_prompt": "二階思考の表示期間：",
        "so_states": {
            "trap": ("🔴 トラップ警告 (TRAP ALERT)", "badge-red", "VIX高水準かつ急上昇・拡大局面。一階逆張りやプット売りは再帰的スクイーズに注意。"),
            "bull_trap": ("⚠️ 偽ブレイク警告 (BULL TRAP)", "badge-yellow", "直近10日高値超えでもVIXが上昇しており、ヘッジ需要増やダマシに注意。"),
            "full_breakout": ("🟢 本格ブレイク (FULL BREAKOUT)", "badge-green", "直近20日高値超え＋VIX低下（25未満）が確認された局面。"),
            "scout": ("🟡 打診ブレイク (SCOUT ENTRY)", "badge-yellow", "直近10日高値超え＋VIX低下の初期モメンタム変化。"),
            "dormant": ("⚪ 休眠・レンジ (DORMANT / CHOP)", "badge-yellow", "ブレイクまたは極端なボラティリティ条件未達。静観基準。"),
        },
        "so_m_spot": "最新終値",
        "so_m_u10": "10日高値 (shift 1)",
        "so_m_u20": "20日高値 (shift 1)",
        "so_m_l10": "10日安値 (shift 1)",
        "so_m_vix_chg": "VIX 前日比",
        "so_hist_header": "📊 二階レジーム別・過去実績と20営業日後リターン",
        "so_log_header": "🕒 直近10回の非休眠シグナル発生日",
        "so_log_cols": ["日付", "レジーム", "終値", "VIX", "VIX変化率", "10日後", "20日後"],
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
            "- **Whaley, R. E. (2000).** The Investor Fear Gauge. *The Journal of Portfolio Management*, 26(3), 12-17. https://doi.org/10.3905/jpm.2000.319728\n"
            "- **Simon, D. P., & Wiggins, R. A. (2001).** S&P futures returns and contrary sentiment indicators. *Journal of Futures Markets*, 21(5), 447-462. https://doi.org/10.1002/fut.1602\n"
            "- **Fisher, K. L., & Statman, M. (2000).** Investor sentiment and stock returns. *Financial Analysts Journal*, 56(2), 16-23. https://doi.org/10.2469/faj.v56.n2.2340\n"
            "- **Baker, M., & Wurgler, J. (2006).** Investor sentiment and the cross-section of stock returns. *The Journal of Finance*, 61(4), 1645-1680. https://doi.org/10.1111/j.1540-6261.2006.00885.x\n"
            "- **Da, Z., Engelberg, J., & Gao, P. (2015).** The sum of all FEARS: Investor sentiment and asset prices. *The Review of Financial Studies*, 28(1), 1-32. https://doi.org/10.1093/rfs/hhu072\n\n"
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
    """沿用既有 SP500 / NDX / VIX 序列計算二階思考指標與狀態機（嚴格使用 .shift(1) 防前視偏誤）"""
    if df_hist is None or df_hist.empty or col_name not in df_hist.columns:
        return pd.DataFrame()

    price = pd.to_numeric(df_hist[col_name], errors="coerce")
    vix = pd.to_numeric(df_hist.get("VIX", pd.Series(index=df_hist.index, dtype=float)), errors="coerce")

    out = pd.DataFrame(index=df_hist.index)
    out["Close"] = price
    out["VIX"] = vix
    out["Upper_10"] = price.rolling(10).max().shift(1)
    out["Upper_20"] = price.rolling(20).max().shift(1)
    out["Lower_10"] = price.rolling(10).min().shift(1)
    out["VIX_Pct_Chg"] = vix.pct_change()
    out["Fwd_10D"] = (price.shift(-10) / price - 1.0) * 100.0
    out["Fwd_20D"] = (price.shift(-20) / price - 1.0) * 100.0

    states = []
    for _, r in out.iterrows():
        c = r["Close"]
        v = r["VIX"]
        dv = r["VIX_Pct_Chg"]
        u10 = r["Upper_10"]
        u20 = r["Upper_20"]

        if pd.isna(c):
            states.append("dormant")
            continue

        is_trap = pd.notna(v) and (v >= 28.0) and (pd.notna(dv) and dv > 0.03)
        is_bull_trap = pd.notna(u10) and (c > u10) and (pd.notna(dv) and dv > 0.03)
        is_full_bo = pd.notna(u20) and (c > u20) and (pd.notna(dv) and dv < 0.0) and (pd.notna(v) and v < 25.0)
        is_scout = (
            pd.notna(u10)
            and (c > u10)
            and (pd.isna(u20) or c <= u20)
            and (pd.notna(dv) and dv < 0.0)
        )

        if is_trap:
            states.append("trap")
        elif is_bull_trap:
            states.append("bull_trap")
        elif is_full_bo:
            states.append("full_breakout")
        elif is_scout:
            states.append("scout")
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
    ".badge-yellow { background-color: #FEF9C3; color: #854D0E !important; padding: 4px 10px; border-radius: 999px; font-weight: 700; font-size: " + str(font_size - 2) + "px; }"
    ".badge-red { background-color: #FEE2E2; color: #991B1B !important; padding: 4px 10px; border-radius: 999px; font-weight: 700; font-size: " + str(font_size - 2) + "px; }"
    ".st-key-audio_pod_box {"
    "  background-color: #FFFDF9 !important;"
    "  color: #111111 !important;"
    "  border: 4px solid #111111 !important;"
    "  border-top: 10px solid #111111 !important;"
    "  border-radius: 20px !important;"
    "  padding: 20px 22px 18px 22px !important;"
    "  margin-bottom: 18px !important;"
    "  box-shadow: 7px 7px 0px #111111 !important;"
    "}"
    ".st-key-audio_pod_box p, .st-key-audio_pod_box div, .st-key-audio_pod_box span {"
    "  color: #111111 !important;"
    "}"
    ".audio-pod-badge { display: inline-block; background-color: #F7FF00; color: #111111 !important; border: 2px solid #111111; border-radius: 999px; padding: 4px 14px; font-weight: 800; font-size: " + str(max(13, font_size - 1)) + "px; margin-bottom: 10px; }"
    ".audio-pod-title { font-size: " + str(font_size + 8) + "px; font-weight: 900; color: #111111 !important; line-height: 1.3; margin: 2px 0 8px 0; }"
    ".audio-pod-sub { font-size: " + str(font_size) + "px; font-weight: 600; color: #1F2937 !important; margin-bottom: 10px; }"
    ".audio-pod-lead { display: inline-block; background-color: #FAF6EE; color: #111111 !important; border: 2px solid #111111; border-radius: 10px; padding: 5px 12px; font-weight: 800; font-size: " + str(max(13, font_size - 1)) + "px; margin-bottom: 8px; }"
    ".st-key-btn_copy_main button {"
    "  background-color: #F7FF00 !important;"
    "  color: #111111 !important;"
    "  border: 3px solid #111111 !important;"
    "  font-weight: 800 !important;"
    "}"
    ".st-key-btn_copy_main button p, .st-key-btn_copy_main button span {"
    "  color: #111111 !important;"
    "  font-weight: 800 !important;"
    "}"
    ".st-key-btn_copy_main button:hover {"
    "  background-color: #EAB308 !important;"
    "  color: #111111 !important;"
    "}"
    ".lab-badge-wrap { text-align: center; margin-bottom: 8px; }"
    ".st-key-survey_lab_box .lab-badge, .st-key-survey_so_lab_box .lab-badge { display: inline-block; background-color: " + style["lab_badge_bg"] + "; color: " + style["lab_badge_fg"] + " !important; padding: 6px 16px; border-radius: 999px; font-weight: 800; font-size: " + str(font_size + 1) + "px; letter-spacing: 0.4px; }"
    ".st-key-survey_lab_box .lab-hero-center, .st-key-survey_so_lab_box .lab-hero-center { text-align: center; font-size: " + str(font_size + 2) + "px; font-weight: 800; color: " + style["lab_text"] + " !important; margin: 6px 0 8px 0; }"
    ".st-key-survey_lab_box .sec-big, .st-key-survey_so_lab_box .sec-big { font-size: " + str(font_size + 3) + "px; font-weight: 800; color: " + style["time_highlight"] + " !important; }"
    ".st-key-survey_lab_box, .st-key-survey_so_lab_box {"
    "  background-color: " + style["lab_bg"] + " !important;"
    "  color: " + style["lab_text"] + " !important;"
    "  border: 2.5px solid " + style["lab_border"] + " !important;"
    "  border-top: 8px solid " + style["lab_border"] + " !important;"
    "  border-radius: 18px !important;"
    "  padding: 20px 18px !important;"
    "  margin: 22px 0 26px 0 !important;"
    "  box-shadow: 0 10px 26px rgba(15, 23, 42, 0.09) !important;"
    "}"
    ".st-key-survey_lab_box p, .st-key-survey_lab_box label, .st-key-survey_lab_box h2, .st-key-survey_lab_box h3,"
    ".st-key-survey_so_lab_box p, .st-key-survey_so_lab_box label, .st-key-survey_so_lab_box h2, .st-key-survey_so_lab_box h3 {"
    "  color: " + style["lab_text"] + " !important;"
    "}"
    ".st-key-survey_lab_box button[kind='primary']:not(:disabled) p, .st-key-survey_so_lab_box button[kind='primary']:not(:disabled) p {"
    "  color: #FFFFFF !important;"
    "}"
    ".st-key-survey_lab_box [data-testid='stAlert'], .st-key-survey_so_lab_box [data-testid='stAlert'] {"
    "  background-color: " + style["info_bg"] + " !important;"
    "  border: 1px solid " + style["lab_border"] + " !important;"
    "}"
    "</style>"
)
st.markdown(css_block, unsafe_allow_html=True)

visitors = update_visitor_counter()
st.title(t["app_title"])
st.markdown("**" + t["app_subtitle"] + "**")

if not os.path.exists(JSON_PATH):
    st.warning(t["no_data"])
    _, _, _, tab_acad_only = st.tabs([t["tab_dashboard"], t["tab_second"], t["tab_brief"], t["tab_academic"]])
    with tab_acad_only:
        st.markdown(t["academic_md"])
    st.stop()

with open(JSON_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

df_hist = None
if os.path.exists(CSV_PATH):
    df_tmp = pd.read_csv(CSV_PATH)
    df_tmp["dt"] = pd.to_datetime(df_tmp["Date"], errors="coerce")
    df_hist = df_tmp.dropna(subset=["dt"]).set_index("dt").sort_index()

st.caption(
    t["meta_line"].format(
        updated=data.get("updated_at", ""),
        visitors=visitors,
        threshold=data.get("alert_threshold", 90.0),
    )
)

query_view = str(st.query_params.get("view", "")).lower()
tab_order = (
    [t["tab_brief"], t["tab_dashboard"], t["tab_second"], t["tab_academic"]]
    if query_view == "brief"
    else [t["tab_dashboard"], t["tab_second"], t["tab_brief"], t["tab_academic"]]
)
tabs_objs = st.tabs(tab_order)
tab_map = dict(zip(tab_order, tabs_objs))
tab_dash = tab_map[t["tab_dashboard"]]
tab_second = tab_map[t["tab_second"]]
tab_brief = tab_map[t["tab_brief"]]
tab_acad = tab_map[t["tab_academic"]]

cnn = data["cnn"]
vix = data["vix"]
aaii = data["aaii"]
lights = data["lights"]
win_rates = data["win_rates"]
ext_stats = compute_extremes_summary(df_hist, cnn["score"], vix["vix"], aaii["bearish"])

legacy_entry_map = {
    "updated_at": ENTRY_DATA_UPDATED_AT,
    "submitted_at": ENTRY_SUBMITTED_AT_TW,
    "lang": ENTRY_UI_LANG,
    "cnn_score": ENTRY_CNN_SCORE,
    "cnn_level": ENTRY_CNN_LEVEL,
    "vix_val": ENTRY_VIX_VAL,
    "vix_level": ENTRY_VIX_LEVEL,
    "aaii_bearish": ENTRY_AAII_BEARISH,
    "aaii_level": ENTRY_AAII_LEVEL,
    "green_count": ENTRY_GREEN_LIGHTS_COUNT,
    "sp500_dd": ENTRY_SP500_DRAWDOWN_PCT,
    "win_126d": ENTRY_WIN_RATE_126D,
    "emotion": ENTRY_EMOTION_5PT,
    "action": ENTRY_ACTION_5PT,
}

second_order_entry_map = {
    "submitted_at": SECOND_ORDER_ENTRY_SUBMITTED_AT_TW,
    "updated_at": SECOND_ORDER_ENTRY_DATA_UPDATED_AT,
    "lang": SECOND_ORDER_ENTRY_UI_LANG,
    "viewed_context": SECOND_ORDER_ENTRY_VIEWED_CONTEXT,
    "emotion": SECOND_ORDER_ENTRY_EMOTION_5PT,
    "action": SECOND_ORDER_ENTRY_ACTION_5PT,
}

# ================= 分頁一：即時指標與勝率儀表板 =================
with tab_dash:
    h_keys = ["126D", "252D", "63D", "21D"]
    h_code = st.radio(
        t["horizon_prompt"],
        options=h_keys,
        format_func=lambda k: t["horizons"][k],
        horizontal=True,
    )
    current_stat = win_rates[h_code]
    win_val = current_stat["final_win_rate"]
    status_str = t["alert_triggered"] if win_val >= 90 else t["alert_waiting"]
    banner_color = "#16A34A" if win_val >= 90 else "#F59E0B"
    win_color = "#16A34A" if win_val >= 90 else "#D97706"
    horizon_short = t["horizons"][h_code].split("—")[0].strip()

    banner_html = (
        "<div class='radar-card' style='border-left: 6px solid " + banner_color + ";'>"
        "<div style='font-weight: 700; opacity: 0.9;'>"
        + t["win_banner_title"].format(horizon=horizon_short, status=status_str)
        + "</div>"
        "<div class='metric-big' style='color: " + win_color + ";'>"
        + str(win_val)
        + "% <span style='font-size: " + str(font_size) + "px; font-weight: 500;'>（"
        + t["green_lights_count"].format(count=lights["green_count"])
        + "）</span></div>"
        "<div>"
        + t["sample_stats"].format(
            samples=current_stat["sample_size"],
            sp=current_stat["sp_avg_ret"],
            ndx=current_stat["ndx_avg_ret"],
        )
        + "</div></div>"
    )
    st.markdown(banner_html, unsafe_allow_html=True)

    st.subheader(t["section_cards"])
    col1, col2, col3 = st.columns(3)

    with col1:
        lvl1 = lights["cnn_level"]
        c1_html = (
            "<div class='radar-card'>"
            "<div style='font-weight:700;'>" + t["card1_title"] + "</div>"
            "<div class='metric-big'>" + str(cnn["score"]) + " <span style='font-size:" + str(font_size - 2) + "px;'>/ 100</span></div>"
            "<span class='badge-" + lvl1 + "'>" + t["lights"]["cnn"][lvl1] + "</span>"
            "<p style='margin-top:10px; opacity:0.85;'>"
            + t["card1_sub"].format(rating=str(cnn["rating"]).title(), prev=cnn["prev_close"], win=current_stat["win_cnn"])
            + "</p>"
            "<div class='ext-foot'>"
            + t["card1_ext"].format(
                min_v=ext_stats["cnn"]["min_v"],
                max_v=ext_stats["cnn"]["max_v"],
                pct=ext_stats["cnn"]["pct"],
            )
            + "</div></div>"
        )
        st.markdown(c1_html, unsafe_allow_html=True)

    with col2:
        lvl2 = lights["vix_level"]
        c2_html = (
            "<div class='radar-card'>"
            "<div style='font-weight:700;'>" + t["card2_title"] + "</div>"
            "<div class='metric-big'>" + str(vix["vix"]) + "</div>"
            "<span class='badge-" + lvl2 + "'>" + t["lights"]["vix"][lvl2] + "</span>"
            "<p style='margin-top:10px; opacity:0.85;'>"
            + t["card2_sub"].format(prev=vix["vix_prev"], win=current_stat["win_vix"])
            + "</p>"
            "<div class='ext-foot'>"
            + t["card2_ext"].format(
                min_v=ext_stats["vix"]["min_v"],
                max_v=ext_stats["vix"]["max_v"],
                pct=ext_stats["vix"]["pct"],
            )
            + "</div></div>"
        )
        st.markdown(c2_html, unsafe_allow_html=True)

    with col3:
        lvl3 = lights["aaii_level"]
        c3_html = (
            "<div class='radar-card'>"
            "<div style='font-weight:700;'>" + t["card3_title"].format(date=aaii["date"]) + "</div>"
            "<div class='metric-big'>" + str(aaii["bearish"]) + "% <span style='font-size:" + str(font_size - 2) + "px;'>" + t["bearish_unit"] + "</span></div>"
            "<span class='badge-" + lvl3 + "'>" + t["lights"]["aaii"][lvl3] + "</span>"
            "<p style='margin-top:10px; opacity:0.85;'>"
            + t["card3_sub"].format(
                bull=aaii["bullish"],
                neut=aaii["neutral"],
                spread=aaii["spread"],
                bonus=current_stat["aaii_bonus"],
            )
            + "</p>"
            "<div class='ext-foot'>"
            + t["card3_ext"].format(
                min_v=ext_stats["aaii"]["min_v"],
                max_v=ext_stats["aaii"]["max_v"],
                pct=ext_stats["aaii"]["pct"],
            )
            + "</div></div>"
        )
        st.markdown(c3_html, unsafe_allow_html=True)

    active_chart_range = st.session_state.get("chart_range_switch", "ALL")
    tab1_snapshot = (
        f"Tab:Dashboard | Horizon:{h_code} | Win126:{win_rates['126D']['final_win_rate']}% | "
        f"Lights:{lights['green_count']}/3 (CNN:{cnn['score']}/{lights['cnn_level']}, "
        f"VIX:{vix['vix']}/{lights['vix_level']}, AAII:{aaii['bearish']}%/{lights['aaii_level']}) | "
        f"SP500_DD:{data.get('sp500', {}).get('drawdown_pct', 'N/A')}% | Range:{active_chart_range}"
    )

    render_survey_lab_block(
        container_key="survey_lab_box",
        session_voted_key="voted_in_session",
        session_animal_key="thank_animal",
        selected_lang=selected_lang,
        data=data,
        cnn=cnn,
        vix=vix,
        aaii=aaii,
        lights=lights,
        win_rates=win_rates,
        h_code=h_code,
        win_val=win_val,
        active_chart_range=active_chart_range,
        viewed_snapshot_str=tab1_snapshot,
        form_action_url=GOOGLE_FORM_ACTION_URL,
        entry_map=legacy_entry_map,
    )

    st.subheader(t["section_table"])
    cols = t["tbl_cols"]
    rows = []
    for code in ["21D", "63D", "126D", "252D"]:
        item = win_rates[code]
        rows.append({
            cols[0]: t["horizons"][code].split("—")[0].strip(),
            cols[1]: str(item["final_win_rate"]) + "%",
            cols[2]: t["yes"] if item["final_win_rate"] >= 90 else "—",
            cols[3]: str(item["win_cnn"]) + "%",
            cols[4]: str(item["win_vix"]) + "%",
            cols[5]: "+" + str(item["aaii_bonus"]) + "%",
            cols[6]: f"{item['sp_avg_ret']:+.2f}%",
            cols[7]: f"{item['ndx_avg_ret']:+.2f}%",
            cols[8]: str(item["sample_size"]) + t["days_unit"],
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    if df_hist is not None and not df_hist.empty:
        st.subheader(t["chart_header"])
        selected_mode = st.radio(
            "chart_mode_switch",
            options=[0, 1],
            format_func=lambda i: t["chart_modes"][i],
            horizontal=True,
            label_visibility="collapsed",
        )
        selected_range = st.radio(
            "chart_range_switch",
            key="chart_range_switch",
            options=t["range_opts"],
            format_func=lambda r: t["range_labels"][r],
            index=len(t["range_opts"]) - 1,
            horizontal=True,
            label_visibility="collapsed",
        )

        max_dt = df_hist.index.max()
        range_days = {
            "3M": 92,
            "6M": 183,
            "1Y": 365,
            "3Y": 1096,
            "5Y": 1826,
        }
        if selected_range in range_days and pd.notna(max_dt):
            df_filtered = df_hist[df_hist.index >= (max_dt - pd.Timedelta(days=range_days[selected_range]))]
        elif selected_range == "2011+":
            df_filtered = df_hist[df_hist.index >= pd.Timestamp("2011-01-01")]
        else:
            df_filtered = df_hist

        if selected_mode == 0:
            df_chart_src = df_filtered
            chart_obj = build_aligned_fear_chart(df_chart_src, include_aaii=False)
            if chart_obj is not None:
                st.altair_chart(chart_obj, use_container_width=True)
                st.caption(t["chart_caption"])
        else:
            weekly_cols = [c for c in ["CNN_FG", "VIX", "AAII_Bearish", "SP500", "SP500_DD", "NDX"] if c in df_filtered.columns]
            if any(c in weekly_cols for c in ["CNN_FG", "VIX", "AAII_Bearish"]):
                df_chart_src = df_filtered[weekly_cols].resample("W-FRI").last().dropna(how="all")
                chart_obj = build_aligned_fear_chart(df_chart_src, include_aaii=True)
                if chart_obj is not None:
                    st.altair_chart(chart_obj, use_container_width=True)
                    st.caption(t["chart_caption"])
            else:
                df_chart_src = df_filtered
                st.info("Weekly series pending next GitHub Actions run.")

        with st.expander(t["bench_expander"], expanded=False):
            bench_choice = st.radio(
                "bench_index_switch",
                options=[0, 1],
                format_func=lambda i: t["bench_opts"][i],
                horizontal=True,
                label_visibility="collapsed",
            )
            target_col = "SP500" if bench_choice == 0 else "NDX"
            target_label = "S&P 500" if bench_choice == 0 else "NASDAQ-100"
            target_color = "#334155" if bench_choice == 0 else "#7C3AED"

            bench_chart = build_parallel_index_chart(df_chart_src, target_col, target_label, target_color)
            if bench_chart is not None:
                st.altair_chart(bench_chart, use_container_width=True)
                st.caption(t["bench_caption"])
            else:
                st.info(t["bench_pending"])

# ================= 分頁二：恐慌指數二階思考 =================
with tab_second:
    st.subheader(t["so_title"])
    st.caption(t["so_subtitle"])

    so_c1, so_c2 = st.columns([1.2, 1.8])
    with so_c1:
        so_asset = st.radio(
            t["so_index_prompt"],
            options=["SP500", "NDX"],
            format_func=lambda k: t["so_index_opts"][k],
            horizontal=True,
            key="so_asset_choice",
        )
    with so_c2:
        so_range = st.radio(
            t["so_range_prompt"],
            options=["6M", "1Y", "3Y", "5Y", "ALL"],
            format_func=lambda r: t["range_labels"].get(r, r),
            index=2,
            horizontal=True,
            key="so_range_choice",
        )

    df_so_all = compute_second_order_frame(df_hist, col_name=so_asset)
    if df_so_all.empty:
        st.info(t["bench_pending"])
    else:
        max_dt_so = df_so_all.index.max()
        so_days_map = {"6M": 183, "1Y": 365, "3Y": 1096, "5Y": 1826}
        if so_range in so_days_map and pd.notna(max_dt_so):
            df_so_win = df_so_all[df_so_all.index >= (max_dt_so - pd.Timedelta(days=so_days_map[so_range]))]
        else:
            df_so_win = df_so_all

        latest_so = df_so_all.iloc[-1]
        cur_state_key = str(latest_so["State"])
        st_title, st_badge_cls, st_desc = t["so_states"].get(cur_state_key, t["so_states"]["dormant"])

        spot_v = float(latest_so["Close"])
        u10_v = float(latest_so["Upper_10"]) if pd.notna(latest_so["Upper_10"]) else None
        u20_v = float(latest_so["Upper_20"]) if pd.notna(latest_so["Upper_20"]) else None
        l10_v = float(latest_so["Lower_10"]) if pd.notna(latest_so["Lower_10"]) else None
        vix_chg_v = float(latest_so["VIX_Pct_Chg"] * 100.0) if pd.notna(latest_so["VIX_Pct_Chg"]) else 0.0

        so_hero_html = (
            "<div class='radar-card'>"
            "<span class='" + st_badge_cls + "'>" + st_title + "</span>"
            "<div class='metric-big'>" + t["so_index_opts"][so_asset] + " · " + f"{spot_v:,.2f}" + "</div>"
            "<div style='opacity:0.9;'>" + st_desc + "</div>"
            "</div>"
        )
        st.markdown(so_hero_html, unsafe_allow_html=True)

        m_cols = st.columns(5)
        m_cols[0].metric(t["so_m_spot"], f"{spot_v:,.2f}")
        m_cols[1].metric(t["so_m_u10"], f"{u10_v:,.2f}" if u10_v is not None else "N/A")
        m_cols[2].metric(t["so_m_u20"], f"{u20_v:,.2f}" if u20_v is not None else "N/A")
        m_cols[3].metric(t["so_m_l10"], f"{l10_v:,.2f}" if l10_v is not None else "N/A")
        m_cols[4].metric(t["so_m_vix_chg"], f"{vix_chg_v:+.2f}%")

        if not df_so_win.empty:
            so_chart_df = pd.DataFrame({
                "Date": df_so_win.index.strftime("%Y-%m-%d"),
                "Close": df_so_win["Close"].round(2),
                "Upper_10": df_so_win["Upper_10"].round(2),
                "Upper_20": df_so_win["Upper_20"].round(2),
                "Lower_10": df_so_win["Lower_10"].round(2),
            }).melt(id_vars=["Date"], var_name="Series", value_name="Level").dropna(subset=["Level"])

            so_chart = (
                alt.Chart(so_chart_df)
                .mark_line(strokeWidth=2.0)
                .encode(
                    x=alt.X("Date:N", title=None, axis=alt.Axis(labelAngle=-35, tickCount=10)),
                    y=alt.Y("Level:Q", title=t["so_index_opts"][so_asset], scale=alt.Scale(zero=False)),
                    color=alt.Color(
                        "Series:N",
                        scale=alt.Scale(
                            domain=["Close", "Upper_20", "Upper_10", "Lower_10"],
                            range=["#1D4ED8", "#16A34A", "#D97706", "#DC2626"],
                        ),
                        legend=alt.Legend(title=None, orient="top"),
                    ),
                )
                .properties(height=320)
            )
            st.altair_chart(so_chart, use_container_width=True)

        st.subheader(t["so_hist_header"])
        stat_rows = []
        for sk in ["trap", "bull_trap", "full_breakout", "scout", "dormant"]:
            sub_s = df_so_all[df_so_all["State"] == sk]
            s_lbl, _, _ = t["so_states"][sk]
            r20 = sub_s["Fwd_20D"].dropna()
            win20 = f"{(r20 > 0).mean() * 100.0:.1f}%" if not r20.empty else "—"
            avg20 = f"{r20.mean():+.2f}%" if not r20.empty else "—"
            stat_rows.append({
                "二階狀態 / Regime": s_lbl,
                "歷史天數": int(len(sub_s)),
                "20D 正報酬比例": win20,
                "20D 平均報酬": avg20,
            })
        st.dataframe(pd.DataFrame(stat_rows), use_container_width=True, hide_index=True)

        st.subheader(t["so_log_header"])
        active_df = df_so_all[df_so_all["State"] != "dormant"].tail(10).iloc[::-1]
        if active_df.empty:
            st.info("目前歷史序列中尚無非休眠狀態紀錄。")
        else:
            l_cols = t["so_log_cols"]
            log_rows = []
            for dt_idx, r in active_df.iterrows():
                s_lbl, _, _ = t["so_states"].get(r["State"], (r["State"], "", ""))
                log_rows.append({
                    l_cols[0]: dt_idx.strftime("%Y-%m-%d"),
                    l_cols[1]: s_lbl,
                    l_cols[2]: f"{float(r['Close']):,.2f}",
                    l_cols[3]: f"{float(r['VIX']):.2f}" if pd.notna(r["VIX"]) else "N/A",
                    l_cols[4]: f"{float(r['VIX_Pct_Chg'] * 100.0):+.2f}%" if pd.notna(r["VIX_Pct_Chg"]) else "N/A",
                    l_cols[5]: f"{float(r['Fwd_10D']):+.2f}%" if pd.notna(r["Fwd_10D"]) else "—",
                    l_cols[6]: f"{float(r['Fwd_20D']):+.2f}%" if pd.notna(r["Fwd_20D"]) else "—",
                })
            st.dataframe(pd.DataFrame(log_rows), use_container_width=True, hide_index=True)

        so_snapshot_str = (
            f"Tab:SecondOrder | Asset:{so_asset} | Range:{so_range} | State:{cur_state_key} | "
            f"Close:{spot_v:.2f} | U10:{u10_v if u10_v is not None else 'NA'} | "
            f"U20:{u20_v if u20_v is not None else 'NA'} | L10:{l10_v if l10_v is not None else 'NA'} | "
            f"VIX:{vix['vix']} (dVIX:{vix_chg_v:+.2f}%) | CNN:{cnn['score']} | AAII:{aaii['bearish']}%"
        )

        with st.expander(t["so_snap_expander"], expanded=False):
            st.code(so_snapshot_str, language=None)

        render_survey_lab_block(
            container_key="survey_so_lab_box",
            session_voted_key="so_voted_in_session",
            session_animal_key="so_thank_animal",
            selected_lang=selected_lang,
            data=data,
            cnn=cnn,
            vix=vix,
            aaii=aaii,
            lights=lights,
            win_rates=win_rates,
            h_code="126D",
            win_val=win_rates["126D"]["final_win_rate"],
            active_chart_range=so_range,
            viewed_snapshot_str=so_snapshot_str,
            form_action_url=SECOND_ORDER_FORM_ACTION_URL,
            entry_map=second_order_entry_map,
        )

# ================= 分頁三：⚡ 點這裡直接看結論（極簡懶人漏斗） =================
with tab_brief:
    st.subheader(t["brief_title"])
    stat_126_b = win_rates["126D"]
    g_cnt_b = int(lights["green_count"])
    win_126_b = float(stat_126_b["final_win_rate"])

    with st.container(key="audio_pod_box", border=True):
        pod_head_html = (
            "<div class='audio-pod-badge'>" + t["brief_audio_badge"] + "</div>"
            "<div class='audio-pod-title'>" + t["brief_audio_title"] + "</div>"
            "<div class='audio-pod-sub'>" + t["brief_audio_sub"] + "</div>"
            "<div class='audio-pod-lead'>" + t["brief_audio_lead"].format(g_cnt=g_cnt_b, win_126=win_126_b) + "</div>"
        )
        st.markdown(pod_head_html, unsafe_allow_html=True)

        audio_bytes = None
        if os.path.exists(AUDIO_PATH) and os.path.getsize(AUDIO_PATH) > 1000:
            with open(AUDIO_PATH, "rb") as af:
                audio_bytes = af.read()
        else:
            audio_bytes = synthesize_brief_audio_bytes(
                date_key=str(data.get("updated_at", "")),
                g_cnt=g_cnt_b,
                cnn_lvl=str(lights.get("cnn_level", "yellow")),
                vix_lvl=str(lights.get("vix_level", "yellow")),
                aaii_lvl=str(lights.get("aaii_level", "yellow")),
                cnn_val=float(cnn["score"]),
                vix_val=float(vix["vix"]),
                aaii_val=float(aaii["bearish"]),
                win_126=win_126_b,
                sp_avg=float(stat_126_b["sp_avg_ret"]),
                sp_dd=float(data.get("sp500", {}).get("drawdown_pct", 0.0)),
            )

        if audio_bytes:
            st.audio(audio_bytes, format="audio/mp3")
        else:
            main_txt, disc_txt = build_brief_scripts(data)
            st.info(t["brief_audio_pending"])
            st.caption(f"（音效：登、登、登）{main_txt} {disc_txt}")

    date_slug = str(data.get("updated_at", "")).split(" ")[0] or "latest"
    poster_bytes = generate_dengdengdeng_poster_png(data)
    st.image(poster_bytes, use_container_width=True)

    share_caption = build_brief_share_text(data, lang=selected_lang)
    encoded_text = urllib.parse.quote(share_caption)
    encoded_url = urllib.parse.quote(APP_BRIEF_URL)

    x_share_url = f"https://twitter.com/intent/tweet?text={encoded_text}"
    line_share_url = f"https://social-plugins.line.me/lineit/share?url={encoded_url}&text={encoded_text}"
    threads_share_url = f"https://www.threads.net/intent/post?text={encoded_text}"
    fb_share_url = f"https://www.facebook.com/sharer/sharer.php?u={encoded_url}&quote={encoded_text}"

    if "copy_clicked_tick" not in st.session_state:
        st.session_state["copy_clicked_tick"] = 0

    row1_c1, row1_c2 = st.columns(2, gap="medium")
    with row1_c1:
        st.download_button(
            label=t["brief_download_btn"],
            data=poster_bytes,
            file_name=f"dengdengdeng_{date_slug}.png",
            mime="image/png",
            type="primary",
            use_container_width=True,
        )
    with row1_c2:
        if st.button(t["brief_copy_btn"], key="btn_copy_main", use_container_width=True):
            st.session_state["copy_clicked_tick"] += 1
            st.toast("✅ 已複製分享文案與短網址！", icon="📋")

    grid_row = st.columns(4, gap="small")
    with grid_row[0]:
        st.link_button("𝕏 X", x_share_url, use_container_width=True)
    with grid_row[1]:
        st.link_button("💬 LINE", line_share_url, use_container_width=True)
    with grid_row[2]:
        st.link_button("🧵 Threads", threads_share_url, use_container_width=True)
    with grid_row[3]:
        st.link_button("📘 Facebook", fb_share_url, use_container_width=True)

    if st.session_state["copy_clicked_tick"] > 0:
        clip_js = f"""
        <script>
        navigator.clipboard.writeText({json.dumps(share_caption)}).catch(function(){{}});
        </script>
        """
        st.components.v1.html(clip_js, height=0)

    st.caption(f"🔗 短網址：`{APP_BRIEF_URL}`")
    with st.expander(t["brief_copy_title"], expanded=False):
        st.code(share_caption, language=None)

# ================= 分頁四：學術理論基礎與參考文獻（原內容＋最下方分欄二階理論/假說/案例） =================
with tab_acad:
    st.markdown(t["academic_md"])
    st.link_button(t["github_btn"], GITHUB_REPO_URL)

    st.divider()
    st.subheader(t["so_acad_section_title"])
    st.caption(t["so_acad_section_sub"])

    # 區塊 A：四大核心理論分欄
    p_cols = st.columns(2)
    pillars_cards = [
        (
            "1. 二階思維與反身性理論",
            "Howard Marks (2011) 二階思維；George Soros (1987) 反身性理論；Keynes (1936) 選美競賽。當一階共識（如 VIX 高就接刀）過度擁擠時，一旦波動率出現二次擴張，群體部位可能轉為被迫平倉的反身性壓力。",
        ),
        (
            "2. 演算法羊群效應與同質化風險",
            "Hirshleifer & Teoh (2003) 羊群行為；Kahneman & Tversky (1979) 前景理論；Andrew Lo (2004) 適應性市場假說。相似的停損與分批掛單容易在明顯關卡形成流動性聚集，增加假突破或掃損的結構摩擦。",
        ),
        (
            "3. 唐奇安通道與錨定偏誤突破",
            "Richard Donchian 海龜突破法則；Jegadeesh & Titman (1993) 動能異象。投資人常對近期高點產生錨定偏誤，觀察前 10 日／前 20 日高點（以 .shift(1) 防前視偏誤）有助於分辨單純反彈與結構轉強。",
        ),
        (
            "4. 波動率狀態轉換與分歧過濾",
            "Hamilton (1989) 狀態轉換模型；Whaley (2009) VIX 均值回歸與尾部風險。價格創高但 VIX 同步走高（VIX Divergence）常代表對沖需求上升；突破搭配 VIX 收斂則代表波動壓力緩解。",
        ),
    ]
    for idx, (p_title, p_body) in enumerate(pillars_cards):
        with p_cols[idx % 2]:
            st.markdown(
                "<div class='radar-card'><div style='font-weight:700;margin-bottom:6px;'>"
                + p_title
                + "</div><div style='opacity:0.9;'>"
                + p_body
                + "</div></div>",
                unsafe_allow_html=True,
            )

    # 區塊 B：三大實證假說（H1–H3）分欄
    h_cols = st.columns(3)
    hyp_cards = [
        ("H1 一階接刀陷阱假說", "在恐慌指標初升或 VIX 急升階段立即逆向重壓，相比等待突破與波動率回落，更容易承受較深的回檔與負偏態風險。"),
        ("H2 VIX 分歧過濾假說", "突破前高若伴隨 VIX 走高，假突破風險較高；要求 VIX 同步收斂可作為過濾雜訊的輔助條件。"),
        ("H3 非對稱報酬分佈假說", "結合 10 日試單、20 日確認與 10 日低點移動防守的結構，旨在控制左尾極端回檔並保留右尾趨勢空間。"),
    ]
    for idx, (h_title, h_body) in enumerate(hyp_cards):
        with h_cols[idx]:
            st.markdown(
                "<div class='radar-card'><div style='font-weight:700;margin-bottom:6px;'>"
                + h_title
                + "</div><div style='opacity:0.9;'>"
                + h_body
                + "</div></div>",
                unsafe_allow_html=True,
            )

    # 區塊 C：四大歷史案例分欄
    c_cols = st.columns(2)
    case_cards = [
        ("案例 1｜2018 年 2 月 Volmageddon", "低波動環境累積大量放空波動率部位，VIX 急升引發反向波動率產品再平衡與連鎖平倉，凸顯擁擠交易的反身性風險。"),
        ("案例 2｜2020 年 3 月流動性衝擊", "疫情初期 VIX 跨越 30 門檻後仍持續飆升，過早接刀面臨劇烈回檔；待波動率回落並出現價格突破後，反彈趨勢才較明朗。"),
        ("案例 3｜2024 年 8 月日圓套利平倉", "高槓桿部位遇匯率與利率變化快速去槓桿，VIX 單日急飆；初期急跌接刀風險高，後續回穩突破才進入修復段。"),
        ("案例 4｜2025–2026 高利率與 AI 瓶頸震盪", "高利率環境與實體供應鏈瓶頸使市場更易出現雙巴與假突破，二階思考強調區分「情緒宣洩」與「結構確認」。"),
    ]
    for idx, (c_title, c_body) in enumerate(case_cards):
        with c_cols[idx % 2]:
            st.markdown(
                "<div class='radar-card'><div style='font-weight:700;margin-bottom:6px;'>"
                + c_title
                + "</div><div style='opacity:0.9;'>"
                + c_body
                + "</div></div>",
                unsafe_allow_html=True,
            )
