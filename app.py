import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import date, timedelta

# ── Configuración de página ──────────────────────────────────────────────────
st.set_page_config(
    page_title="Simulador de Portafolio",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Simulador de Portafolio de Inversiones")
st.markdown("*Juego académico de finanzas universitario*")
st.divider()

# ── Inicializar session_state ────────────────────────────────────────────────
if "capital" not in st.session_state:
    st.session_state.capital = 100_000.0
if "portafolio" not in st.session_state:
    st.session_state.portafolio = {}   # {ticker: shares}
if "historial" not in st.session_state:
    st.session_state.historial = []    # list of trade dicts
if "puntaje" not in st.session_state:
    st.session_state.puntaje = 0

# ── Activos disponibles ──────────────────────────────────────────────────────
ACTIVOS = {
    "🍎 Apple (AAPL)":       "AAPL",
    "🔍 Google (GOOGL)":     "GOOGL",
    "⚡ Tesla (TSLA)":       "TSLA",
    "💰 Amazon (AMZN)":      "AMZN",
    "🏦 JPMorgan (JPM)":     "JPM",
    "🛢️ Ecopetrol (EC)":     "EC",
    "🥇 Oro (GLD)":          "GLD",
    "📊 S&P 500 ETF (SPY)":  "SPY",
}

# ── Función: obtener precio actual ───────────────────────────────────────────
@st.cache_data(ttl=300)
def get_price(ticker):
    try:
        data = yf.Ticker(ticker)
        price = data.fast_info["last_price"]
        return round(float(price), 2)
    except Exception:
        return None

@st.cache_data(ttl=300)
def get_history(ticker, periodo="6mo"):
    try:
        data = yf.download(ticker, period=periodo, progress=False, auto_adjust=True)
        return data["Close"]
    except Exception:
        return pd.Series(dtype=float)

# ── Panel izquierdo: estado del jugador ─────────────────────────────────────
col_left, col_right = st.columns([1, 2])

with col_left:
    st.subheader("💼 Tu Portafolio")
    st.metric("Capital disponible", f"${st.session_state.capital:,.2f}")

    # Valor del portafolio
    valor_activos = 0.0
    filas = []
    for ticker, shares in st.session_state.portafolio.items():
        precio = get_price(ticker)
        if precio and shares > 0:
            valor = shares * precio
            valor_activos += valor
            filas.append({"Activo": ticker, "Acciones": shares,
                          "Precio": f"${precio:,.2f}", "Valor": f"${valor:,.2f}"})

    valor_total = st.session_state.capital + valor_activos
    ganancia = valor_total - 100_000
    color = "normal" if ganancia >= 0 else "inverse"

    st.metric("Valor en activos", f"${valor_activos:,.2f}")
    st.metric("Patrimonio total", f"${valor_total:,.2f}",
              delta=f"${ganancia:,.2f} vs capital inicial",
              delta_color=color)

    if filas:
        st.dataframe(pd.DataFrame(filas), hide_index=True, use_container_width=True)
    else:
        st.info("Aún no tienes activos. ¡Empieza a invertir!")

    # Botón reiniciar
    if st.button("🔄 Reiniciar juego", use_container_width=True):
        st.session_state.capital = 100_000.0
        st.session_state.portafolio = {}
        st.session_state.historial = []
        st.session_state.puntaje = 0
        st.rerun()

# ── Panel derecho: mercado y operaciones ────────────────────────────────────
with col_right:
    tab1, tab2, tab3 = st.tabs(["🛒 Mercado", "📊 Análisis", "🏆 Resultados"])

    # ── TAB 1: Mercado ───────────────────────────────────────────────────────
    with tab1:
        st.subheader("Mercado en tiempo real")

        col_a, col_b = st.columns(2)
        with col_a:
            activo_nombre = st.selectbox("Selecciona un activo", list(ACTIVOS.keys()))
        
        ticker = ACTIVOS[activo_nombre]
        precio_actual = get_price(ticker)

        if precio_actual:
            with col_b:
                st.metric(f"Precio de {ticker}", f"${precio_actual:,.2f}")

            # Gráfica histórica
            hist = get_history(ticker)
            if not hist.empty:
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=hist.index, y=hist.values,
                    mode="lines", name=ticker,
                    line=dict(color="#00b4d8", width=2),
                    fill="tozeroy", fillcolor="rgba(0,180,216,0.1)"
                ))
                fig.update_layout(
                    title=f"Precio histórico — {ticker} (6 meses)",
                    xaxis_title="Fecha", yaxis_title="Precio (USD)",
                    height=300, margin=dict(l=0, r=0, t=40, b=0),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)"
                )
                st.plotly_chart(fig, use_container_width=True)

            # Operaciones
            st.subheader("Realizar operación")
            col_c, col_d, col_e = st.columns(3)
            with col_c:
                operacion = st.radio("Tipo", ["🟢 Comprar", "🔴 Vender"])
            with col_d:
                cantidad = st.number_input("Cantidad de acciones", min_value=1, value=1, step=1)
            with col_e:
                costo_total = precio_actual * cantidad
                st.metric("Costo total", f"${costo_total:,.2f}")

            if st.button("✅ Ejecutar operación", use_container_width=True, type="primary"):
                if "Comprar" in operacion:
                    if costo_total > st.session_state.capital:
                        st.error("❌ Capital insuficiente.")
                    else:
                        st.session_state.capital -= costo_total
                        st.session_state.portafolio[ticker] = (
                            st.session_state.portafolio.get(ticker, 0) + cantidad
                        )
                        st.session_state.historial.append({
                            "Operación": "COMPRA", "Ticker": ticker,
                            "Acciones": cantidad, "Precio": precio_actual,
                            "Total": costo_total
                        })
                        st.success(f"✅ Compraste {cantidad} acciones de {ticker} por ${costo_total:,.2f}")
                        st.rerun()
                else:
                    disponibles = st.session_state.portafolio.get(ticker, 0)
                    if cantidad > disponibles:
                        st.error(f"❌ Solo tienes {disponibles} acciones de {ticker}.")
                    else:
                        st.session_state.capital += costo_total
                        st.session_state.portafolio[ticker] = disponibles - cantidad
                        st.session_state.historial.append({
                            "Operación": "VENTA", "Ticker": ticker,
                            "Acciones": cantidad, "Precio": precio_actual,
                            "Total": costo_total
                        })
                        st.success(f"✅ Vendiste {cantidad} acciones de {ticker} por ${costo_total:,.2f}")
                        st.rerun()
        else:
            st.error("No se pudo obtener el precio. Verifica tu conexión.")

    # ── TAB 2: Análisis ──────────────────────────────────────────────────────
    with tab2:
        st.subheader("Análisis de tu portafolio")

        if not st.session_state.portafolio or all(v == 0 for v in st.session_state.portafolio.values()):
            st.info("Compra activos para ver el análisis.")
        else:
            # Pie chart de distribución
            labels, values = [], []
            for tick, shares in st.session_state.portafolio.items():
                if shares > 0:
                    p = get_price(tick)
                    if p:
                        labels.append(tick)
                        values.append(shares * p)

            if labels:
                fig_pie = px.pie(
                    names=labels, values=values,
                    title="Distribución del portafolio",
                    color_discrete_sequence=px.colors.sequential.Blues_r
                )
                st.plotly_chart(fig_pie, use_container_width=True)

                # Métricas de riesgo
                st.subheader("📐 Métricas de riesgo")
                retornos = []
                for tick in labels:
                    h = get_history(tick)
                    if not h.empty:
                        r = h.pct_change().dropna()
                        retornos.append(r)

                if retornos:
                    ret_df = pd.concat(retornos, axis=1)
                    ret_df.columns = labels
                    pesos = np.array(values) / sum(values)
                    ret_port = ret_df.mean() * 252
                    vol_port = ret_df.std() * np.sqrt(252)

                    col_m1, col_m2 = st.columns(2)
                    for i, tick in enumerate(labels):
                        with (col_m1 if i % 2 == 0 else col_m2):
                            st.metric(
                                f"Retorno anualizado {tick}",
                                f"{ret_port[tick]*100:.1f}%",
                                delta=f"Vol: {vol_port[tick]*100:.1f}%"
                            )

        # Historial de operaciones
        if st.session_state.historial:
            st.subheader("📋 Historial de operaciones")
            st.dataframe(pd.DataFrame(st.session_state.historial),
                         hide_index=True, use_container_width=True)

    # ── TAB 3: Resultados ────────────────────────────────────────────────────
    with tab3:
        st.subheader("🏆 Resultados finales")

        ganancia_pct = ((valor_total - 100_000) / 100_000) * 100

        if ganancia_pct >= 15:
            nivel = "🥇 Experto en finanzas"
            msg = "¡Rendimiento excepcional! Dominas la gestión de portafolios."
        elif ganancia_pct >= 5:
            nivel = "🥈 Inversor competente"
            msg = "Buen trabajo. Superaste el mercado en muchos escenarios."
        elif ganancia_pct >= 0:
            nivel = "🥉 Inversor prudente"
            msg = "Conservaste tu capital. La gestión del riesgo es clave."
        else:
            nivel = "📚 En aprendizaje"
            msg = "Perdiste capital, pero aprendiste lecciones valiosas."

        st.markdown(f"## {nivel}")
        st.info(msg)

        col_r1, col_r2, col_r3 = st.columns(3)
        col_r1.metric("Capital inicial", "$100,000.00")
        col_r2.metric("Patrimonio final", f"${valor_total:,.2f}")
        col_r3.metric("Rendimiento", f"{ganancia_pct:.2f}%",
                      delta_color="normal" if ganancia_pct >= 0 else "inverse")

        # Comparar con Buy & Hold del S&P 500
        spy_hist = get_history("SPY")
        if not spy_hist.empty and len(spy_hist) >= 2:
            spy_ret = ((spy_hist.iloc[-1] - spy_hist.iloc[0]) / spy_hist.iloc[0]) * 100
            st.divider()
            st.subheader("📊 Comparación con el mercado")
            col_cmp1, col_cmp2 = st.columns(2)
            col_cmp1.metric("Tu rendimiento", f"{ganancia_pct:.2f}%")
            col_cmp2.metric("S&P 500 (6 meses)", f"{float(spy_ret):.2f}%")

            diferencia = ganancia_pct - float(spy_ret)
            if diferencia > 0:
                st.success(f"✅ ¡Superaste al mercado por {diferencia:.2f} puntos porcentuales!")
            else:
                st.warning(f"⚠️ El mercado te superó por {abs(diferencia):.2f} puntos porcentuales.")

        # Preguntas de reflexión académica
        st.divider()
        st.subheader("📝 Reflexión académica")
        st.markdown("""
        Responde estas preguntas en tu informe:
        1. ¿Cómo diversificaste tu portafolio? ¿Por qué elegiste esos activos?
        2. ¿Qué relación observaste entre riesgo y retorno?
        3. ¿Tu estrategia superó al mercado (S&P 500)? ¿Por qué crees que ocurrió?
        4. ¿Qué harías diferente en una segunda simulación?
        """)
