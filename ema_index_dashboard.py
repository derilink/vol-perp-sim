"""
EMA-Based Index Dashboard: I(t) = c * [(x(t) - K(t)) / K(t)]^2
where K(t) is the exponential moving average of S(t) from the last m hours
"""
import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from data_fetcher import fetch_ohlcv_data


# Initialize Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

# App layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("EMA-Based Index Dashboard", className="text-center mb-4"),
            html.P("I(t) = c × [(x(t) - K(t)) / K(t)]² where K(t) = EMA(S(t), m hours)", 
                   className="text-center text-muted mb-4"),
        ])
    ]),
    
    # Controls Panel
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Parameters"),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.Label("Scaling Coefficient (c):", className="fw-bold"),
                            dcc.Input(
                                id="c-input",
                                type="number",
                                value=1.0,
                                step="any",
                                min=0,
                                style={"width": "100%"},
                            ),
                        ], md=6),
                        dbc.Col([
                            html.Label("EMA Window (m hours):", className="fw-bold"),
                            dcc.Input(
                                id="m-input",
                                type="number",
                                value=24.0,
                                step=1,
                                min=1,
                                style={"width": "100%"},
                            ),
                            html.Small("Number of hours for exponential moving average", className="text-muted"),
                        ], md=4),
                        dbc.Col([
                            html.Label("Log Index Coefficient (m):", className="fw-bold"),
                            dcc.Input(
                                id="m-log-input",
                                type="number",
                                value=1.0,
                                step="any",
                                min=0,
                                style={"width": "100%"},
                            ),
                            html.Small("Coefficient for log-based index", className="text-muted"),
                        ], md=4),
                    ]),
                    html.Hr(),
                    dbc.Button("Load Data & Calculate", id="calculate-button", color="primary", className="w-100"),
                ])
            ], className="mb-4"),
        ])
    ]),
    
    # Formula Display
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Current Formula:", className="mb-2"),
                    html.Div(id="formula-display", className="text-center"),
                ])
            ], className="mb-4"),
        ])
    ]),
    
    # Error Display
    dbc.Row([
        dbc.Col([
            html.Div(id="error-display", className="mb-4"),
        ])
    ]),
    
    # Chart
    dbc.Row([
        dbc.Col([
            dcc.Graph(id="index-chart"),
        ])
    ]),
    
    # Store for data
    dcc.Store(id="price-data-store"),
    dcc.Store(id="index-data-store"),
], fluid=True)


def calculate_ema_index(df: pd.DataFrame, c: float, m: float, m_log: float) -> pd.DataFrame:
    """
    Calculate EMA-based indices:
    1. I(t) = c * [(x(t) - K(t)) / K(t)]^2
    2. I_log(t) = m * [ln(S(t)/K(t))]^2
    where K(t) = EMA(S(t), m hours)
    
    Args:
        df: DataFrame with 'spot' column and timestamp index
        c: Scaling coefficient for normalized index
        m: EMA window in hours
        m_log: Coefficient for log-based index
    
    Returns:
        DataFrame with 'ema' (K), 'index' (I), 'index_log' (I_log), and 'normalized_diff' columns
    """
    df = df.copy()
    
    # Calculate EMA (exponential moving average)
    # For hourly data, m hours = m periods
    span = m  # pandas EMA uses span parameter
    df['ema'] = df['spot'].ewm(span=span, adjust=False).mean()
    
    # Calculate normalized difference: (x(t) - K(t)) / K(t)
    df['normalized_diff'] = (df['spot'] - df['ema']) / df['ema']
    
    # Calculate index: I(t) = c * [normalized_diff]^2
    df['index'] = c * (df['normalized_diff'] ** 2)
    
    # Calculate log-based index: I_log(t) = m * [ln(S(t)/K(t))]^2
    # Avoid log of negative or zero
    ratio = df['spot'] / df['ema']
    df['index_log'] = m_log * (np.log(ratio) ** 2)
    
    return df


@app.callback(
    [Output("price-data-store", "data"),
     Output("error-display", "children", allow_duplicate=True)],
    [Input("calculate-button", "n_clicks")],
    prevent_initial_call=True
)
def load_price_data(n_clicks):
    """Load 1 month of ETH price data from Binance."""
    try:
        print("Fetching 1 month of ETH/USDT data from Binance (1-hour frequency)...")
        # 1 month ≈ 30 days * 24 hours = 720 hours
        try:
            df = fetch_ohlcv_data(
                symbol="ETH/USDT",
                exchange_name="binance",
                timeframe="1h",
                days=30,
                limit=720
            )
        except Exception as e:
            print(f"Binance failed: {e}")
            print("Falling back to Coinbase...")
            df = fetch_ohlcv_data(
                symbol="ETH/USD",
                exchange_name="coinbase",
                timeframe="1h",
                days=30,
                limit=720
            )
        
        print(f"Fetched {len(df)} data points")
        print(f"Date range: {df.index[0]} to {df.index[-1]}")
        
        # Rename close to spot
        df.rename(columns={'close': 'spot'}, inplace=True)
        df = df[['spot']].copy()
        
        # Ensure UTC timezone
        if df.index.tz is None:
            df.index = df.index.tz_localize('UTC')
        else:
            df.index = df.index.tz_convert('UTC')
        
        # Convert to dict for storage
        data_dict = df.reset_index().to_dict('records')
        
        return data_dict, ""
    except Exception as e:
        error_html = dbc.Alert(
            f"Error loading data: {str(e)}",
            color="danger"
        )
        return {}, error_html


@app.callback(
    [Output("index-data-store", "data"),
     Output("formula-display", "children"),
     Output("error-display", "children", allow_duplicate=True)],
    [Input("price-data-store", "data"),
     Input("c-input", "value"),
     Input("m-input", "value"),
     Input("m-log-input", "value")],
    prevent_initial_call=True
)
def calculate_index_values(price_data, c, m, m_log):
    """Calculate index values based on parameters."""
    if not price_data:
        print("No price data available")
        return {}, html.Div("Load data first"), ""
    
    try:
        # Convert data back to DataFrame
        df = pd.DataFrame(price_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # Ensure UTC
        if df.index.tz is None:
            df.index = df.index.tz_localize('UTC')
        else:
            df.index = df.index.tz_convert('UTC')
        
        # Validate inputs
        if c is None or m is None or m_log is None:
            return {}, "", ""
        
        c = float(c)
        m = float(m)
        m_log = float(m_log)
        
        print(f"Calculating index with c={c}, m={m} hours, m_log={m_log}, data points: {len(df)}")
        
        # Calculate EMA and indices
        df = calculate_ema_index(df, c, m, m_log)
        
        print(f"After calculation: {len(df)} rows, index column: {df['index'].notna().sum()} valid values")
        
        # Format c and m for display
        if c < 0.001:
            c_str = f"{c:.6f}".rstrip('0').rstrip('.')
        elif c < 1:
            c_str = f"{c:.4f}".rstrip('0').rstrip('.')
        else:
            c_str = f"{c:.2f}".rstrip('0').rstrip('.')
        
        m_str = str(int(m)) if m.is_integer() else f"{m:.1f}"
        
        if m_log < 0.001:
            m_log_str = f"{m_log:.6f}".rstrip('0').rstrip('.')
        elif m_log < 1:
            m_log_str = f"{m_log:.4f}".rstrip('0').rstrip('.')
        else:
            m_log_str = f"{m_log:.2f}".rstrip('0').rstrip('.')
        
        # Generate formula display
        formula_html = html.Div([
            html.Div([
                html.Div([
                    html.Span("I(t)", style={"fontSize": "32px", "fontStyle": "italic", "color": "#0066cc"}),
                    html.Span(" = ", style={"fontSize": "32px", "margin": "0 10px"}),
                    html.Span(c_str, style={"fontSize": "32px", "fontWeight": "bold", "color": "#28a745"}),
                    html.Span(" × [", style={"fontSize": "32px", "margin": "0 5px"}),
                    html.Span("(", style={"fontSize": "32px"}),
                    html.Span("x(t)", style={"fontSize": "32px", "fontStyle": "italic", "color": "#dc3545"}),
                    html.Span(" - ", style={"fontSize": "32px", "margin": "0 5px"}),
                    html.Span("K(t)", style={"fontSize": "32px", "fontStyle": "italic", "fontWeight": "bold", "color": "#ffc107"}),
                    html.Span(") / ", style={"fontSize": "32px", "margin": "0 5px"}),
                    html.Span("K(t)", style={"fontSize": "32px", "fontStyle": "italic", "fontWeight": "bold", "color": "#ffc107"}),
                    html.Span("]", style={"fontSize": "32px"}),
                    html.Sup("2", style={"fontSize": "20px", "fontWeight": "bold", "color": "#6f42c1", "marginLeft": "2px"}),
                ], style={"marginBottom": "15px"}),
                html.Div([
                    html.Span("I", style={"fontSize": "32px", "fontStyle": "italic", "color": "#0066cc"}),
                    html.Sub("log", style={"fontSize": "20px", "color": "#6c757d"}),
                    html.Span("(t)", style={"fontSize": "32px", "fontStyle": "italic", "color": "#0066cc"}),
                    html.Span(" = ", style={"fontSize": "32px", "margin": "0 10px"}),
                    html.Span(m_log_str, style={"fontSize": "32px", "fontWeight": "bold", "color": "#28a745"}),
                    html.Span(" × [", style={"fontSize": "32px", "margin": "0 5px"}),
                    html.Span("ln(", style={"fontSize": "32px"}),
                    html.Span("S(t)", style={"fontSize": "32px", "fontStyle": "italic", "color": "#dc3545"}),
                    html.Span(" / ", style={"fontSize": "32px", "margin": "0 5px"}),
                    html.Span("K(t)", style={"fontSize": "32px", "fontStyle": "italic", "fontWeight": "bold", "color": "#ffc107"}),
                    html.Span(")", style={"fontSize": "32px"}),
                    html.Span("]", style={"fontSize": "32px"}),
                    html.Sup("2", style={"fontSize": "20px", "fontWeight": "bold", "color": "#6f42c1", "marginLeft": "2px"}),
                ]),
                html.Br(),
                html.Small(f"where K(t) = EMA(S(t), {m_str} hours)", style={"fontSize": "18px", "color": "#6c757d", "fontStyle": "italic"}),
            ], style={
                "padding": "25px",
                "backgroundColor": "#f8f9fa",
                "borderRadius": "10px",
                "border": "3px solid #0066cc",
                "boxShadow": "0 4px 6px rgba(0,0,0,0.1)",
                "display": "inline-block"
            })
        ])
        
        # Convert to dict for storage
        index_dict = df.reset_index().to_dict('records')
        
        return index_dict, formula_html, ""
        
    except Exception as e:
        error_html = dbc.Alert(
            f"Error calculating index: {str(e)}",
            color="danger"
        )
        import traceback
        traceback.print_exc()
        return {}, "", error_html


@app.callback(
    Output("index-chart", "figure"),
    [Input("index-data-store", "data")]
)
def update_index_chart(index_data):
    """Update the index chart."""
    if not index_data:
        return go.Figure()
    
    try:
        df = pd.DataFrame(index_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        
        # Ensure UTC timezone
        if df.index.tz is None:
            df.index = df.index.tz_localize('UTC')
        else:
            df.index = df.index.tz_convert('UTC')
        
        print(f"Rendering chart with {len(df)} data points")
        
        # Create subplot with secondary y-axis
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        
        # Index I(t) on left y-axis
        index_data_clean = df[df['index'].notna()]
        if len(index_data_clean) > 0:
            fig.add_trace(
                go.Scatter(
                    x=index_data_clean.index,
                    y=index_data_clean['index'],
                    name="Index I(t)",
                    line=dict(color="blue", width=2),
                    mode='lines',
                ),
                secondary_y=False,
            )
        
        # Log-based Index I_log(t) on left y-axis
        index_log_data = df[df['index_log'].notna()]
        if len(index_log_data) > 0:
            fig.add_trace(
                go.Scatter(
                    x=index_log_data.index,
                    y=index_log_data['index_log'],
                    name="Log Index I_log(t)",
                    line=dict(color="purple", width=2, dash="dot"),
                    mode='lines',
                ),
                secondary_y=False,
            )
        
        # Spot price on right y-axis
        spot_data = df[df['spot'].notna()]
        if len(spot_data) > 0:
            fig.add_trace(
                go.Scatter(
                    x=spot_data.index,
                    y=spot_data['spot'],
                    name="Spot Price x(t)",
                    line=dict(color="green", width=2),
                    mode='lines',
                ),
                secondary_y=True,
            )
        
        # EMA (K) on right y-axis
        ema_data = df[df['ema'].notna()]
        if len(ema_data) > 0:
            fig.add_trace(
                go.Scatter(
                    x=ema_data.index,
                    y=ema_data['ema'],
                    name="EMA K(t)",
                    line=dict(color="orange", width=2, dash="dash"),
                    mode='lines',
                ),
                secondary_y=True,
            )
        
        # Update axes
        fig.update_xaxes(title_text="Time (UTC)")
        fig.update_yaxes(title_text="Index Value", secondary_y=False)
        fig.update_yaxes(title_text="Price / EMA (USD)", secondary_y=True)
        
        fig.update_layout(
            title="EMA-Based Indices: I(t) and I_log(t)",
            height=600,
            hovermode='x unified'
        )
        
        return fig
        
    except Exception as e:
        print(f"Error updating chart: {e}")
        import traceback
        traceback.print_exc()
        return go.Figure()


if __name__ == "__main__":
    print("Starting EMA-Based Index Dashboard...")
    print("Open http://127.0.0.1:8052 in your browser")
    app.run(debug=True, port=8052)

