import gspread
import pandas as pd
from supabase import create_client
import config
from datetime import datetime
import plotly.graph_objects as go
import io
import base64
import requests as http_requests


sb = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
gc = gspread.service_account(filename=str(config.shared_root / config.GOOGLE_SERVICE_ACCOUNT))
sh = gc.open_by_key(config.GOOGLE_SHEET_ID)
WS_NAME = "EXPENSES OVERALL REPORT"

CHARCOAL = {"red": 0.133, "green": 0.157, "blue": 0.192}
GRAY = {"red": 0.251, "green": 0.275, "blue": 0.31} 
WHITE = {"red": 1.0, "green": 1.0, "blue": 1.0}
FONT_NAME = "Open Sans"

def get_report_data():
    """Fetches data once and returns both stats and the raw dataframe."""
    resp = sb.schema("expenses").table("latest_expenses_combined").select("*").execute()
    df = pd.DataFrame(resp.data)
    
    stats = {
        "total": df["amount"].sum(),
        "opex":  df[df["account_main_category"] == "Operational Expense"]["amount"].sum(),
        "cogs":  df[df["account_main_category"] == "Cost of Goods Sold"]["amount"].sum(),
        "capex": df[df["account_main_category"] == "Capital Expense"]["amount"].sum(),
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M')
    }
    return stats, df

def get_layout_requests(ws):
    reqs = []
    reqs.append({"updateSheetProperties": {"properties": {"sheetId": ws.id, "gridProperties": {"hideGridlines": True}}, "fields": "gridProperties.hideGridlines"}})
    reqs.append({"updateDimensionProperties": {"range": {"sheetId": ws.id, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 1}, "properties": {"pixelSize": 300}, "fields": "pixelSize"}})
    reqs.append({"updateDimensionProperties": {"range": {"sheetId": ws.id, "dimension": "COLUMNS", "startIndex": 1, "endIndex": 2}, "properties": {"pixelSize": 21}, "fields": "pixelSize"}})
    reqs.append({"updateDimensionProperties": {"range": {"sheetId": ws.id, "dimension": "COLUMNS", "startIndex": 2, "endIndex": 6}, "properties": {"pixelSize": 240}, "fields": "pixelSize"}})
    reqs.append({"updateDimensionProperties": {"range": {"sheetId": ws.id, "dimension": "COLUMNS", "startIndex": 6, "endIndex": 7}, "properties": {"pixelSize": 21}, "fields": "pixelSize"}})
    reqs.append({"updateDimensionProperties": {"range": {"sheetId": ws.id, "dimension": "COLUMNS", "startIndex": 7, "endIndex": 8}, "properties": {"pixelSize": 300}, "fields": "pixelSize"}})
    reqs.append({"updateDimensionProperties": {"range": {"sheetId": ws.id, "dimension": "ROWS", "startIndex": 1, "endIndex": 3}, "properties": {"pixelSize": 65}, "fields": "pixelSize"}})
    reqs.append({"updateDimensionProperties": {"range": {"sheetId": ws.id, "dimension": "ROWS", "startIndex": 8, "endIndex": 10}, "properties": {"pixelSize": 65}, "fields": "pixelSize"}})
    return reqs

def get_header_requests(ws_id):
    return [
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 1, "endRowIndex": 3, "startColumnIndex": 1, "endColumnIndex": 7}, "cell": {"userEnteredFormat": {"backgroundColor": CHARCOAL, "textFormat": {"foregroundColor": WHITE, "fontFamily": FONT_NAME}}}, "fields": "userEnteredFormat(backgroundColor,textFormat)"}},
        {"updateBorders": {"range": {"sheetId": ws_id, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 2, "endColumnIndex": 6}, "bottom": {"style": "SOLID", "width": 1, "color": WHITE}}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 1, "endRowIndex": 2, "startColumnIndex": 2, "endColumnIndex": 6}, "cell": {"userEnteredFormat": {"verticalAlignment": "BOTTOM", "textFormat": {"fontSize": 15}}}, "fields": "userEnteredFormat(verticalAlignment,textFormat.fontSize)"}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 2, "endRowIndex": 3, "startColumnIndex": 2, "endColumnIndex": 6}, "cell": {"userEnteredFormat": {"verticalAlignment": "TOP", "textFormat": {"fontSize": 10}}}, "fields": "userEnteredFormat(verticalAlignment,textFormat.fontSize)"}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 1, "endRowIndex": 3, "startColumnIndex": 2, "endColumnIndex": 3}, "cell": {"userEnteredFormat": {"horizontalAlignment": "LEFT"}}, "fields": "userEnteredFormat(horizontalAlignment)"}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 1, "endRowIndex": 3, "startColumnIndex": 5, "endColumnIndex": 6}, "cell": {"userEnteredFormat": {"horizontalAlignment": "RIGHT"}}, "fields": "userEnteredFormat(horizontalAlignment)"}}
    ]

def get_divider_requests(ws_id):
    return [{"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 3, "endRowIndex": 4, "startColumnIndex": 1, "endColumnIndex": 7}, "cell": {"userEnteredFormat": {"backgroundColor": GRAY}}, "fields": "userEnteredFormat(backgroundColor)"}}]

def get_subheader_requests(ws_id):
    return [
        {"mergeCells": {"range": {"sheetId": ws_id, "startRowIndex": 7, "endRowIndex": 8, "startColumnIndex": 1, "endColumnIndex": 3}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": ws_id, "startRowIndex": 7, "endRowIndex": 8, "startColumnIndex": 5, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 7, "endRowIndex": 8, "startColumnIndex": 1, "endColumnIndex": 3}, "cell": {"userEnteredFormat": {"horizontalAlignment": "LEFT", "verticalAlignment": "BOTTOM", "textFormat": {"fontFamily": FONT_NAME, 'bold': True, "fontSize": 10}}}, "fields": "userEnteredFormat(horizontalAlignment,verticalAlignment,textFormat)"}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 7, "endRowIndex": 8, "startColumnIndex": 5, "endColumnIndex": 7}, "cell": {"userEnteredFormat": {"horizontalAlignment": "RIGHT", "verticalAlignment": "BOTTOM", "textFormat": {"fontFamily": FONT_NAME, 'bold': True, "fontSize": 10}}}, "fields": "userEnteredFormat(horizontalAlignment,verticalAlignment,textFormat)"}}
    ]

def get_hero_card_requests(ws_id):
    return [
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 8, "endRowIndex": 9, "startColumnIndex": 1, "endColumnIndex": 7}, "cell": {"userEnteredFormat": {"backgroundColor": CHARCOAL}}, "fields": "userEnteredFormat(backgroundColor)"}}, 
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 8, "endRowIndex": 9, "startColumnIndex": 2, "endColumnIndex": 6}, "cell": {"userEnteredFormat": {"horizontalAlignment": "CENTER", "verticalAlignment": "MIDDLE", "textFormat": {"foregroundColor": WHITE, "fontFamily": FONT_NAME, "fontSize": 10}}}, "fields": "userEnteredFormat(horizontalAlignment,verticalAlignment,textFormat)"}},
        {"updateBorders": {"range": {"sheetId": ws_id, "startRowIndex": 8, "endRowIndex": 9, "startColumnIndex": 2, "endColumnIndex": 6}, "bottom": {"style": "DOUBLE", "width": 1, "color": WHITE}}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 9, "endRowIndex": 10, "startColumnIndex": 1, "endColumnIndex": 7}, "cell": {"userEnteredFormat": {"backgroundColor": GRAY}}, "fields": "userEnteredFormat(backgroundColor)"}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 9, "endRowIndex": 10, "startColumnIndex": 2, "endColumnIndex": 6}, "cell": {"userEnteredFormat": {"horizontalAlignment": "CENTER", "verticalAlignment": "MIDDLE", "numberFormat": {"type": "CURRENCY", "pattern": "\"$\"#,##0.00"}, "textFormat": {"foregroundColor": WHITE, "fontFamily": FONT_NAME, "fontSize": 15}}}, "fields": "userEnteredFormat(horizontalAlignment,verticalAlignment,numberFormat,textFormat)"}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": 9, "endRowIndex": 10, "startColumnIndex": 2, "endColumnIndex": 3},"cell": {"userEnteredFormat": {"textFormat": {"underline": True}}},"fields": "userEnteredFormat.textFormat.underline"}}
    ]

def get_section_header_requests(ws_id, row):
    r = row - 1 
    return [
        {"mergeCells": {"range": {"sheetId": ws_id, "startRowIndex": r, "endRowIndex": r + 1, "startColumnIndex": 1, "endColumnIndex": 7}, "mergeType": "MERGE_ALL"}},
        {"repeatCell": {"range": {"sheetId": ws_id, "startRowIndex": r, "endRowIndex": r + 1, "startColumnIndex": 1, "endColumnIndex": 7}, "cell": {"userEnteredFormat": {"horizontalAlignment": "LEFT", "verticalAlignment": "MIDDLE", "textFormat": {"fontFamily": FONT_NAME, "fontSize": 10, "bold": True, "foregroundColor": {"red": 0.2, "green": 0.2, "blue": 0.2}}}}, "fields": "userEnteredFormat(horizontalAlignment,verticalAlignment,textFormat)"}},
        {"updateBorders": {"range": {"sheetId": ws_id, "startRowIndex": r, "endRowIndex": r + 1, "startColumnIndex": 1, "endColumnIndex": 7}, "bottom": {"style": "DOUBLE", "width": 1, "color": {"red": 0, "green": 0, "blue": 0}}}}
    ]

def create_infographic_donut(stats):
    total_val = stats['total']
    FONT_PIE, BG_COLOR, TEXT_COLOR, MUTED_COLOR = "Verdana", "#212830", "#FFFFFF", "#A0AAB5"
    gap = 0.02
    fig = go.Figure()
    fig.add_trace(go.Pie(
        labels=["Operational Expense", "Cost of Goods Sold", "Capital Expense"],
        values=[stats['opex'], stats['cogs'], stats['capex']], 
        hole=0.65, domain=dict(x=[0, 0.5]), 
        marker=dict(colors=["#4E79A7", "#f39940", "#59A14F"], line=dict(color=BG_COLOR, width=4)),
        textinfo="none", sort=False, direction='clockwise', rotation=0
    ))
    fig.add_annotation(text=f"<span style='font-size:12px; color:{MUTED_COLOR}'>TOTAL EXPENSES</span><br><br><b style='font-size:24px; color:{TEXT_COLOR}'>${total_val:,.0f}</b>", x=0.19, y=0.5, showarrow=False, align="center")
    
    labels = [("OPERATIONAL EXPENSE", "#4E79A7", stats['opex'], (stats['opex']/total_val*100 if total_val else 0), 0.80),
              ("COST OF GOODS SOLD", "#f39940", stats['cogs'], (stats['cogs']/total_val*100 if total_val else 0), 0.54),
              ("CAPITAL EXPENSE", "#59A14F", stats['capex'], (stats['capex']/total_val*100 if total_val else 0), 0.28)]
    
    for name, color, val, pct, y_pos in labels:
        fig.add_annotation(text=f"<b style='color:{color}; font-size:14px'>█  {name}</b>", x=0.58, y=y_pos, xanchor="left", yanchor="bottom", showarrow=False)
        fig.add_annotation(text=f"<span style='color:{TEXT_COLOR}; font-size:30px'>${val:,.0f}</span> <span style='color:{MUTED_COLOR}; font-size:18px'>({pct:.1f}%)</span>", x=0.58, y=y_pos - gap, xanchor="left", yanchor="top", showarrow=False)
    
    fig.update_layout(title=dict(text="<b>EXPENSE COMPOSITION</b>", font=dict(family=FONT_PIE, size=20, color=TEXT_COLOR), x=0.02, y=0.94), paper_bgcolor=BG_COLOR, plot_bgcolor=BG_COLOR, showlegend=False, margin=dict(l=20, r=20, t=60, b=20), width=1100, height=520)
    return fig

def upload_infographic(ws, fig, anchor_cell):
    buf = io.BytesIO()
    fig.write_image(buf, format="png", width=1100, height=520, scale=2)
    buf.seek(0)
    resp = http_requests.post("https://api.imgbb.com/1/upload", params={"key": config.IMGBB_API_KEY}, data={"image": base64.b64encode(buf.read()).decode("utf-8")})
    img_url = resp.json()["data"]["url"]
    ws.update(anchor_cell, [[f'=IMAGE("{img_url}", 4, 520, 1100)']], value_input_option='USER_ENTERED')


def get_breakdown_data(df, category_order):
    grid, style_map = [], []
    curr_r = 39
    for m_name in category_order:
        style_map.append((curr_r, "HEADER"))
        grid.append([f"{m_name.upper()}: BREAKDOWN", "", "", "", "", ""])
        curr_r += 1
        
        subs = df[df["account_main_category"] == m_name].groupby("account_sub_category")["amount"].sum().reset_index().sort_values("amount", ascending=False)
        sub_list = subs.to_dict('records')
        
        for i in range(0, len(sub_list), 4):
            chunk = sub_list[i:i+4]
            style_map.append((curr_r, "LABEL"))
            grid.append([""] + [s['account_sub_category'].upper() for s in chunk] + [""] * (5 - len(chunk)))
            curr_r += 1
            style_map.append((curr_r, "VALUE"))
            grid.append([""] + [s['amount'] for s in chunk] + [""] * (5 - len(chunk)))
            curr_r += 1
        
        grid.append([""]) 
        curr_r += 1
    return grid, style_map

def get_breakdown_styling(ws_id, style_map):
    reqs = []
    for r_idx, r_type in style_map:
        if r_type == "HEADER":
            reqs.append({
                "repeatCell": {
                    "range": {"sheetId": ws_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 1, "endColumnIndex": 7},
                    "cell": {"userEnteredFormat": {"textFormat": {"fontFamily": FONT_NAME, "fontSize": 10, "bold": True}}}, 
                    "fields": "userEnteredFormat(textFormat)"
                }
            })
        else:
            bg = CHARCOAL if r_type == "LABEL" else GRAY
            fs = 10 if r_type == "LABEL" else 12
            num_fmt = {"type": "CURRENCY", "pattern": "\"$\"#,##0.00"} if r_type == "VALUE" else None
            reqs.append({
                "repeatCell": {
                    "range": {"sheetId": ws_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 1, "endColumnIndex": 7},
                    "cell": {"userEnteredFormat": {
                        "backgroundColor": bg, "horizontalAlignment": "LEFT", "verticalAlignment": "MIDDLE",
                        "textFormat": {"foregroundColor": WHITE, "fontFamily": FONT_NAME, "fontSize": fs},
                        **({"numberFormat": num_fmt} if num_fmt else {})
                    }}, "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,verticalAlignment,numberFormat)"
                }
            })
            reqs.append({
                "updateDimensionProperties": {
                    "range": {"sheetId": ws_id, "dimension": "ROWS", "startIndex": r_idx, "endIndex": r_idx + 1},
                    "properties": {"pixelSize": 45}, "fields": "pixelSize"
                }
            })
            if r_type == "VALUE":
                reqs.append({
                    "updateBorders": {
                        "range": {"sheetId": ws_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 1, "endColumnIndex": 7},
                        "bottom": {"style": "SOLID", "width": 1, "color": WHITE}
                    }
                })
    return reqs

def create_subcategory_bar(df):
    """Clean infographic-style horizontal bar chart"""
    plot_df = df.groupby(["account_main_category", "account_sub_category"])["amount"].sum().reset_index()
    plot_df = plot_df.sort_values("amount", ascending=True)
    
    BG_COLOR = "#212830"
    TEXT_COLOR = "#FFFFFF"
    MUTED_COLOR = "#A0AAB5"
    FONT = "Verdana"
    
    COLOR_MAP = {
        "Operational Expense": "#4E79A7",
        "Cost of Goods Sold": "#f39940",
        "Capital Expense": "#59A14F"
    }
    
    colors = [COLOR_MAP.get(cat, "#808080") for cat in plot_df["account_main_category"]]
    
    fig = go.Figure(go.Bar(
        x=plot_df["amount"],
        y=plot_df["account_sub_category"],
        orientation='h',
        marker=dict(color=colors, line=dict(color=BG_COLOR, width=2), opacity=0.95),
        text=[f"${v:,.0f}" for v in plot_df["amount"]],
        textposition='outside',
        textfont=dict(family=FONT, size=12, color=TEXT_COLOR),
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>$%{x:,.0f}<extra></extra>"
    ))
    
    max_val = plot_df["amount"].max()
    
    fig.update_layout(
        title=dict(
            text="<b style='font-size:20px'>SUB-CATEGORY BREAKDOWN</b><br>" +
                 "<span style='font-size:11px; color:#A0AAB5'>Ranked by expense amount</span>",
            font=dict(family=FONT, color=TEXT_COLOR),
            x=0.01, y=0.95, yanchor='top', xanchor='left'
        ),
        paper_bgcolor=BG_COLOR, plot_bgcolor=BG_COLOR,
        margin=dict(l=180, r=80, t=70, b=60),
        width=1065, height=570, showlegend=False,
        xaxis=dict(
            showgrid=True, gridcolor="rgba(255,255,255,0.06)", gridwidth=1,
            tickfont=dict(family=FONT, size=10, color=MUTED_COLOR),
            tickformat="$,.0f", side='top', range=[0, max_val * 1.2],
            showline=False, zeroline=False
        ),
        yaxis=dict(
            showgrid=False,
            tickfont=dict(family=FONT, size=11, color=TEXT_COLOR),
            showline=False, ticksuffix="  "
        ),
        bargap=0.3, uniformtext=dict(mode='hide', minsize=8)
    )
    
    fig.add_annotation(
        text="<span style='color:#4E79A7; font-size:24px'>■</span> <span style='font-size:13px'>Operational</span>   " +
             "<span style='color:#f39940; font-size:24px'>■</span> <span style='font-size:13px'>COGS</span>   " +
             "<span style='color:#59A14F; font-size:24px'>■</span> <span style='font-size:13px'>Capital</span>",
        xref='paper', yref='paper', x=0.4, y=-0.05,
        xanchor='center', yanchor='top', showarrow=False,
        font=dict(family=FONT, size=13, color=MUTED_COLOR)
    )
    
    return fig


def get_granular_table_data(df):
    grid, style_map = [], []
    grid.append(["MAIN CATEGORY", "SUB-CATEGORY", "ACCOUNT NAME", "TOTAL EXPENSE"])
    style_map.append((87, "TABLE_HEADER"))
    
    detail_df = df.groupby(["account_main_category", "account_sub_category", "account_name"])["amount"].sum().reset_index()
    sort_mapping = {"Operational Expense": 0, "Cost of Goods Sold": 1, "Capital Expense": 2}
    detail_df['sort_idx'] = detail_df['account_main_category'].map(sort_mapping)
    detail_df = detail_df.sort_values(["sort_idx", "amount"], ascending=[True, False]).drop(columns=['sort_idx'])

    curr_r = 88
    for i, (_, row) in enumerate(detail_df.iterrows()):
        r_type = "TABLE_ROW_ALT" if i % 2 == 0 else "TABLE_ROW"
        grid.append([row["account_main_category"], row["account_sub_category"], row["account_name"], row["amount"]])
        style_map.append((curr_r, r_type))
        curr_r += 1
        
    return grid, style_map

def get_granular_styling(ws_id, style_map):
    reqs = []
    for r_idx, r_type in style_map:
        reqs.append({
            "updateDimensionProperties": {
                "range": {"sheetId": ws_id, "dimension": "ROWS", "startIndex": r_idx, "endIndex": r_idx + 1},
                "properties": {"pixelSize": 40}, "fields": "pixelSize"
            }
        })

        if r_type == "TABLE_HEADER":
            bg, fg, bold = GRAY, WHITE, True
        elif r_type == "TABLE_ROW_ALT":
            bg, fg, bold = {"red": 0.96, "green": 0.96, "blue": 0.96}, {"red": 0.2, "green": 0.2, "blue": 0.2}, False
        else:
            bg, fg, bold = WHITE, {"red": 0.2, "green": 0.2, "blue": 0.2}, False

        reqs.append({
            "repeatCell": {
                "range": {"sheetId": ws_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 1, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": bg,
                        "verticalAlignment": "MIDDLE",
                        "textFormat": {"foregroundColor": fg, "fontFamily": FONT_NAME, "fontSize": 10, "bold": bold}
                    }
                }, "fields": "userEnteredFormat(backgroundColor,textFormat,verticalAlignment)"
            }
        })
        
        reqs.append({
            "updateBorders": {
                "range": {"sheetId": ws_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 1, "endColumnIndex": 7},
                "top": {"style": "NONE"}, "bottom": {"style": "NONE"}, 
                "left": {"style": "NONE"}, "right": {"style": "NONE"},
                "innerHorizontal": {"style": "NONE"}, "innerVertical": {"style": "NONE"}
            }
        })

        reqs.append({
            "repeatCell": {
                "range": {"sheetId": ws_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 5, "endColumnIndex": 6},
                "cell": {"userEnteredFormat": {
                    "numberFormat": {"type": "CURRENCY", "pattern": "\"$\"#,##0.00"},
                    "horizontalAlignment": "RIGHT"
                }}, "fields": "userEnteredFormat(numberFormat,horizontalAlignment)"
            }
        })

        if r_type != "TABLE_HEADER":
            reqs.append({
                "repeatCell": {
                    "range": {"sheetId": ws_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 4, "endColumnIndex": 5},
                    "cell": {"userEnteredFormat": {
                        "textFormat": {"foregroundColor": fg, "fontFamily": FONT_NAME, "fontSize": 10, "bold": bold, "underline": True}
                    }}, "fields": "userEnteredFormat(textFormat)"
                }
            })
            
    return reqs

def generate_expenses_overall_report():
    stats, df = get_report_data()
    
    try:
        ws = sh.worksheet(WS_NAME)
    except gspread.exceptions.WorksheetNotFound:
        ws = sh.add_worksheet(title=WS_NAME, rows="109", cols="8")
    
    ws.clear()
    
    ws.update('C2', [["MEFIN", "", "", "EXPENSE REPORT"], ["212 Technology Dr, STE K, Irvine, CA 92618", "", "", "version 2.1"]])
    
    ws.update('B6', [["SECTION 1: MAIN CATEGORIES", "", "", "", "", ""]])
    ws.update('B38', [["SECTION 2: SUB CATEGORIES", "", "", "", "", ""]])
    ws.update('B85', [["SECTION 3: ACCOUNTS", "", "", "", "", ""]])


    ws.update('B8', [["EXPENSES MAIN CATEGORY", "", "", "", f"LAST SYNC: {stats['timestamp']}"]]) 
    ws.update('C9', [["TOTAL EXPENSES", "OPERATIONAL EXPENSES", "COST OF GOODS SOLD", "CAPITAL EXPENSE"]])
    ws.update('C10', [[stats['total'], stats['opex'], stats['cogs'], stats['capex']]]) 

    breakdown_grid, style_map = get_breakdown_data(df, ["Operational Expense", "Cost of Goods Sold", "Capital Expense"])
    ws.update('B40', breakdown_grid, value_input_option='USER_ENTERED')

    ws.update('B87', [["EXPENSES BREAKDOWN: ACCOUNT LEVEL"]], value_input_option='USER_ENTERED') 
    granular_grid, granular_styles = get_granular_table_data(df)
    ws.update('C88', granular_grid, value_input_option='USER_ENTERED')

    reqs = []
    reqs.extend(get_layout_requests(ws))
    reqs.extend(get_header_requests(ws.id))
    reqs.extend(get_divider_requests(ws.id))
    reqs.extend(get_subheader_requests(ws.id))
    reqs.extend(get_hero_card_requests(ws.id))
    
    canvas_donut = {"sheetId": ws.id, "startRowIndex": 11, "endRowIndex": 36, "startColumnIndex": 1, "endColumnIndex": 7}
    reqs.append({"mergeCells": {"range": canvas_donut, "mergeType": "MERGE_ALL"}})
    reqs.append({"repeatCell": {"range": canvas_donut, "cell": {"userEnteredFormat": {"backgroundColor": {"red": 0.129, "green": 0.157, "blue": 0.188}}}, "fields": "userEnteredFormat(backgroundColor)"}})
    
    canvas_bar = {"sheetId": ws.id, "startRowIndex": 55, "endRowIndex": 83, "startColumnIndex": 1, "endColumnIndex": 7}
    reqs.append({"mergeCells": {"range": canvas_bar, "mergeType": "MERGE_ALL"}})
    reqs.append({"repeatCell": {"range": canvas_bar, "cell": {"userEnteredFormat": {"backgroundColor": {"red": 0.129, "green": 0.157, "blue": 0.188}}}, "fields": "userEnteredFormat(backgroundColor)"}})

    reqs.extend(get_breakdown_styling(ws.id, style_map))
    
    reqs.append({
        "repeatCell": {
            "range": {"sheetId": ws.id, "startRowIndex": 86, "endRowIndex": 87, "startColumnIndex": 1, "endColumnIndex": 7},
            "cell": {
                "userEnteredFormat": {
                    "backgroundColor": WHITE,
                    "textFormat": {"foregroundColor": {"red": 0, "green": 0, "blue": 0}, "fontFamily": FONT_NAME, "bold": True, "fontSize": 10},
                    "verticalAlignment": "BOTTOM"
                }
            }, 
            "fields": "userEnteredFormat(backgroundColor,textFormat,verticalAlignment)"
        }
    })
    reqs.extend(get_granular_styling(ws.id, granular_styles))

    reqs.extend(get_section_header_requests(ws.id, 6))
    reqs.extend(get_section_header_requests(ws.id, 38))
    reqs.extend(get_section_header_requests(ws.id, 85))

    sh.batch_update({"requests": reqs})

    upload_infographic(ws, create_infographic_donut(stats), "B12") 
    
    fig_bar = create_subcategory_bar(df)
    buf = io.BytesIO()
    fig_bar.write_image(buf, format="png", width=1065, height=570, scale=2)
    buf.seek(0)
    resp = http_requests.post("https://api.imgbb.com/1/upload", params={"key": config.IMGBB_API_KEY}, data={"image": base64.b64encode(buf.read()).decode("utf-8")})
    bar_url = resp.json()["data"]["url"]
    ws.update("B56", [[f'=IMAGE("{bar_url}", 4, 570, 1065)']], value_input_option='USER_ENTERED')
    
    print(f"STATUS: EXPENSES OVERALL REPORT SUCCESSFUL")
    return True

if __name__ == "__main__":
    generate_expenses_overall_report()