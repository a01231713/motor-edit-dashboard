from pathlib import Path
import pandas as pd

# Buscamos los CSV en la carpeta que está junto a este script
# Buscamos la carpeta de INEGI dentro del proyecto
carpeta_proyecto = Path(__file__).resolve().parent
carpeta_ventas = next(
    carpeta_proyecto.glob("conjunto_de_datos_raiavl_mensual_venta_csv*/conjunto_de_datos")
)

# Abrimos un CSV por año, desde 2016 hasta 2026
tablas_por_anio = []

for anio in range(2016, 2027):
    archivo = carpeta_ventas / f"raiavl_venta_mensual_tr_cifra_{anio}.csv"
    tabla_del_anio = pd.read_csv(archivo, encoding="utf-8-sig")
    tablas_por_anio.append(tabla_del_anio)

# Juntamos todos los años en una sola tabla
ventas = pd.concat(tablas_por_anio, ignore_index=True)

# Revisamos cuántas filas cargamos y cuántos meses hay en cada año
print("Filas cargadas:", len(ventas))
print("\nMeses disponibles por año:")
print(ventas.groupby("ANIO")["ID_MES"].nunique())

# Contamos cuántos valores faltan en cada columna
print("\nValores faltantes por columna:")
print(ventas.isna().sum())

# Contamos las filas que se repiten exactamente
print("\nFilas duplicadas exactas:", ventas.duplicated().sum())

# Revisamos si hay filas con unidades negativas y cuánto suman
ventas_negativas = ventas[ventas["UNI_VEH"] < 0]
print("\nFilas con unidades negativas:", len(ventas_negativas))
print("Total de unidades negativas:", ventas_negativas["UNI_VEH"].sum())

# Revisamos qué estatus tienen los datos de cada año
print("\nEstatus por año:")
print(pd.crosstab(ventas["ANIO"], ventas["ESTATUS"]))

# Sumamos las unidades vendidas por segmento para ver qué categorías trae INEGI
ventas_por_segmento = ventas.groupby("SEGMENTO", dropna=False)["UNI_VEH"].sum()
ventas_por_segmento = ventas_por_segmento.sort_values(ascending=False)

print("\nUnidades reportadas por segmento, enero 2016 a octubre 2026:")
print(ventas_por_segmento)

# Buscamos etiquetas que podrían ser totales ya calculados
columnas = ["MARCA", "MODELO", "SEGMENTO"]
posibles_totales = ventas[columnas].apply(
    lambda columna: columna.str.contains(r"\b(?:total|subtotal)\b", case=False, na=False)
)

print("\nFilas con posible etiqueta de total:", posibles_totales.any(axis=1).sum())

# Creamos una fecha que combine el año y el mes de cada registro
ventas["FECHA"] = pd.to_datetime(
    {"year": ventas["ANIO"], "month": ventas["ID_MES"], "day": 1}
)
# Dejamos una sola copia de cada fila idéntica
ventas = ventas.drop_duplicates()

# Sumamos las ventas de todos los modelos de cada segmento en cada mes
ventas_mensuales = (
    ventas.groupby(["FECHA", "SEGMENTO"], as_index=False)["UNI_VEH"]
    .sum()
)

print("\nVentas mensuales por segmento:")
print(ventas_mensuales.head(10).to_string(index=False))

# Volvemos a mostrar estas dos revisiones al final de la terminal
print("\nValores faltantes en toda la tabla:", ventas.isna().sum().sum())
print("Filas duplicadas exactas:", ventas.duplicated().sum())

# Usamos 2016–2025 porque son años con los 12 meses disponibles
temporadas = ventas_mensuales[ventas_mensuales["FECHA"].dt.year <= 2025].copy()

temporadas["ANIO"] = temporadas["FECHA"].dt.year
temporadas["MES"] = temporadas["FECHA"].dt.month

# Calculamos el promedio mensual de cada segmento en cada año
temporadas["PROMEDIO_MENSUAL"] = (
    temporadas.groupby(["ANIO", "SEGMENTO"])["UNI_VEH"].transform("mean")
)

# 100 significa que ese mes vendió lo mismo que el promedio
temporadas["INDICE"] = (
    temporadas["UNI_VEH"] / temporadas["PROMEDIO_MENSUAL"] * 100
)

print("\nÍndice de ventas por mes y segmento:")
print(temporadas.head(10).round({"PROMEDIO_MENSUAL": 1, "INDICE": 1}).to_string(index=False))
# Juntamos todos los eneros, todos los febreros, etc., por segmento
resumen_temporada = temporadas.pivot_table(
    index="SEGMENTO",
    columns="MES",
    values="INDICE",
    aggfunc="mean"
)

print("\nÍndice promedio por segmento y mes (2016–2025):")
print(resumen_temporada.round(1).to_string())

# Buscamos el índice más alto de cada segmento en cada año
indice_maximo = temporadas.groupby(["ANIO", "SEGMENTO"])["INDICE"].transform("max")

# Guardamos el mes ganador de cada año. Si hay empate, guardamos ambos.
meses_ganadores = temporadas[temporadas["INDICE"] == indice_maximo]

# Contamos en cuántos años ganó cada mes para cada segmento
frecuencia_picos = pd.crosstab(
    meses_ganadores["SEGMENTO"], meses_ganadores["MES"]
)

print("\nCuántas veces fue el mes de mayores ventas (2016–2025):")
print(frecuencia_picos.to_string())

# Comparamos enero a octubre en ambos años porque ahí termina el archivo de 2026
ventas_recientes = ventas[
    ventas["ANIO"].isin([2025, 2026]) & (ventas["ID_MES"] <= 10)
]

# Sumamos las unidades de cada segmento y ponemos un año en cada columna
comparacion_reciente = ventas_recientes.pivot_table(
    index="SEGMENTO",
    columns="ANIO",
    values="UNI_VEH",
    aggfunc="sum"
)

# Ordenamos del segmento más vendido al menos vendido en 2026
comparacion_reciente = comparacion_reciente.sort_values(2026, ascending=False)

print("\nVentas por segmento, enero a octubre de 2025 y 2026:")
print(comparacion_reciente.to_string())

# Revisamos marzo de cada año para el segmento de subcompactos
marzo_subcompactos = temporadas[
    (temporadas["SEGMENTO"] == "Subcompactos") & (temporadas["MES"] == 3)
]

# Un índice mayor a 100 indica que marzo superó el promedio de ese año
anios_arriba_del_promedio = (marzo_subcompactos["INDICE"] > 100).sum()

print("\nSubcompactos en marzo, por año:")
print(marzo_subcompactos[["ANIO", "UNI_VEH", "INDICE"]].round(1).to_string(index=False))
print(f"Marzo superó el promedio en {anios_arriba_del_promedio} de {len(marzo_subcompactos)} años.")

import plotly.express as px

# Tomamos los índices mensuales de los dos segmentos de las guías
datos_grafica = resumen_temporada.loc[["SUV's", "Subcompactos"]].T
datos_grafica = datos_grafica.rename(
    columns={"SUV's": "SUVs", "Subcompactos": "Subcompacts"}
)

# Ponemos los nombres de los meses en inglés
datos_grafica.index = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
]

grafica = px.line(
    datos_grafica,
    markers=True,
    title="SUV and subcompact sales peak in December",
    labels={
        "index": "Month",
        "value": "Average sales index",
        "SEGMENTO": "Vehicle segment"
    }
)

grafica.add_hline(y=100, line_dash="dash", annotation_text="Monthly average")
# grafica.show()

# Tomamos las ventas de enero a octubre de 2026 que ya calculamos
datos_barras = comparacion_reciente[2026].reset_index()
datos_barras.columns = ["Vehicle segment", "Units sold"]

# Resaltamos los dos segmentos que vamos a cubrir
datos_barras["Buying guide"] = datos_barras["Vehicle segment"].isin(
    ["SUV's", "Subcompactos"]
)

grafica_segmentos = px.bar(
    datos_barras,
    x="Vehicle segment",
    y="Units sold",
    color="Buying guide",
    color_discrete_map={True: "#2563EB", False: "#C5CDD7"},
    title="SUVs and subcompacts led reported sales, Jan–Oct 2026"
)

grafica_segmentos.update_layout(showlegend=False)
# grafica_segmentos.show()
# grafica.show()
# grafica_segmentos.show()
