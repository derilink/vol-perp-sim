"""
Interactive Index Dashboard: y = c*(x-K)^p
Displays index based on ETH spot price with daily strike resets.
"""
import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from data_fetcher import fetch_ohlcv_data
from datetime import datetime, timedelta
import math


# Initialize Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

# App layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.Div(id="dashboard-title", className="text-center mb-4"),
            html.P("Interactive index visualization with daily strike resets", 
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
                            html.Small("Can be any positive number (e.g., 0.0005)", className="text-muted"),
                        ], md=6),
                        dbc.Col([
                            html.Label("Power/Exponent (p):", className="fw-bold"),
                            dcc.Input(
                                id="p-input",
                                type="number",
                                value=2.0,
                                step=0.1,
                                style={"width": "100%"},
                            ),
                            html.Small("Note: p=1 uses absolute value formula", className="text-muted"),
                        ], md=6),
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
                    html.H4("Current Formula:", className="mb-3"),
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
    ], className="mb-4"),
    
    # Formula Property Chart
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Formula Mathematical Property (K = 3000)"),
                dbc.CardBody([
                    dcc.Graph(id="formula-property-chart"),
                ])
            ]),
        ])
    ]),
    
    # Store for data
    dcc.Store(id="price-data-store"),
    dcc.Store(id="index-data-store"),
], fluid=True)


def calculate_daily_strikes(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate daily strike prices.
    Strike resets every day at 00:00 UTC.
    K for day d = average of ETH prices from 23:00-23:59 UTC on day d-1.
    
    Args:
        df: DataFrame with 'spot' column and timestamp index (UTC)
    
    Returns:
        DataFrame with 'strike' column added, constant for each day
    """
    df = df.copy()
    df['strike'] = np.nan
    
    # Ensure UTC timezone
    if df.index.tz is None:
        df.index = df.index.tz_localize('UTC')
    else:
        df.index = df.index.tz_convert('UTC')
    
    # Get UTC date (day boundary at 00:00 UTC)
    df['utc_date'] = df.index.date
    
    # Get unique dates
    unique_dates = sorted(df['utc_date'].unique())
    
    print(f"Calculating strikes for {len(unique_dates)} days...")
    
    for i, current_date in enumerate(unique_dates):
        if i == 0:
            # First day: use first available price as strike
            first_price = df[df['utc_date'] == current_date]['spot'].iloc[0]
            df.loc[df['utc_date'] == current_date, 'strike'] = first_price
            print(f"Day {current_date}: Using first price {first_price:.2f} as strike")
        else:
            # Previous day
            prev_date = unique_dates[i-1]
            
            # Get price from 23:00 UTC hour on previous day (1-hour frequency)
            prev_day_data = df[df['utc_date'] == prev_date].copy()
            
            # Filter 23:00 UTC hour (for hourly data, this is the 23:00 candle)
            evening_mask = (prev_day_data.index.hour == 23)
            evening_prices = prev_day_data[evening_mask]['spot']
            
            if len(evening_prices) > 0:
                # For hourly data, use the 23:00 hour price (or average if multiple)
                strike = evening_prices.mean()
                print(f"Day {current_date}: Strike = {strike:.2f} (from 23:00 UTC hour on {prev_date}, {len(evening_prices)} candles)")
            else:
                # Fallback: use last price of previous day
                strike = df[df['utc_date'] == prev_date]['spot'].iloc[-1]
                print(f"Day {current_date}: Strike = {strike:.2f} (fallback: last price of {prev_date})")
            
            # Set strike for current day (from 00:00 to 23:59 UTC)
            df.loc[df['utc_date'] == current_date, 'strike'] = strike
    
    return df


def calculate_index(df: pd.DataFrame, c: float, p: float):
    """
    Calculate index values: I_t = c * (S_t - K_t)^p
    Special case: if p=1, use I_t = c * |S_t - K_t|
    
    Args:
        df: DataFrame with 'spot' and 'strike' columns
        c: Scaling coefficient
        p: Power/exponent
    
    Returns:
        Tuple of (DataFrame with 'index' column added, error_message)
    """
    df = df.copy()
    df['index'] = np.nan
    
    # Check for errors
    error_msg = None
    
    # Special case: p = 1
    if abs(p - 1.0) < 1e-10:
        df['index'] = c * np.abs(df['spot'] - df['strike'])
    else:
        # General case: c * (S - K)^p
        diff = df['spot'] - df['strike']
        
        # Check for negative values with non-integer p
        negative_mask = diff < 0
        is_integer_p = abs(p - round(p)) < 1e-10
        if negative_mask.any() and not is_integer_p:
            error_msg = f"Error: Cannot compute (S-K)^p when S < K and p is not an integer. Found {negative_mask.sum()} negative values."
            # Fill with NaN for invalid values
            df.loc[negative_mask, 'index'] = np.nan
            # Calculate for non-negative values
            positive_mask = ~negative_mask
            df.loc[positive_mask, 'index'] = c * np.power(diff[positive_mask], p)
        else:
            # Calculate normally
            df['index'] = c * np.power(diff, p)
    
    return df, error_msg


@app.callback(
    [Output("price-data-store", "data"),
     Output("error-display", "children", allow_duplicate=True)],
    [Input("calculate-button", "n_clicks")],
    prevent_initial_call=True
)
def load_price_data(n_clicks):
    """Load 1 month of ETH price data."""
    try:
        print("Fetching 1 month of ETH data (1-hour frequency)...")
        # Try Binance first, fallback to Coinbase
        # Fetch approximately 1 month of 1-hour data
        # 1 month ≈ 30 days * 24 hours = 720 hours
        try:
            print("Trying Binance...")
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
        
        # Calculate number of days in data
        date_range = (df.index[-1] - df.index[0]).days
        print(f"Data spans {date_range} days")
        
        # Calculate daily strikes
        df = calculate_daily_strikes(df)
        
        # Verify strikes are set
        strike_count = df['strike'].notna().sum()
        print(f"Strikes set for {strike_count} data points")
        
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
    [Output("dashboard-title", "children"),
     Output("index-data-store", "data"),
     Output("formula-display", "children"),
     Output("error-display", "children", allow_duplicate=True)],
    [Input("price-data-store", "data"),
     Input("c-input", "value"),
     Input("p-input", "value")],
    prevent_initial_call=True
)
def calculate_index_values(price_data, c, p):
    """Calculate index values based on parameters."""
    if not price_data:
        print("No price data available")
        default_title = html.H1("Index Dashboard: y = c × (x - K)^p", className="text-center mb-4")
        return default_title, {}, html.Div("Load data first"), ""
    
    print(f"Calculating index with c={c}, p={p}, data points: {len(price_data)}")
    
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
        if c is None or p is None:
            default_title = html.H1("Index Dashboard: y = c × (x - K)^p", className="text-center mb-4")
            return default_title, {}, "", ""
        
        c = float(c)
        p = float(p)
        
        # Check if strike column exists
        if 'strike' not in df.columns:
            error_html = dbc.Alert("Error: Strike prices not calculated. Please load data first.", color="danger")
            default_title = html.H1("Index Dashboard: y = c × (x - K)^p", className="text-center mb-4")
            return default_title, {}, "", error_html
        
        # Calculate index
        df, error_msg = calculate_index(df, c, p)
        
        print(f"After index calculation: {len(df)} rows, index column: {df['index'].notna().sum()} valid values")
        
        # Format c and p nicely for display
        if c < 0.001:
            c_str = f"{c:.6f}".rstrip('0').rstrip('.')
        elif c < 1:
            c_str = f"{c:.4f}".rstrip('0').rstrip('.')
        else:
            c_str = f"{c:.2f}".rstrip('0').rstrip('.')
        
        if abs(p - round(p)) < 1e-10:
            p_str = str(int(round(p)))
        else:
            p_str = f"{p:.2f}".rstrip('0').rstrip('.')
        
        # Generate title with formula
        if abs(p - 1.0) < 1e-10:
            title_html = html.H1([
                html.Span("Index Dashboard: ", style={"fontSize": "32px"}),
                html.Span("y", style={"fontSize": "32px", "fontStyle": "italic", "color": "#0066cc"}),
                html.Span(" = ", style={"fontSize": "32px", "margin": "0 5px"}),
                html.Span(c_str, style={"fontSize": "32px", "fontWeight": "bold", "color": "#28a745"}),
                html.Span(" × |", style={"fontSize": "32px", "margin": "0 3px"}),
                html.Span("x", style={"fontSize": "32px", "fontStyle": "italic", "color": "#dc3545"}),
                html.Span(" - ", style={"fontSize": "32px", "margin": "0 3px"}),
                html.Span("K", style={"fontSize": "32px", "fontStyle": "italic", "fontWeight": "bold", "color": "#ffc107"}),
                html.Span("|", style={"fontSize": "32px"}),
            ], className="text-center mb-4")
        else:
            title_html = html.H1([
                html.Span("Index Dashboard: ", style={"fontSize": "32px"}),
                html.Span("y", style={"fontSize": "32px", "fontStyle": "italic", "color": "#0066cc"}),
                html.Span(" = ", style={"fontSize": "32px", "margin": "0 5px"}),
                html.Span(c_str, style={"fontSize": "32px", "fontWeight": "bold", "color": "#28a745"}),
                html.Span(" × (", style={"fontSize": "32px", "margin": "0 3px"}),
                html.Span("x", style={"fontSize": "32px", "fontStyle": "italic", "color": "#dc3545"}),
                html.Span(" - ", style={"fontSize": "32px", "margin": "0 3px"}),
                html.Span("K", style={"fontSize": "32px", "fontStyle": "italic", "fontWeight": "bold", "color": "#ffc107"}),
                html.Span(")", style={"fontSize": "32px"}),
                html.Sup(p_str, style={"fontSize": "20px", "fontWeight": "bold", "color": "#6f42c1", "marginLeft": "2px"}),
            ], className="text-center mb-4")
        
        # Generate beautiful formula display
        if abs(p - 1.0) < 1e-10:
            # Special case: absolute value
            formula_html = html.Div([
                html.Div([
                    html.Span("y", style={"fontSize": "36px", "fontStyle": "italic", "color": "#0066cc"}),
                    html.Span(" = ", style={"fontSize": "36px", "margin": "0 10px"}),
                    html.Span(c_str, style={"fontSize": "36px", "fontWeight": "bold", "color": "#28a745"}),
                    html.Span(" × ", style={"fontSize": "36px", "margin": "0 5px"}),
                    html.Span("|", style={"fontSize": "36px", "fontWeight": "bold"}),
                    html.Span("x", style={"fontSize": "36px", "fontStyle": "italic", "color": "#dc3545"}),
                    html.Span(" - ", style={"fontSize": "36px", "margin": "0 5px"}),
                    html.Span("K", style={"fontSize": "36px", "fontStyle": "italic", "fontWeight": "bold", "color": "#ffc107"}),
                    html.Span("|", style={"fontSize": "36px", "fontWeight": "bold"}),
                ], style={
                    "padding": "25px",
                    "backgroundColor": "#f8f9fa",
                    "borderRadius": "10px",
                    "border": "3px solid #0066cc",
                    "boxShadow": "0 4px 6px rgba(0,0,0,0.1)",
                    "display": "inline-block"
                })
            ])
        else:
            # General case: power
            formula_html = html.Div([
                html.Div([
                    html.Span("y", style={"fontSize": "36px", "fontStyle": "italic", "color": "#0066cc"}),
                    html.Span(" = ", style={"fontSize": "36px", "margin": "0 10px"}),
                    html.Span(c_str, style={"fontSize": "36px", "fontWeight": "bold", "color": "#28a745"}),
                    html.Span(" × ", style={"fontSize": "36px", "margin": "0 5px"}),
                    html.Span("(", style={"fontSize": "36px"}),
                    html.Span("x", style={"fontSize": "36px", "fontStyle": "italic", "color": "#dc3545"}),
                    html.Span(" - ", style={"fontSize": "36px", "margin": "0 5px"}),
                    html.Span("K", style={"fontSize": "36px", "fontStyle": "italic", "fontWeight": "bold", "color": "#ffc107"}),
                    html.Span(")", style={"fontSize": "36px"}),
                    html.Sup(p_str, style={"fontSize": "24px", "fontWeight": "bold", "color": "#6f42c1", "marginLeft": "2px"}),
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
        
        # Error display
        error_html = ""
        if error_msg:
            error_html = dbc.Alert(error_msg, color="warning")
        
        return title_html, index_dict, formula_html, error_html
        
    except Exception as e:
        error_html = dbc.Alert(
            f"Error calculating index: {str(e)}",
            color="danger"
        )
        default_title = html.H1("Index Dashboard: y = c × (x - K)^p", className="text-center mb-4")
        return default_title, {}, "", error_html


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
        print(f"Date range: {df.index[0]} to {df.index[-1]}")
        print(f"Columns: {df.columns.tolist()}")
        print(f"Index column exists: {'index' in df.columns}")
        print(f"Spot column exists: {'spot' in df.columns}")
        print(f"Strike column exists: {'strike' in df.columns}")
        
        if 'index' not in df.columns or 'spot' not in df.columns:
            print("ERROR: Missing required columns!")
            return go.Figure()
        
        # Check for valid data
        valid_index = df['index'].notna().sum()
        valid_spot = df['spot'].notna().sum()
        print(f"Valid index values: {valid_index}/{len(df)}")
        print(f"Valid spot values: {valid_spot}/{len(df)}")
        
        if valid_index == 0 or valid_spot == 0:
            print("ERROR: No valid data to plot!")
            return go.Figure()
        
        # Create subplot with secondary y-axis
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        
        # Index on left y-axis (filter out NaN values)
        index_data = df[df['index'].notna()]
        if len(index_data) > 0:
            fig.add_trace(
                go.Scatter(
                    x=index_data.index,
                    y=index_data['index'],
                    name="Index",
                    line=dict(color="blue", width=2),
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
                    name="Spot Price",
                    line=dict(color="green", width=2),
                    mode='lines',
                ),
                secondary_y=True,
            )
        
        # Daily strike lines on right y-axis
        # Group by UTC date and plot horizontal lines for each full day
        if df.index.tz is None:
            df.index = df.index.tz_localize('UTC')
        else:
            df.index = df.index.tz_convert('UTC')
        
        df['utc_date'] = df.index.date
        unique_dates = sorted(df['utc_date'].unique())
        
        print(f"Plotting strikes for {len(unique_dates)} days")
        
        for date in unique_dates:
            day_data = df[df['utc_date'] == date]
            if len(day_data) > 0 and not pd.isna(day_data['strike'].iloc[0]):
                strike_value = day_data['strike'].iloc[0]
                day_start = day_data.index[0]
                day_end = day_data.index[-1]
                
                # Only show legend for first strike line
                show_legend = (date == unique_dates[0])
                
                fig.add_trace(
                    go.Scatter(
                        x=[day_start, day_end],
                        y=[strike_value, strike_value],
                        name="Daily Strike" if show_legend else "",
                        line=dict(color="orange", width=2, dash="dash"),
                        showlegend=show_legend,
                        legendgroup="strikes",
                        hovertemplate=f"Strike: ${strike_value:.2f}<br>Date: {date}<extra></extra>",
                    ),
                    secondary_y=True,
                )
        
        # Update axes
        fig.update_xaxes(title_text="Time (UTC)")
        fig.update_yaxes(title_text="Index Value", secondary_y=False)
        fig.update_yaxes(title_text="Spot Price / Strike (USD)", secondary_y=True)
        
        fig.update_layout(
            title="Index: y = c*(x-K)^p",
            height=600,
            hovermode='x unified'
        )
        
        return fig
        
    except Exception as e:
        print(f"Error updating chart: {e}")
        import traceback
        traceback.print_exc()
        return go.Figure()


@app.callback(
    Output("formula-property-chart", "figure"),
    [Input("c-input", "value"),
     Input("p-input", "value")]
)
def update_formula_property_chart(c, p):
    """Update the formula property chart showing mathematical behavior."""
    if c is None or p is None:
        return go.Figure()
    
    try:
        c = float(c)
        p = float(p)
        K = 3000.0  # Fixed strike for property chart
        x_min = 0.0
        x_max = 7000.0
        
        # Generate x values
        x = np.linspace(x_min, x_max, 500)
        
        # Calculate y values
        if abs(p - 1.0) < 1e-10:
            # Special case: absolute value
            y = c * np.abs(x - K)
        else:
            # General case: power
            diff = x - K
            # Check for negative values with non-integer p
            is_integer_p = abs(p - round(p)) < 1e-10
            if not is_integer_p and np.any(diff < 0):
                # For non-integer p with negative base, set to NaN
                y = np.where(diff >= 0, c * np.power(diff, p), np.nan)
            else:
                y = c * np.power(diff, p)
        
        # Create figure
        fig = go.Figure()
        
        # Plot the formula
        fig.add_trace(go.Scatter(
            x=x,
            y=y,
            mode='lines',
            name='Formula',
            line=dict(color='#0066cc', width=3),
            hovertemplate='x: %{x:.2f}<br>y: %{y:.4f}<extra></extra>'
        ))
        
        # Add vertical line at K
        fig.add_vline(
            x=K,
            line_dash="dash",
            line_color="orange",
            annotation_text=f"K = {K}",
            annotation_position="top right"
        )
        
        # Add horizontal line at y=0
        fig.add_hline(y=0, line_dash="dot", line_color="gray", opacity=0.5)
        
        # Update layout
        fig.update_layout(
            title=f"Formula Property: y = {c:.6f} × (x - {K})^({p:.2f})" if abs(p - 1.0) >= 1e-10 
                  else f"Formula Property: y = {c:.6f} × |x - {K}|",
            xaxis_title="x (Spot Price)",
            yaxis_title="y (Index Value)",
            height=500,
            hovermode='x unified',
            showlegend=True
        )
        
        return fig
        
    except Exception as e:
        print(f"Error updating formula property chart: {e}")
        import traceback
        traceback.print_exc()
        return go.Figure()


if __name__ == "__main__":
    print("Starting Index Dashboard...")
    print("Open http://127.0.0.1:8051 in your browser")
    app.run(debug=True, port=8051)

