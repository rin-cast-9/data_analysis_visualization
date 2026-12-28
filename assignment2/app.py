import dash_draggable
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from dash import (
  ClientsideFunction,
  Dash,
  Input,
  Output,
  callback,
  clientside_callback,
  dcc,
  html,
  no_update,
)

df = px.data.gapminder()

METRICS = {
  "Population": "pop",
  "Life expectancy": "lifeExp",
  "GDP per capita": "gdpPercap",
}

METRIC_LABELS = {column: label for label, column in METRICS.items()}
COUNTRIES = sorted(df["country"].unique())
YEARS = [int(y) for y in sorted(df["year"].unique())]

metric_options = [
  {"label": label, "value": column} for label, column in METRICS.items()
]

FONT_STACK = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"

# Visual-only template: plotly_white + dashboard typography / transparent backgrounds
_dashboard_template = go.layout.Template(pio.templates["plotly_white"])
_dashboard_template.layout.update(
  font={"family": FONT_STACK, "size": 12, "color": "#334155"},
  title={"font": {"size": 14, "color": "#0f172a"}, "x": 0.01, "xanchor": "left"},
  # solid backgrounds: hover boxes (esp. "x unified") take their fill from these,
  # transparent values made the tooltips washed out / unreadable
  paper_bgcolor="#ffffff",
  plot_bgcolor="#ffffff",
  hoverlabel={
    "font": {"family": FONT_STACK, "size": 12, "color": "#0f172a"},
    "bgcolor": "#ffffff",
    "bordercolor": "#cbd5e1",
  },
  colorway=["#2563EB", "#F59E0B", "#10B981", "#8B5CF6", "#EC4899", "#06B6D4", "#EF4444", "#84CC16"],
)
_dashboard_template.layout.xaxis.update(gridcolor="#eef2f7", linecolor="#e2e8f0", zerolinecolor="#e2e8f0")
_dashboard_template.layout.yaxis.update(gridcolor="#eef2f7", linecolor="#e2e8f0", zerolinecolor="#e2e8f0")
pio.templates["dashboard"] = _dashboard_template

CHART_TEMPLATE = "dashboard"
GRAPH_CONFIG = {
  "displaylogo": False,
  "responsive": True,
  "modeBarButtonsToRemove": ["lasso2d", "select2d"],
}
COMMON_MARGIN = {"l": 40, "r": 20, "t": 56, "b": 36}
CONTINENT_COLORS = {
  "Asia": "#2563EB",
  "Africa": "#F59E0B",
  "Americas": "#10B981",
  "Europe": "#8B5CF6",
  "Oceania": "#EC4899",
}

# Order of the cards inside the grid (must match the children order below).
# NOTE: with Dash >= 3 the renderer wraps every child, so dash_draggable can no
# longer read the child's `id` and keys grid items by their *index* ("0", "1", ...).
# Layout entries must therefore use the index as `i`, otherwise react-grid-layout
# ignores them and falls back to tiny 1x1 stacked items.
CARD_ORDER = ["card-line", "card-bubble", "card-top15", "card-continent"]

GRID_COLS = {"lg": 12, "md": 12, "sm": 6, "xs": 4, "xxs": 2}
GRID_ROW_HEIGHT = 30  # used for the stacked (narrow screen) layouts
GRID_MARGIN = [14, 14]
# Rows used by the default wide layout. On wide screens the row height is
# computed in the browser (assets/dashboard.js) so these rows exactly fill the
# remaining viewport height -> the dashboard fits in one window, no scrolling.
GRID_FIT_ROWS = 20


def grid_item(card_id, x, y, w, h, min_w=1, min_h=1):
  return {
    "i": str(CARD_ORDER.index(card_id)),
    "x": x,
    "y": y,
    "w": w,
    "h": h,
    "minW": min_w,
    "minH": min_h,
  }


def stacked_layout(cols, min_w):
  heights = {"card-line": 11, "card-bubble": 12, "card-top15": 11, "card-continent": 10}
  min_heights = {"card-line": 9, "card-bubble": 10, "card-top15": 7, "card-continent": 7}
  layout, y = [], 0
  for card_id in CARD_ORDER:
    layout.append(
      grid_item(card_id, 0, y, cols, heights[card_id], min(min_w, cols), min_heights[card_id])
    )
    y += heights[card_id]
  return layout


# minW / minH guarantee the card controls always fit inside the card.
# Wide layout: 2 rows x 10 grid rows = GRID_FIT_ROWS.
DASHBOARD_LAYOUTS = {
  "lg": [
    grid_item("card-line", 0, 0, 6, 10, min_w=4, min_h=8),
    grid_item("card-bubble", 6, 0, 6, 10, min_w=4, min_h=8),
    grid_item("card-top15", 0, 10, 7, 10, min_w=4, min_h=6),
    grid_item("card-continent", 7, 10, 5, 10, min_w=3, min_h=6),
  ],
  "md": [
    grid_item("card-line", 0, 0, 6, 10, min_w=5, min_h=8),
    grid_item("card-bubble", 6, 0, 6, 10, min_w=5, min_h=8),
    grid_item("card-top15", 0, 10, 7, 10, min_w=5, min_h=6),
    grid_item("card-continent", 7, 10, 5, 10, min_w=4, min_h=6),
  ],
  "sm": stacked_layout(GRID_COLS["sm"], min_w=4),
  "xs": stacked_layout(GRID_COLS["xs"], min_w=4),
  "xxs": stacked_layout(GRID_COLS["xxs"], min_w=2),
}


def format_pop(value):
  if value >= 1e9:
    return f"{value / 1e9:.2f}B"
  if value >= 1e6:
    return f"{value / 1e6:.2f}M"
  if value >= 1e3:
    return f"{value / 1e3:.2f}K"
  return f"{value:,.0f}"


df["pop_fmt"] = df["pop"].map(format_pop)


app = Dash(__name__, title="World Demographics Dashboard")

app.layout = html.Div(
  className="dashboard-page",
  children=[
    html.Div(
      className="dashboard-header",
      children=[
        html.Div(
          className="header-text",
          children=[
            html.H1("World Demographics Dashboard", className="dashboard-title"),
            html.P(
              "Click any point on the trend chart or use the year slider to cross-filter every view.",
              className="dashboard-subtitle",
            ),
          ],
        ),
        html.Div(
          className="header-pills",
          children=[
            html.Span("Gapminder • 1952–2007", className="pill pill-accent"),
            html.Span(
              className="pill pill-hint",
              children=[
                html.Span("⠿", className="pill-icon"),
                "Drag cards by their top bar • resize from the corner",
              ],
            ),
          ],
        ),
      ],
    ),
    dcc.Store(
      id="grid-fit-config",
      data={
        "rows": GRID_FIT_ROWS,
        "margin": GRID_MARGIN[1],
        "fallbackRowHeight": GRID_ROW_HEIGHT,
        "minRowHeight": 14,
        "wideMinWidth": 996,  # container width of the 'md' breakpoint
      },
    ),
    html.Div(
      className="kpi-grid",
      children=[
        html.Div(
          className="kpi-card kpi-year",
          children=[
            html.Div("Selected Year", className="kpi-label"),
            html.Div(id="kpi-year", className="kpi-value"),
            html.Div("Snapshot for all views", className="kpi-caption"),
          ],
        ),
        html.Div(
          className="kpi-card kpi-pop",
          children=[
            html.Div("World Population", className="kpi-label"),
            html.Div(id="kpi-pop", className="kpi-value"),
            html.Div(f"Total across {len(COUNTRIES)} countries", className="kpi-caption"),
          ],
        ),
        html.Div(
          className="kpi-card kpi-life",
          children=[
            html.Div("Avg Life Expectancy", className="kpi-label"),
            html.Div(id="kpi-life-exp", className="kpi-value"),
            html.Div("Unweighted country mean", className="kpi-caption"),
          ],
        ),
        html.Div(
          className="kpi-card kpi-gdp",
          children=[
            html.Div("Avg GDP per Capita", className="kpi-label"),
            html.Div(id="kpi-gdp", className="kpi-value"),
            html.Div("Inflation-adjusted USD", className="kpi-caption"),
          ],
        ),
      ],
    ),
    html.Div(
      className="year-bar",
      children=[
        html.Div(
          className="year-bar-text",
          children=[
            html.Div("Year cross-filter", className="year-bar-label"),
            html.Div("Synced with trend chart clicks", className="year-bar-caption"),
          ],
        ),
        html.Div(
          className="year-bar-slider",
          children=dcc.Slider(
          id="year-selection",
          min=YEARS[0],
          max=YEARS[-1],
          step=None,
          value=YEARS[-1],
          marks={year: str(year) for year in YEARS},
          ),
        ),
      ],
    ),
    dash_draggable.ResponsiveGridLayout(
      id="dashboard-grid",
      className="dashboard-grid",
      layouts=DASHBOARD_LAYOUTS,
      gridCols=GRID_COLS,
      height=22,  # replaced on load by the viewport-fit row height
      margin=GRID_MARGIN,
      containerPadding=[0, 0],
      save=False,
      children=[
        html.Div(
          id="card-line",
          className="dashboard-card",
          children=[
            html.Div(
              className="card-drag-handle",
              children=[
                html.Span("Country Trends Over Time", className="card-title"),
              ],
            ),
            html.Div(
              className="controls-row",
              children=[
                html.Div(
                  className="control-group wide",
                  children=[
                    html.Label("Countries", className="control-label"),
                    dcc.Dropdown(
                      options=COUNTRIES,
                      value=["Japan", "Korea, Rep."],
                      id="country-selection",
                      multi=True,
                      placeholder="Select one or more countries...",
                    ),
                  ],
                ),
                html.Div(
                  className="control-group",
                  children=[
                    html.Label("Y-Axis Metric", className="control-label"),
                    dcc.Dropdown(
                      options=metric_options,
                      value="lifeExp",
                      id="line-y-selection",
                      clearable=False,
                    ),
                  ],
                ),
              ],
            ),
            dcc.Graph(
              id="line-chart",
              className="chart-fill",
              responsive=True,
              config=GRAPH_CONFIG,
            ),
          ],
        ),
        html.Div(
          id="card-bubble",
          className="dashboard-card",
          children=[
            html.Div(
              className="card-drag-handle",
              children=[
                html.Span("Global Indicator Explorer", className="card-title"),
              ],
            ),
            html.Div(
              className="controls-row",
              children=[
                html.Div(
                  className="control-group",
                  children=[
                    html.Label("X-Axis", className="control-label"),
                    dcc.Dropdown(
                      options=metric_options,
                      value="gdpPercap",
                      id="bubble-x-selection",
                      clearable=False,
                    ),
                  ],
                ),
                html.Div(
                  className="control-group",
                  children=[
                    html.Label("Y-Axis", className="control-label"),
                    dcc.Dropdown(
                      options=metric_options,
                      value="lifeExp",
                      id="bubble-y-selection",
                      clearable=False,
                    ),
                  ],
                ),
                html.Div(
                  className="control-group",
                  children=[
                    html.Label("Bubble Size", className="control-label"),
                    dcc.Dropdown(
                      options=metric_options,
                      value="pop",
                      id="bubble-size-selection",
                      clearable=False,
                    ),
                  ],
                ),
              ],
            ),
            dcc.Graph(
              id="bubble-chart",
              className="chart-fill",
              responsive=True,
              config=GRAPH_CONFIG,
            ),
          ],
        ),
        html.Div(
          id="card-top15",
          className="dashboard-card",
          children=[
            html.Div(
              className="card-drag-handle",
              children=[
                html.Span("Top 15 Most Populous Countries", className="card-title"),
              ],
            ),
            dcc.Graph(
              id="top-population-chart",
              className="chart-fill",
              responsive=True,
              config=GRAPH_CONFIG,
            ),
          ],
        ),
        html.Div(
          id="card-continent",
          className="dashboard-card",
          children=[
            html.Div(
              className="card-drag-handle",
              children=[
                html.Span("Population Share by Continent", className="card-title"),
              ],
            ),
            dcc.Graph(
              id="continent-population-chart",
              className="chart-fill",
              responsive=True,
              config=GRAPH_CONFIG,
            ),
          ],
        ),
      ],
    ),
  ],
)


@callback(
  Output("year-selection", "value"),
  Input("line-chart", "clickData"),
  prevent_initial_call=True,
)
def sync_year_from_line_click(click_data):
  if not click_data or not click_data.get("points"):
    return no_update
  return int(click_data["points"][0]["x"])


@callback(
  Output("kpi-year", "children"),
  Output("kpi-pop", "children"),
  Output("kpi-life-exp", "children"),
  Output("kpi-gdp", "children"),
  Input("year-selection", "value"),
)
def update_kpis(selected_year):
  dff = df[df["year"] == selected_year]
  total_pop = format_pop(dff["pop"].sum())
  avg_life = f"{dff['lifeExp'].mean():.1f} yrs"
  avg_gdp = f"${dff['gdpPercap'].mean():,.0f}"

  return str(selected_year), total_pop, avg_life, avg_gdp


@callback(
  Output("line-chart", "figure"),
  Input("country-selection", "value"),
  Input("line-y-selection", "value"),
  Input("year-selection", "value"),
)
def update_line_chart(countries, y_axis, selected_year):
  if not countries:
    fig = px.line(
      title="Select at least one country to compare", template=CHART_TEMPLATE
    )
    fig.update_layout(margin=COMMON_MARGIN)

    return fig

  dff = df[df["country"].isin(countries)]

  fig = px.line(
    dff,
    x="year",
    y=y_axis,
    color="country",
    markers=True,
    custom_data=["pop_fmt"],
    template=CHART_TEMPLATE,
    labels={"year": "Year", y_axis: METRIC_LABELS[y_axis], "country": "Country"},
    title=f"{METRIC_LABELS[y_axis]} over time (click a point to select year)",
  )
  fig.add_vline(
    x=selected_year,
    line_dash="dash",
    line_color="#64748B",
    annotation_text=str(selected_year),
    annotation_position="top",
  )

  if y_axis == "pop":
    fig.update_traces(hovertemplate="%{fullData.name}: %{customdata[0]}<extra></extra>")
    fig.update_yaxes(exponentformat="B")
  elif y_axis == "lifeExp":
    fig.update_traces(hovertemplate="%{fullData.name}: %{y:.1f} yrs<extra></extra>")
  else:
    fig.update_traces(hovertemplate="%{fullData.name}: %{y:,.0f}<extra></extra>")

  fig.update_layout(
    hovermode="x unified",
    margin=COMMON_MARGIN,
    legend={
      "orientation": "h",
      "yanchor": "bottom",
      "y": 1.02,
      "xanchor": "right",
      "x": 1,
      "title_text": "",
    },
  )

  return fig


@callback(
  Output("bubble-chart", "figure"),
  Input("year-selection", "value"),
  Input("bubble-x-selection", "value"),
  Input("bubble-y-selection", "value"),
  Input("bubble-size-selection", "value"),
)
def update_bubble_chart(selected_year, x_axis, y_axis, size):
  dff = df[df["year"] == selected_year]

  fig = px.scatter(
    dff,
    x=x_axis,
    y=y_axis,
    size=size,
    color="continent",
    color_discrete_map=CONTINENT_COLORS,
    hover_name="country",
    custom_data=["country", "continent", "pop_fmt", "lifeExp", "gdpPercap"],
    log_x=x_axis in {"gdpPercap", "pop"},
    log_y=y_axis in {"gdpPercap", "pop"},
    size_max=50,
    template=CHART_TEMPLATE,
    labels={
      x_axis: METRIC_LABELS[x_axis],
      y_axis: METRIC_LABELS[y_axis],
      size: METRIC_LABELS[size],
      "continent": "Continent",
    },
    title=f"{METRIC_LABELS[y_axis]} vs {METRIC_LABELS[x_axis]} ({selected_year})",
  )

  fig.update_traces(
    marker={"opacity": 0.82, "line": {"width": 0.8, "color": "white"}},
    hovertemplate=(
      "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
      "Population: %{customdata[2]}<br>"
      "Life expectancy: %{customdata[3]:.1f} yrs<br>"
      "GDP per capita: $%{customdata[4]:,.0f}"
      "<extra></extra>"
    ),
  )

  if x_axis == "pop":
    fig.update_xaxes(exponentformat="B")

  if y_axis == "pop":
    fig.update_yaxes(exponentformat="B")

  fig.update_layout(
    margin=COMMON_MARGIN,
    legend={
      "orientation": "h",
      "yanchor": "bottom",
      "y": 1.02,
      "xanchor": "right",
      "x": 1,
      "title_text": "",
    },
  )

  return fig


@callback(Output("top-population-chart", "figure"), Input("year-selection", "value"))
def update_top_population_chart(selected_year):
  dff = df[df["year"] == selected_year]
  top15 = dff.nlargest(15, "pop").sort_values("pop").copy()

  fig = px.bar(
    top15,
    x="pop",
    y="country",
    color="continent",
    color_discrete_map=CONTINENT_COLORS,
    text="pop_fmt",
    custom_data=["country", "continent", "pop_fmt"],
    orientation="h",
    template=CHART_TEMPLATE,
    labels={"pop": "Population", "country": "", "continent": "Continent"},
    title=f"Top 15 countries by population ({selected_year})",
  )

  fig.update_traces(
    textposition="outside",
    cliponaxis=False,
    hovertemplate=(
      "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
      "Population: %{customdata[2]}"
      "<extra></extra>"
    ),
  )
  fig.update_xaxes(exponentformat="B")
  fig.update_yaxes(categoryorder="total ascending")
  fig.update_layout(showlegend=False, margin={"l": 40, "r": 52, "t": 56, "b": 36})

  return fig


@callback(
  Output("continent-population-chart", "figure"), Input("year-selection", "value")
)
def update_continent_population_chart(selected_year):
  dff = df[df["year"] == selected_year]
  continent_pop = dff.groupby("continent", as_index=False)["pop"].sum()
  continent_pop["pop_fmt"] = continent_pop["pop"].map(format_pop)

  fig = px.pie(
    continent_pop,
    names="continent",
    values="pop",
    color="continent",
    color_discrete_map=CONTINENT_COLORS,
    hole=0.4,
    template=CHART_TEMPLATE,
    title=f"Population by continent ({selected_year})",
  )

  fig.update_traces(
    customdata=continent_pop["pop_fmt"],
    textinfo="percent",
    textposition="inside",
    hovertemplate="<b>%{label}</b><br>Population: %{customdata} (%{percent})<extra></extra>",
  )
  fig.update_layout(
    margin=COMMON_MARGIN,
    uniformtext_minsize=11,
    uniformtext_mode="hide",
    legend={
      "orientation": "h",
      "yanchor": "top",
      "y": -0.05,
      "xanchor": "center",
      "x": 0.5,
      "title_text": "",
    },
  )

  return fig


# Layout only: size grid rows so the default dashboard fills exactly one window
clientside_callback(
  ClientsideFunction(namespace="layout", function_name="fitGridToViewport"),
  Output("dashboard-grid", "height"),
  Input("grid-fit-config", "data"),
)


if __name__ == "__main__":
  app.run(debug=True)
