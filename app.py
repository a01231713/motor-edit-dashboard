import streamlit as st
import plotly.graph_objects as go
from revisar_datos import (
    comparacion_reciente,
    grafica,
    grafica_segmentos,
    temporadas,
    ventas,
    ventas_mensuales,
)

st.set_page_config(page_title="Motor Edit | Buying Guides", layout="wide")
portada, temas, calendario, explorar, evidencia = st.tabs([
    "Overview",
    "What to cover",
    "When to publish",
    "Explore models",
    "Evidence & method"
])
portada.markdown("""
<style>
.block-container {max-width: 1120px; padding-top: 5rem;}
.motor-cover {
    background: linear-gradient(120deg, #101827, #203757);
    border-left: 5px solid #70B5FF;
    border-radius: 16px;
    padding: clamp(24px, 5vw, 56px);
    margin-bottom: 24px;
    color: #FFFFFF;
}
.motor-logo {
    display: inline-block;
    border: 1px solid #70B5FF;
    border-radius: 6px;
    padding: 6px 10px;
    font-weight: 800;
    letter-spacing: .15em;
    color: #FFFFFF;
}
.motor-logo span {color: #A9D4FF;}
.motor-cover h1 {
    color: #FFFFFF;
    font-size: clamp(2rem, 5vw, 4rem);
    line-height: 1.05;
    margin: 18px 0 12px;
    max-width: 750px;
}
.motor-cover p {color: #DBEAFE; max-width: 620px; margin: 0;}
</style>

<div class="motor-cover">
    <div class="motor-logo">MOTOR <span>/</span> EDIT</div>
    <h1>When should we publish our car buying guides?</h1>
    <p>As Motor Edit’s data analyst, I use Mexico’s reported vehicle sales to help our editor decide which two video buying guides to produce and when to publish them.</p>
</div>
""", unsafe_allow_html=True)

# Calculamos las cifras de las tarjetas a partir de la comparación existente
def mostrar_tarjeta(columna, segmento, titulo):
    ventas_2025 = comparacion_reciente.loc[segmento, 2025]
    ventas_2026 = comparacion_reciente.loc[segmento, 2026]
    cambio = (ventas_2026 / ventas_2025 - 1) * 100
    with columna:
        with st.container(border=True):
            st.metric(titulo, f"{ventas_2026:,}", f"{cambio:+.1f}% vs. Jan–Oct 2025")
            st.caption("Reported units sold · Jan–Oct 2026")

izquierda, derecha = portada.columns(2)
mostrar_tarjeta(izquierda, "SUV's", "SUVs")
mostrar_tarjeta(derecha, "Subcompactos", "Subcompacts")

with temas:
    # Traducimos las etiquetas sin cambiar las categorías de la base
    traducciones = {
        "SUV's": "SUVs",
        "Subcompactos": "Subcompacts",
        "Pick Ups": "Pickups",
        "Compactos": "Compacts",
        "De Lujo": "Luxury",
        "Deportivos": "Sports cars",
    }
    barras = go.Figure(grafica_segmentos)
    for barra in barras.data:
        barra.x = [traducciones.get(nombre, nombre) for nombre in barra.x]
        barra.hovertemplate = "%{x}<br>%{y:,.0f} units<extra></extra>"
    st.plotly_chart(barras)
    st.caption("Source: INEGI RAIAVL. Totals cover brands that report to the registry.")

with calendario:
    # Estos filtros cambian la gráfica de temporada
    filtro_segmento, filtro_anios = st.columns(2)
    with filtro_segmento:
        segmento = st.radio(
            "Vehicle segment", ["Both segments", "SUVs", "Subcompacts"],
            horizontal=True
        )
    with filtro_anios:
        inicio, fin = st.slider("Years", 2016, 2025, (2016, 2025))

    datos_periodo = temporadas[temporadas["ANIO"].between(inicio, fin)]
    indices = datos_periodo.pivot_table(
        index="MES", columns="SEGMENTO", values="INDICE", aggfunc="mean"
    ).reindex(range(1, 13))

    nombres = {"SUVs": "SUV's", "Subcompacts": "Subcompactos"}
    lineas = go.Figure(grafica)

    for linea in lineas.data:
        linea.y = indices[nombres[linea.name]].tolist()
        linea.visible = segmento == "Both segments" or linea.name == segmento
        linea.line.dash = "solid" if linea.name == "SUVs" else "dash"
        linea.marker.symbol = "circle" if linea.name == "SUVs" else "diamond"
        linea.hovertemplate = "%{x}<br>Sales index: %{y:.1f}<extra>%{fullData.name}</extra>"

    lineas.update_layout(title=f"Average monthly sales index · {inicio}–{fin}")
    lineas.update_shapes(line_color="#8B95A5")
    st.plotly_chart(lineas)
    st.caption("Complete years only. 100 is the average month for each segment and year.")

    st.subheader("November publishing calendar")
    st.caption("Recommendation based on reported sales patterns from 2016–2025.")

    guia_suv, guia_subcompactos = st.columns(2)

    with guia_suv:
        with st.container(border=True):
            st.caption("EARLY NOVEMBER")
            st.markdown("### SUV buying guide")
            st.write(
                "Publish early: SUV sales are already above their monthly "
                "average in November and peak in December on average."
            )

    with guia_subcompactos:
        with st.container(border=True):
            st.caption("LATE NOVEMBER")
            st.markdown("### Subcompact buying guide")
            st.write(
                "Give the SUV guide some space, then publish the subcompact "
                "guide ahead of its strongest sales month, December."
            )

    st.caption("Use audience data to choose the exact release dates.")
with evidencia:
    st.subheader("Data and method")
    st.markdown("""
**Source.** [INEGI RAIAVL](https://www.inegi.org.mx/datosprimarios/iavl/).
Monthly light-vehicle retail sales in Mexico, January 2016 to October 2026.

**Sales comparison.** We compare January–October 2025 with the same months
in 2026 because the 2026 file ends in October.

**Seasonality.** We divide each month's sales by the monthly average for
the same segment and year, then multiply by 100. An index of 120 means
sales were 20% above that average. This analysis uses complete years only.

**Coverage.** The figures cover brands that report to INEGI. Reporting
coverage can change over time. The sales file does not include prices,
inventory, or audience interest.
""")

with temas:
    st.subheader("How have vehicle sales changed since 2016?")

    # Sumamos las ventas de todos los segmentos para cada mes
    mercado_mensual = ventas_mensuales.groupby("FECHA")["UNI_VEH"].sum().sort_index()

    tendencia = go.Figure(go.Scatter(
        x=mercado_mensual.index,
        y=mercado_mensual.tolist(),
        mode="lines",
        line=dict(color="#70B5FF", width=2),
        hovertemplate="%{x|%b %Y}<br>%{y:,.0f} units<extra></extra>"
    ))
    tendencia.update_layout(xaxis_title="Month", yaxis_title="Reported units sold")
    tendencia.add_vrect(
        x0="2020-03-01", x1="2020-12-31",
        fillcolor="#8B95A5", opacity=0.20, line_width=0,
        annotation_text="2020 pandemic"
    )
    tendencia.add_vrect(
        x0="2021-01-01", x1="2022-12-31",
        fillcolor="#8B95A5", opacity=0.14, line_width=0,
        annotation_text="2021–2022 chip shortage"
    )

    st.plotly_chart(tendencia)
    st.caption(
        "INEGI RAIAVL · Jan 2016–Oct 2026. "
        "The shaded periods provide context for the sales trend."
    )

with explorar:
    st.subheader("Which models should we feature?")
    st.caption("Compare reported model sales from January to October.")

    col_segmento, col_anio, col_marca = st.columns(3)
    segmentos = {"SUVs": "SUV's", "Subcompacts": "Subcompactos"}

    segmento = col_segmento.selectbox("Vehicle segment", list(segmentos))
    anio = col_anio.selectbox("Sales year · Jan–Oct", [2026, 2025])

    seleccion = ventas[
        (ventas["SEGMENTO"] == segmentos[segmento])
        & (ventas["ANIO"] == anio)
        & (ventas["ID_MES"] <= 10)
    ].copy()

    marcas = sorted(seleccion["MARCA"].dropna().unique())
    marca = col_marca.selectbox("Brand", ["All brands", *marcas])

    if marca != "All brands":
        seleccion = seleccion[seleccion["MARCA"] == marca].copy()

    seleccion["MODELO"] = (
        seleccion["MODELO"].str.strip()
        .str.replace(r"[-*]+$", "", regex=True)
        .str.strip()
    )
    unidades = seleccion.groupby(["MARCA", "MODELO"])["UNI_VEH"].sum()
    modelos = unidades[unidades > 0].nlargest(10).sort_values().reset_index()

    if modelos.empty:
        st.info("No models with positive reported sales for this selection.")
    else:
        ranking = go.Figure(go.Bar(
            x=modelos["UNI_VEH"],
            y=modelos["MARCA"] + " " + modelos["MODELO"],
            orientation="h",
            marker_color="#70B5FF",
            text=modelos["UNI_VEH"].map("{:,}".format),
            textposition="auto",
            hovertemplate="%{y}<br>%{x:,.0f} units<extra></extra>"
        ))
        ranking.update_layout(
            title=f"Top models · {segmento} · Jan–Oct {anio}",
            xaxis_title="Reported units sold"
        )
        st.plotly_chart(ranking)

    st.caption("Source: INEGI RAIAVL. Results cover reporting brands.")
