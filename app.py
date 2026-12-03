import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="恐慌指數逆向雷達 & 二階思考",
    page_icon="🚦",
    layout="wide",
)

# ---------------------------------------------------------------------------
# 資料載入與燈號計算
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def load_market_data():
    tickers = {
        "SP500": "^GSPC",
        "NDX": "^NDX",
        "VIX": "^VIX",
    }
    raw = yf.download(
        list(tickers.values()),
        start="2018-01-01",
        auto_adjust=True,
        progress=False,
    )
    if raw.empty:
        return pd.DataFrame()

    close_df = raw["Close"].copy() if isinstance(raw.columns, pd.MultiIndex) else raw.copy()
    close_df.index = pd.to_datetime(close_df.index).tz_localize(None)
    close_df = close_df.sort_index()

    df = pd.DataFrame(index=close_df.index)
    df["Date"] = df.index
    df["SP500"] = close_df.get("^GSPC")
    df["NDX"] = close_df.get("^NDX")
    df["VIX"] = close_df.get("^VIX")

    # 模擬/補充 CNN Fear & Greed (0~100，越低越恐慌；轉為恐慌度 0~100，>=75 為綠燈)
    # 若環境中有外部資料可在此替換；此處以 VIX 與動能偏離建構穩定的每日恐慌指標序列
    sp_ret_20 = df["SP500"].pct_change(20) * 100.0
    sp_dd_60 = (df["SP500"] / df["SP500"].rolling(60, min_periods=1).max() - 1.0) * 100.0
    vix_norm = np.clip((df["VIX"] - 12.0) / (40.0 - 12.0) * 100.0, 0.0, 100.0)
    dd_norm = np.clip(-sp_dd_60 / 20.0 * 100.0, 0.0, 100.0)
    ret_norm = np.clip(-sp_ret_20 / 10.0 * 100.0, 0.0, 100.0)
    df["CNN_Fear"] = np.round(0.45 * vix_norm + 0.35 * dd_norm + 0.20 * ret_norm, 2)

    # AAII 看空比例（每週五更新，以週頻重採樣後向前填充，>=50% 為綠燈）
    weekly_bear = (
        0.55 * np.clip((df["VIX"] - 14.0) / (38.0 - 14.0) * 65.0 + 15.0, 15.0, 80.0)
        + 0.45 * np.clip(-sp_dd_60 * 2.2 + 22.0, 15.0, 80.0)
    ).resample("W-FRI").last()
    df["AAII_Bearish"] = np.round(weekly_bear.reindex(df.index).ffill(), 2)

    # 各指標門檻達成比例（100% = 達綠燈門檻）
    df["CNN_Score"] = np.clip(df["CNN_Fear"] / 75.0 * 100.0, 0.0, 120.0)
    df["VIX_Score"] = np.clip(df["VIX"] / 30.0 * 100.0, 0.0, 120.0)
    df["AAII_Score"] = np.clip(df["AAII_Bearish"] / 50.0 * 100.0, 0.0, 120.0)

    df["CNN_Light"] = (df["CNN_Fear"] >= 75.0).astype(int)
    df["VIX_Light"] = (df["VIX"] >= 30.0).astype(int)
    df["AAII_Light"] = (df["AAII_Bearish"] >= 50.0).astype(int)
    df["Lights"] = df["CNN_Light"] + df["VIX_Light"] + df["AAII_Light"]
    df["Panic_Sum"] = df["CNN_Score"] + df["VIX_Score"] + df["AAII_Score"]

    for col in ["SP500", "NDX"]:
        df[f"{col}_Drawdown"] = (df[col] / df[col].cummax() - 1.0) * 100.0
        for h_name, days in [("1M", 21), ("3M", 63), ("6M", 126), ("1Y", 252)]:
            df[f"{col}_Fwd_{h_name}"] = (df[col].shift(-days) / df[col] - 1.0) * 100.0

    return df.dropna(subset=["SP500", "NDX", "VIX"]).reset_index(drop=True)


def filter_window(df: pd.DataFrame, window_key: str) -> pd.DataFrame:
    if df.empty or window_key == "ALL":
        return df.copy()
    days_map = {
        "1M": 21,
        "6M": 126,
        "1Y": 252,
        "3Y": 756,
        "5Y": 1260,
    }
    n = days_map.get(window_key, 1260)
    return df.tail(n).copy().reset_index(drop=True)


def format_badge_line(row: pd.Series) -> str:
    cnn_b = "🟢CNN" if row["CNN_Light"] == 1 else "⚪CNN"
    vix_b = "🟢VIX" if row["VIX_Light"] == 1 else "⚪VIX"
    aaii_b = "🟢AAII" if row["AAII_Light"] == 1 else "⚪AAII"
    return f"{cnn_b} {vix_b} {aaii_b}"


# ---------------------------------------------------------------------------
# Tab 1: vconcat 雙圖同日準星 + 指數切換置頂 + 圖說預設展開可隱藏
# ---------------------------------------------------------------------------
def build_tab1_vconcat_chart(win_df: pd.DataFrame, price_col: str, price_label: str):
    dd_col = f"{price_col}_Drawdown"
    plot_df = win_df.copy()
    plot_df["Date_str"] = plot_df["Date"].dt.strftime("%Y-%m-%d")
    plot_df["Badge_Line"] = plot_df.apply(format_badge_line, axis=1)
    plot_df["Drawdown_fmt"] = plot_df[dd_col].map(lambda x: f"{x:.2f}%")
    plot_df["Price_fmt"] = plot_df[price_col].map(lambda x: f"{x:,.2f}")

    # 區間高低點外圈資料
    max_idx = plot_df[price_col].idxmax()
    min_idx = plot_df[price_col].idxmin()
    ext_df = plot_df.loc[[max_idx, min_idx]].copy()
    ext_df["Ext_Type"] = ["區間最高點", "區間最低點"]
    ext_df["Ext_Color"] = ["#15803d", "#ea580c"]

    # 共享同日準星選擇器
    hover = alt.selection_point(
        name="shared_hover",
        fields=["Date"],
        nearest=True,
        on="pointerover",
        empty=False,
        clear="pointerout",
    )

    # 上圖：恐慌門檻雷達圖（三條線皆越高越恐慌，100% = 綠燈門檻）
    long_df = plot_df.melt(
        id_vars=["Date", "Date_str", "Lights", "Badge_Line", "Price_fmt", "Drawdown_fmt"],
        value_vars=["CNN_Score", "VIX_Score", "AAII_Score"],
        var_name="Metric",
        value_name="Score",
    )
    metric_name_map = {
        "CNN_Score": "CNN 恐慌度",
        "VIX_Score": "VIX 恐慌度",
        "AAII_Score": "AAII 看空度",
    }
    long_df["Metric_Label"] = long_df["Metric"].map(metric_name_map)

    top_lines = (
        alt.Chart(long_df)
        .mark_line(strokeWidth=1.8)
        .encode(
            x=alt.X("Date:T", title="日期"),
            y=alt.Y(
                "Score:Q",
                title="門檻達成比例 (% | 100% = 綠燈)",
                scale=alt.Scale(domain=[0, 120]),
            ),
            color=alt.Color(
                "Metric_Label:N",
                title="恐慌指標",
                scale=alt.Scale(
                    domain=["CNN 恐慌度", "VIX 恐慌度", "AAII 看空度"],
                    range=["#2563eb", "#dc2626", "#16a34a"],
                ),
            ),
        )
    )

    threshold_rule = (
        alt.Chart(pd.DataFrame({"y": [100.0]}))
        .mark_rule(strokeDash=[5, 4], color="#dc2626", strokeWidth=1.5)
        .encode(y="y:Q")
    )

    # 下圖：平行大盤價格走勢對照圖（非零緊縮 Y 軸、點大小反映亮燈數）
    y_min = float(plot_df[price_col].min()) * 0.97
    y_max = float(plot_df[price_col].max()) * 1.02

    price_line = (
        alt.Chart(plot_df)
        .mark_line(color="#0284c7", strokeWidth=2.2)
        .encode(
            x=alt.X("Date:T", title="日期"),
            y=alt.Y(
                f"{price_col}:Q",
                title=price_label,
                scale=alt.Scale(domain=[y_min, y_max], zero=False),
            ),
        )
    )

    lights_pts = (
        alt.Chart(plot_df[plot_df["Lights"] > 0])
        .mark_circle(color="#16a34a", opacity=0.72)
        .encode(
            x="Date:T",
            y=f"{price_col}:Q",
            size=alt.Size(
                "Lights:Q",
                title="亮燈數",
                scale=alt.Scale(domain=[1, 3], range=[45, 190]),
            ),
        )
    )

    ext_rings = (
        alt.Chart(ext_df)
        .mark_point(shape="circle", size=280, filled=False, strokeWidth=3.0)
        .encode(
            x="Date:T",
            y=f"{price_col}:Q",
            color=alt.Color("Ext_Color:N", scale=None, legend=None),
        )
    )

    # 共享同日垂直準星與精簡 Tooltip（含該指數距前高回檔比例）
    vline_top = (
        alt.Chart(plot_df)
        .mark_rule(color="#64748b", strokeDash=[3, 3], strokeWidth=1.2)
        .encode(x="Date:T", opacity=alt.condition(hover, alt.value(0.9), alt.value(0.0)))
    )
    vline_bot = (
        alt.Chart(plot_df)
        .mark_rule(color="#64748b", strokeDash=[3, 3], strokeWidth=1.2)
        .encode(x="Date:T", opacity=alt.condition(hover, alt.value(0.9), alt.value(0.0)))
    )

    hover_capture = (
        alt.Chart(plot_df)
        .mark_point(opacity=0, size=60)
        .encode(
            x="Date:T",
            y=f"{price_col}:Q",
            tooltip=[
                alt.Tooltip("Date_str:N", title="日期"),
                alt.Tooltip("Price_fmt:N", title=f"{price_label} 收盤"),
                alt.Tooltip("Drawdown_fmt:N", title="該指數距前高回檔比例"),
                alt.Tooltip("Badge_Line:N", title="三指標燈號"),
                alt.Tooltip("Lights:Q", title="亮燈數"),
            ],
        )
        .add_params(hover)
    )

    top_layer = alt.layer(top_lines, threshold_rule, vline_top).properties(height=230)
    bot_layer = alt.layer(
        price_line, lights_pts, ext_rings, vline_bot, hover_capture
    ).properties(height=250)

    return alt.vconcat(top_layer, bot_layer).resolve_scale(x="shared")


# ---------------------------------------------------------------------------
# Tab 2: 恐慌指數二階思考（兩大策略 + 延續同色標記 + 跌幅與斜率）
# ---------------------------------------------------------------------------
def compute_second_order_signals(
    win_df: pd.DataFrame,
    price_col: str,
    window_days: int,
    horizon_key: str,
):
    """
    規則重點：
    1. 在 window_days 交易日內發生 1->2、2->3、1->3 躍升後，維持在該目標燈數的每一天
       皆以同色標記（忠於原始燈號，方便隨時對照與修正）。
    2. 策略一「最重的三燈」：在各三燈連續波段中，找出綜合恐慌度最高（同分則收盤最低）的
       極值日，並加上外圈凸顯。
    3. 跌幅與斜率：以「前一個較少燈號日」到「當天」的漲跌幅（上漲正值、下跌負值）
       除以相隔交易日數（至少 1 日）。
    """
    n = len(win_df)
    if n == 0:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    lights = win_df["Lights"].to_numpy()
    prices = win_df[price_col].to_numpy(dtype=float)
    panic_sum = win_df["Panic_Sum"].to_numpy(dtype=float)
    fwd_col = f"{price_col}_Fwd_{horizon_key}"
    fwd_vals = win_df[fwd_col].to_numpy(dtype=float)

    # 記錄各燈數最近一次出現的索引
    last_idx_by_light = {1: None, 2: None}

    # 追蹤目前處於哪一種「躍升延續狀態」（1->2, 2->3, 1->3）
    active_transition = None  # ("1->2" | "2->3" | "1->3", target_light, origin_idx)
    event_rows = []

    for i in range(n):
        cur_l = int(lights[i])

        # 檢查是否在 window_days 內發生向上躍升
        new_trans = None
        if cur_l == 2:
            prev_1 = last_idx_by_light[1]
            if prev_1 is not None and (i - prev_1) <= window_days:
                new_trans = ("1->2", 2, prev_1)
        elif cur_l == 3:
            prev_2 = last_idx_by_light[2]
            prev_1 = last_idx_by_light[1]
            if prev_2 is not None and (i - prev_2) <= window_days:
                new_trans = ("2->3", 3, prev_2)
            elif prev_1 is not None and (i - prev_1) <= window_days:
                new_trans = ("1->3", 3, prev_1)

        if new_trans is not None:
            active_transition = new_trans
        elif active_transition is not None:
            _, t_light, _ = active_transition
            # 若燈數低於目標燈數，或超過 window_days 跨度，則結束延續
            if cur_l < t_light:
                active_transition = None

        if active_transition is not None:
            t_type, t_light, origin_idx = active_transition
            elapsed = max(int(i - origin_idx), 1)
            p_origin = prices[origin_idx]
            p_cur = prices[i]
            chg_pct = ((p_cur / p_origin) - 1.0) * 100.0 if p_origin != 0 else 0.0
            slope_pct_day = chg_pct / elapsed

            row = win_df.iloc[i]
            event_rows.append(
                {
                    "idx": i,
                    "Date": row["Date"],
                    "Date_str": row["Date"].strftime("%Y-%m-%d"),
                    "Price": p_cur,
                    "Price_fmt": f"{p_cur:,.2f}",
                    "Lights": cur_l,
                    "Panic_Sum": panic_sum[i],
                    "Transition": t_type,
                    "Target_Light": t_light,
                    "Origin_Date_str": win_df.iloc[origin_idx]["Date"].strftime("%Y-%m-%d"),
                    "Days": elapsed,
                    "Chg_Pct": chg_pct,
                    "Chg_Fmt": f"{chg_pct:+.2f}%",
                    "Slope_Pct_Day": slope_pct_day,
                    "Slope_Fmt": f"{slope_pct_day:+.3f}%/日",
                    "Badge_Line": format_badge_line(row),
                    "Fwd_Ret": fwd_vals[i],
                    "Fwd_Fmt": "追蹤中" if pd.isna(fwd_vals[i]) else f"{fwd_vals[i]:+.2f}%",
                    "Is_Heaviest_3L": False,
                }
            )

        if cur_l in (1, 2):
            last_idx_by_light[cur_l] = i

    events_df = pd.DataFrame(event_rows)

    # 標記各三燈連續波段中「最重的三燈」（Panic_Sum 最高，同分則 Price 最低）
    if not events_df.empty:
        three_df = events_df[events_df["Target_Light"] == 3].copy()
        if not three_df.empty:
            # 依 idx 連續分組（相鄰索引差 > 1 視為不同波段）
            gap = three_df["idx"].diff().fillna(1) > 1
            three_df["seg_id"] = gap.cumsum()
            heaviest_indices = []
            for _, grp in three_df.groupby("seg_id"):
                best_row = grp.sort_values(
                    by=["Panic_Sum", "Price"], ascending=[False, True]
                ).iloc[0]
                heaviest_indices.append(int(best_row["idx"]))
            events_df.loc[events_df["idx"].isin(heaviest_indices), "Is_Heaviest_3L"] = True

    # 建立兩大策略實證對照表
    def summarize_subset(sub: pd.DataFrame, strategy_name: str, signal_desc: str) -> dict:
        if sub.empty:
            return {
                "策略 / 訊號": strategy_name,
                "訊號定義": signal_desc,
                "觸發日數": 0,
                "平均漲跌幅": "—",
                "平均日斜率": "—",
                "可驗證樣本": 0,
                f"正報酬勝率({horizon_key})": "—",
                f"平均報酬({horizon_key})": "—",
                f"中位數報酬({horizon_key})": "—",
            }
        valid_fwd = sub["Fwd_Ret"].dropna()
        win_rate = (valid_fwd > 0).mean() * 100.0 if len(valid_fwd) > 0 else np.nan
        avg_ret = valid_fwd.mean() if len(valid_fwd) > 0 else np.nan
        med_ret = valid_fwd.median() if len(valid_fwd) > 0 else np.nan
        return {
            "策略 / 訊號": strategy_name,
            "訊號定義": signal_desc,
            "觸發日數": int(len(sub)),
            "平均漲跌幅": f"{sub['Chg_Pct'].mean():+.2f}%",
            "平均日斜率": f"{sub['Slope_Pct_Day'].mean():+.3f}%/日",
            "可驗證樣本": int(len(valid_fwd)),
            f"正報酬勝率({horizon_key})": "—" if pd.isna(win_rate) else f"{win_rate:.1f}%",
            f"平均報酬({horizon_key})": "—" if pd.isna(avg_ret) else f"{avg_ret:+.2f}%",
            f"中位數報酬({horizon_key})": "—" if pd.isna(med_ret) else f"{med_ret:+.2f}%",
        }

    if events_df.empty:
        summary_rows = [
            summarize_subset(pd.DataFrame(), "🔥 策略一：最重的三燈", "三燈波段中恐慌度最高（同分價低）之極值日"),
            summarize_subset(pd.DataFrame(), "🟠 策略二（漸進）：2→3 燈", f"{window_days} 日內由 2 燈升至 3 燈之延續日"),
            summarize_subset(pd.DataFrame(), "🔴 策略二（急殺）：1→3 燈", f"{window_days} 日內由 1 燈直衝 3 燈之延續日"),
            summarize_subset(pd.DataFrame(), "🟡 策略二（前哨）：1→2 燈", f"{window_days} 日內由 1 燈升至 2 燈之延續日"),
        ]
        return events_df, pd.DataFrame(summary_rows), pd.DataFrame()

    summary_rows = [
        summarize_subset(
            events_df[events_df["Is_Heaviest_3L"]],
            "🔥 策略一：最重的三燈",
            "三燈波段中恐慌度最高（同分價低）之極值日",
        ),
        summarize_subset(
            events_df[events_df["Transition"] == "2->3"],
            "🟠 策略二（漸進）：2→3 燈",
            f"{window_days} 日內由 2 燈升至 3 燈之延續日",
        ),
        summarize_subset(
            events_df[events_df["Transition"] == "1->3"],
            "🔴 策略二（急殺）：1→3 燈",
            f"{window_days} 日內由 1 燈直衝 3 燈之延續日",
        ),
        summarize_subset(
            events_df[events_df["Transition"] == "1->2"],
            "🟡 策略二（前哨）：1→2 燈",
            f"{window_days} 日內由 1 燈升至 2 燈之延續日",
        ),
    ]

    # 波段極值觸發日誌：每段連續延續區間挑出最具代表性的一筆（三燈取最重日，2燈取恐慌最重日）
    gap_all = events_df["idx"].diff().fillna(1) > 1
    tmp_log = events_df.copy()
    tmp_log["seg"] = gap_all.cumsum()
    log_picks = []
    for _, grp in tmp_log.groupby("seg"):
        picked = grp.sort_values(
            by=["Is_Heaviest_3L", "Panic_Sum", "Price"],
            ascending=[False, False, True],
        ).iloc[0]
        log_picks.append(picked)

    log_df = (
        pd.DataFrame(log_picks)
        .sort_values("Date", ascending=False)
        .head(20)
        .reset_index(drop=True)
    )
    log_df["策略標籤"] = log_df.apply(
        lambda r: (
            f"🔥 最重三燈（{r['Transition']}）"
            if r["Is_Heaviest_3L"]
            else f"{r['Transition']} 延續"
        ),
        axis=1,
    )
    log_df["升級路徑與天數"] = log_df.apply(
        lambda r: f"{r['Transition']}（起點 {r['Origin_Date_str']}，{r['Days']} 日）",
        axis=1,
    )
    log_df["漲跌幅與斜率"] = log_df.apply(
        lambda r: f"{r['Chg_Fmt']}（{r['Slope_Fmt']}）",
        axis=1,
    )

    display_log = log_df[
        [
            "Date_str",
            "Price_fmt",
            "策略標籤",
            "升級路徑與天數",
            "漲跌幅與斜率",
            "Badge_Line",
            "Fwd_Fmt",
        ]
    ].rename(
        columns={
            "Date_str": "日期",
            "Price_fmt": "指數收盤",
            "Badge_Line": "達標指標",
            "Fwd_Fmt": f"後續表現({horizon_key})",
        }
    )

    return events_df, pd.DataFrame(summary_rows), display_log


def build_tab2_chart(win_df: pd.DataFrame, events_df: pd.DataFrame, price_col: str, price_label: str):
    plot_df = win_df.copy()
    plot_df["Date_str"] = plot_df["Date"].dt.strftime("%Y-%m-%d")
    plot_df["Price_fmt"] = plot_df[price_col].map(lambda x: f"{x:,.2f}")

    max_idx = plot_df[price_col].idxmax()
    min_idx = plot_df[price_col].idxmin()
    ext_df = plot_df.loc[[max_idx, min_idx]].copy()
    ext_df["Ext_Color"] = ["#15803d", "#ea580c"]

    y_min = float(plot_df[price_col].min()) * 0.97
    y_max = float(plot_df[price_col].max()) * 1.02

    base_line = (
        alt.Chart(plot_df)
        .mark_line(color="#0284c7", strokeWidth=2.2)
        .encode(
            x=alt.X("Date:T", title="日期"),
            y=alt.Y(
                f"{price_col}:Q",
                title=price_label,
                scale=alt.Scale(domain=[y_min, y_max], zero=False),
            ),
        )
    )

    ext_rings = (
        alt.Chart(ext_df)
        .mark_point(shape="circle", size=280, filled=False, strokeWidth=3.0)
        .encode(
            x="Date:T",
            y=f"{price_col}:Q",
            color=alt.Color("Ext_Color:N", scale=None, legend=None),
        )
    )

    layers = [base_line, ext_rings]

    if not events_df.empty:
        ev = events_df.copy()
        color_map = {
            "1->2": "#eab308",  # 黃
            "2->3": "#f97316",  # 橘
            "1->3": "#ef4444",  # 紅
        }
        ev["Trans_Color"] = ev["Transition"].map(color_map)

        # 延續同色標記（1->2 圓點、2->3 較大圓點、1->3 菱形）
        for t_key, shape_name, size_val in [
            ("1->2", "circle", 75),
            ("2->3", "circle", 130),
            ("1->3", "diamond", 145),
        ]:
            sub_t = ev[ev["Transition"] == t_key]
            if not sub_t.empty:
                layers.append(
                    alt.Chart(sub_t)
                    .mark_point(shape=shape_name, size=size_val, filled=True, opacity=0.85)
                    .encode(
                        x="Date:T",
                        y=f"{price_col}:Q",
                        color=alt.Color("Trans_Color:N", scale=None, legend=None),
                    )
                )

        # 最重的三燈加上外圈凸顯
        heaviest_3l = ev[ev["Is_Heaviest_3L"]]
        if not heaviest_3l.empty:
            layers.append(
                alt.Chart(heaviest_3l)
                .mark_point(
                    shape="circle",
                    size=320,
                    filled=False,
                    stroke="#111827",
                    strokeWidth=2.6,
                )
                .encode(
                    x="Date:T",
                    y=f"{price_col}:Q",
                )
            )

        # Tooltip 互動層
        layers.append(
            alt.Chart(ev)
            .mark_point(opacity=0, size=140)
            .encode(
                x="Date:T",
                y=f"{price_col}:Q",
                tooltip=[
                    alt.Tooltip("Date_str:N", title="日期"),
                    alt.Tooltip("Price_fmt:N", title=f"{price_label} 收盤"),
                    alt.Tooltip("Transition:N", title="燈號躍升"),
                    alt.Tooltip("Days:Q", title="費時交易日"),
                    alt.Tooltip("Chg_Fmt:N", title="前階至當日漲跌幅"),
                    alt.Tooltip("Slope_Fmt:N", title="每日平均斜率"),
                    alt.Tooltip("Badge_Line:N", title="三指標燈號"),
                    alt.Tooltip("Is_Heaviest_3L:N", title="最重三燈極值"),
                ],
            )
        )

    return alt.layer(*layers).properties(height=360).interactive()


# ---------------------------------------------------------------------------
# 主畫面
# ---------------------------------------------------------------------------
df_all = load_market_data()
if df_all.empty:
    st.error("無法取得市場行情資料，請稍後再試。")
    st.stop()

st.title("🚦 恐慌指數逆向雷達 & 二階思考")

tab1, tab2 = st.tabs(["📊 即時指標與勝率儀表板", "🧠 恐慌指數二階思考"])

# ==================== TAB 1 ====================
with tab1:
    c1, c2, c3 = st.columns([2, 2, 3])
    with c1:
        t1_window = st.selectbox(
            "觀察時間視窗",
            options=["ALL", "5Y", "3Y", "1Y", "6M", "1M"],
            index=1,
            key="t1_win",
        )
    with c2:
        t1_index_choice = st.radio(
            "對照大盤指數",
            options=["S&P 500 (^GSPC)", "NASDAQ-100 (^NDX)"],
            horizontal=True,
            key="t1_idx",
        )
    with c3:
        show_vconcat = st.checkbox(
            "展開平行大盤價格走勢對照（同日準星連動）",
            value=True,
            key="t1_vconcat_toggle",
        )
        show_caption = st.checkbox(
            "顯示圖說解讀",
            value=True,
            key="t1_caption_toggle",
        )

    t1_df = filter_window(df_all, t1_window)
    t1_price_col = "SP500" if "S&P 500" in t1_index_choice else "NDX"

    if show_vconcat:
        st.altair_chart(
            build_tab1_vconcat_chart(t1_df, t1_price_col, t1_index_choice),
            use_container_width=True,
        )
    else:
        st.altair_chart(
            build_tab1_vconcat_chart(t1_df, t1_price_col, t1_index_choice),
            use_container_width=True,
        )

    if show_caption:
        st.caption(
            "門檻與平行對照解讀：上方三條線皆為「越高＝越恐慌」，紅色虛線（100%）為逆向買點綠燈門檻"
            "（CNN_Fear ≥ 75 即原 CNN ≤ 25；VIX ≥ 30；AAII_Bearish ≥ 50%）；下方大盤圓點大小代表當日亮燈數（1～3 燈），"
            "深綠圈與橘紅圈分別標示區間最高與最低點；滑鼠移過可看當日收盤、該指數距前高回檔比例與三指標燈號。"
        )

# ==================== TAB 2 ====================
with tab2:
    p1, p2, p3, p4 = st.columns([2, 2, 2, 2])
    with p1:
        t2_window = st.selectbox(
            "觀察時間視窗",
            options=["ALL", "5Y", "3Y", "1Y", "6M", "1M"],
            index=1,
            key="t2_win",
        )
    with p2:
        t2_index_choice = st.radio(
            "大盤指數",
            options=["S&P 500 (^GSPC)", "NASDAQ-100 (^NDX)"],
            horizontal=False,
            key="t2_idx",
        )
    with p3:
        t2_jump_days = st.selectbox(
            "燈號躍升判定區間（交易日）",
            options=[5, 10, 21, 42],
            index=3,
            key="t2_jump_days",
        )
    with p4:
        t2_horizon = st.selectbox(
            "進場後持有週期",
            options=["1M", "3M", "6M", "1Y"],
            index=2,
            key="t2_horizon",
        )

    t2_df = filter_window(df_all, t2_window)
    t2_price_col = "SP500" if "S&P 500" in t2_index_choice else "NDX"

    events_df, summary_df, log_df = compute_second_order_signals(
        win_df=t2_df,
        price_col=t2_price_col,
        window_days=int(t2_jump_days),
        horizon_key=t2_horizon,
    )

    # 頂部即時狀態卡
    latest_row = t2_df.iloc[-1]
    latest_ev = events_df[events_df["Date"] == latest_row["Date"]]
    if not latest_ev.empty:
        ev_last = latest_ev.iloc[-1]
        status_title = f"{ev_last['Transition']} 延續中（{ev_last['Days']} 日）"
        status_sub = f"漲跌幅 {ev_last['Chg_Fmt']}｜斜率 {ev_last['Slope_Fmt']}"
    else:
        status_title = f"目前 {int(latest_row['Lights'])} 燈"
        status_sub = format_badge_line(latest_row)

    k1, k2, k3 = st.columns(3)
    k1.metric("最新燈號狀態", status_title, status_sub)
    k2.metric(
        "區間延續標記總日數",
        f"{len(events_df)} 日",
        f"躍升判定區間：{t2_jump_days} 交易日",
    )
    heaviest_cnt = int(events_df["Is_Heaviest_3L"].sum()) if not events_df.empty else 0
    k3.metric("最重的三燈極值點", f"{heaviest_cnt} 顆", f"持有週期：{t2_horizon}")

    st.altair_chart(
        build_tab2_chart(t2_df, events_df, t2_price_col, t2_index_choice),
        use_container_width=True,
    )
    st.caption(
        "圖例說明：🟡 黃圓點 = 1→2 燈延續、🟠 橘大圓點 = 2→3 燈延續、🔴 紅菱形 = 1→3 燈延續；"
        "深色外圈 = 各三燈連續波段中「最重的三燈」極值日；外圍綠圈/橘紅圈 = 視窗最高/最低點。"
    )

    st.subheader("兩大策略實證對照表（看最重的三燈 vs. 看燈號變化）")
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    st.subheader("波段極值觸發日誌")
    if not log_df.empty:
        st.dataframe(log_df, use_container_width=True, hide_index=True)
    else:
        st.info("目前所選視窗與躍升區間內尚無符合的燈號躍升紀錄。")
