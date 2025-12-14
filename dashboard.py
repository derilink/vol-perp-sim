"""
Interactive Plotly Dash dashboard for Vol-Perp simulation.
"""
import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from data_fetcher import prepare_simulation_data
from simulator import simulate_market_over_time, create_eth_market_config
from datetime import datetime, timedelta


# Initialize Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

# App layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("Volatility Perpetual (Vol-Perp) Dashboard",
                    className="text-center mb-4"),
            html.P("Interactive simulation of ETH Vol-Perp with 10-minute strike resets and funding",
                   className="text-center text-muted mb-4"),
        ])
    ]),

    # Controls Panel
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Simulation Controls"),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.Label("Days of Data:", className="fw-bold"),
                            dcc.Slider(
                                id="days-slider",
                                min=1,
                                max=7,
                                step=1,
                                value=2,
                                marks={i: f"{i}d" for i in range(1, 8)},
                            ),
                        ], md=4),
                        dbc.Col([
                            html.Label("Contract Scaling (c):",
                                       className="fw-bold"),
                            dcc.Input(
                                id="c-input",
                                type="number",
                                value=1e-6,
                                step=1e-7,
                                style={"width": "100%"},
                            ),
                        ], md=4),
                        dbc.Col([
                            html.Label("Risk Premium (λ):",
                                       className="fw-bold"),
                            dcc.Input(
                                id="lambda-input",
                                type="number",
                                value=0.1,
                                step=0.01,
                                style={"width": "100%"},
                            ),
                        ], md=4),
                    ]),
                    html.Hr(),
                    dbc.Row([
                        dbc.Col([
                            html.Label("Position Entry Time:",
                                       className="fw-bold"),
                            dcc.Slider(
                                id="entry-time-slider",
                                min=0,
                                max=100,
                                value=10,
                                marks={i*10: f"{i*10}%" for i in range(11)},
                                tooltip={"placement": "bottom",
                                         "always_visible": True},
                            ),
                        ], md=6),
                        dbc.Col([
                            html.Label("Position Size:", className="fw-bold"),
                            dcc.Input(
                                id="position-size-input",
                                type="number",
                                value=1.0,
                                step=0.1,
                                style={"width": "100%"},
                            ),
                            html.Label("Position Type:",
                                       className="fw-bold mt-2"),
                            dcc.RadioItems(
                                id="position-type-radio",
                                options=[
                                    {"label": "Long", "value": True},
                                    {"label": "Short", "value": False},
                                ],
                                value=True,
                                inline=True,
                            ),
                        ], md=6),
                    ]),
                    html.Hr(),
                    dbc.Button("Run Simulation", id="run-button",
                               color="primary", className="w-100"),
                ])
            ], className="mb-4"),
        ])
    ]),

    # Stats Row
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5("Current Mark Price", className="card-title"),
                    html.H3(id="mark-price-stat", className="text-primary"),
                ])
            ])
        ], md=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5("Funding Rate (10min)", className="card-title"),
                    html.H3(id="funding-rate-stat", className="text-info"),
                ])
            ])
        ], md=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5("Total PnL", className="card-title"),
                    html.H3(id="total-pnl-stat", className="text-success"),
                ])
            ])
        ], md=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5("ROI %", className="card-title"),
                    html.H3(id="roi-stat", className="text-warning"),
                ])
            ])
        ], md=3),
    ], className="mb-4"),

    # Charts
    dbc.Row([
        dbc.Col([
            dcc.Graph(id="price-chart"),
        ])
    ], className="mb-4"),

    dbc.Row([
        dbc.Col([
            dcc.Graph(id="mark-components-chart"),
        ], md=6),
        dbc.Col([
            dcc.Graph(id="pnl-chart"),
        ], md=6),
    ], className="mb-4"),

    dbc.Row([
        dbc.Col([
            dcc.Graph(id="funding-chart"),
        ])
    ], className="mb-4"),

    # Store for simulation data
    dcc.Store(id="simulation-data-store"),

], fluid=True)


@app.callback(
    [Output("simulation-data-store", "data"),
     Output("mark-price-stat", "children"),
     Output("funding-rate-stat", "children"),
     Output("total-pnl-stat", "children"),
     Output("roi-stat", "children")],
    [Input("run-button", "n_clicks")],
    [State("days-slider", "value"),
     State("c-input", "value"),
     State("lambda-input", "value"),
     State("entry-time-slider", "value"),
     State("position-size-input", "value"),
     State("position-type-radio", "value")]
)
def run_simulation(n_clicks, days, c, lambda_val, entry_percent, position_size, is_long):
    """Run simulation and update stats."""
    if n_clicks is None:
        return {}, "$0.00", "$0.00", "$0.00", "0.00%"

    try:
        # Fetch data
        print(f"Fetching {days} days of ETH data...")
        price_data = prepare_simulation_data(
            symbol="ETH/USD", exchange_name="coinbase", days=days, timeframe="1m")

        # Create config
        config = create_eth_market_config(c=c, lambda_risk_premium=lambda_val)

        # Calculate entry time
        total_periods = len(price_data)
        entry_index = int(total_periods * entry_percent / 100)
        entry_time = price_data.index[entry_index] if entry_index < total_periods else price_data.index[0]

        # Run simulation
        print("Running simulation...")
        results = simulate_market_over_time(
            price_data=price_data,
            config=config,
            position_entry_time=entry_time,
            position_size=position_size,
            position_is_long=is_long
        )

        # Convert to dict for storage
        results_dict = results.reset_index().to_dict('records')

        # Calculate stats
        final_mark = results['mark_price'].iloc[-1]
        final_funding = results['funding_rate'].iloc[-1]
        final_pnl = results['position_total_pnl'].iloc[-1]

        # Calculate ROI (entry mark * size as cost basis)
        entry_mark = results[results.index >=
                             entry_time]['mark_price'].iloc[0] if entry_time in results.index else results['mark_price'].iloc[0]
        cost_basis = entry_mark * abs(position_size)
        roi = (final_pnl / cost_basis * 100) if cost_basis > 0 else 0.0

        return (
            results_dict,
            f"${final_mark:.4f}",
            f"${final_funding:.4f}",
            f"${final_pnl:.2f}",
            f"{roi:.2f}%"
        )
    except Exception as e:
        print(f"Error in simulation: {e}")
        import traceback
        traceback.print_exc()
        return {}, f"Error: {str(e)}", "$0.00", "$0.00", "0.00%"


@app.callback(
    Output("price-chart", "figure"),
    [Input("simulation-data-store", "data")]
)
def update_price_chart(data):
    """Update price chart."""
    if not data:
        return go.Figure()

    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # Spot price
    fig.add_trace(
        go.Scatter(
            x=df['timestamp'],
            y=df['spot'],
            name="Spot Price",
            line=dict(color="blue", width=2),
        ),
        secondary_y=False,
    )

    # Strike price
    fig.add_trace(
        go.Scatter(
            x=df['timestamp'],
            y=df['strike'],
            name="Strike (resets every 10min)",
            line=dict(color="orange", width=1, dash="dash"),
        ),
        secondary_y=False,
    )

    # Mark price (on secondary y-axis)
    fig.add_trace(
        go.Scatter(
            x=df['timestamp'],
            y=df['mark_price'],
            name="Mark Price",
            line=dict(color="green", width=2),
        ),
        secondary_y=True,
    )

    # Mark strike resets using shapes instead of vlines
    reset_indices = df[df['strike_epoch'].diff() > 0].index
    if len(reset_indices) > 0:
        reset_times = df.loc[reset_indices, 'timestamp']
        for reset_time in reset_times:
            # Use add_shape instead of add_vline for better compatibility
            fig.add_shape(
                type="line",
                x0=reset_time,
                x1=reset_time,
                y0=0,
                y1=1,
                yref="paper",
                line=dict(color="gray", width=1, dash="dot"),
                opacity=0.3,
            )

    fig.update_xaxes(title_text="Time")
    fig.update_yaxes(title_text="Spot/Strike Price (USD)", secondary_y=False)
    fig.update_yaxes(title_text="Mark Price (USD)", secondary_y=True)
    fig.update_layout(
        title="Price Evolution: Spot, Strike, and Mark",
        height=400,
        hovermode='x unified'
    )

    return fig


@app.callback(
    Output("mark-components-chart", "figure"),
    [Input("simulation-data-store", "data")]
)
def update_mark_components_chart(data):
    """Update mark price components chart."""
    if not data:
        return go.Figure()

    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    fig = go.Figure()

    # Intrinsic
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['intrinsic_price'],
        name="Intrinsic: c(S-K)²",
        fill='tonexty',
        line=dict(color="purple"),
    ))

    # Variance term
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['variance_term'],
        name="Variance Term",
        fill='tonexty',
        line=dict(color="blue"),
    ))

    # Risk premium
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['phi'],
        name="Risk Premium (φ)",
        fill='tonexty',
        line=dict(color="red"),
    ))

    # Total mark
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['mark_price'],
        name="Total Mark Price",
        line=dict(color="green", width=3),
    ))

    fig.update_layout(
        title="Mark Price Components",
        xaxis_title="Time",
        yaxis_title="Price",
        height=350,
        hovermode='x unified'
    )

    return fig


@app.callback(
    Output("pnl-chart", "figure"),
    [Input("simulation-data-store", "data")]
)
def update_pnl_chart(data):
    """Update PnL chart."""
    if not data:
        return go.Figure()

    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    fig = go.Figure()

    # Unrealized PnL
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['position_unrealized_pnl'],
        name="Unrealized PnL",
        line=dict(color="blue"),
    ))

    # Funding PnL
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['position_funding_pnl'],
        name="Funding PnL",
        line=dict(color="orange"),
    ))

    # Total PnL
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['position_total_pnl'],
        name="Total PnL",
        line=dict(color="green", width=3),
    ))

    # Zero line
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)

    fig.update_layout(
        title="Position PnL Breakdown",
        xaxis_title="Time",
        yaxis_title="PnL (USD)",
        height=350,
        hovermode='x unified'
    )

    return fig


@app.callback(
    Output("funding-chart", "figure"),
    [Input("simulation-data-store", "data")]
)
def update_funding_chart(data):
    """Update funding chart."""
    if not data:
        return go.Figure()

    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # Funding rate
    fig.add_trace(
        go.Scatter(
            x=df['timestamp'],
            y=df['funding_rate'],
            name="Funding Rate (per 10min)",
            line=dict(color="blue"),
        ),
        secondary_y=False,
    )

    # Cumulative funding index
    fig.add_trace(
        go.Scatter(
            x=df['timestamp'],
            y=df['cumulative_funding_index'],
            name="Cumulative Funding Index",
            line=dict(color="green"),
        ),
        secondary_y=True,
    )

    # Zero line
    fig.add_hline(y=0, line_dash="dash", line_color="gray",
                  opacity=0.5, secondary_y=False)

    fig.update_xaxes(title_text="Time")
    fig.update_yaxes(title_text="Funding Rate (USD)", secondary_y=False)
    fig.update_yaxes(title_text="Cumulative Index", secondary_y=True)
    fig.update_layout(
        title="Funding Rate and Cumulative Index",
        height=350,
        hovermode='x unified'
    )

    return fig


if __name__ == "__main__":
    print("Starting Vol-Perp Dashboard...")
    print("Open http://127.0.0.1:8050 in your browser")
    app.run(debug=True, port=8050)
