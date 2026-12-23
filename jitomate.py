
import requests
import re
from bs4 import BeautifulSoup
from pathlib import Path
from statistics import mean
from datetime import datetime

URL = "https://preciosdemexico.mx/precio-del-jitomate-saladette-hoy/nayarit/"

ARCHIVO = Path("historial_jitomate.txt")

MESES = {
    "ene": "01", "feb": "02", "mar": "03",
    "abr": "04", "may": "05", "jun": "06",
    "jul": "07", "ago": "08", "sep": "09",
    "sept": "09", "oct": "10", "nov": "11",
    "dic": "12"
}


def convertir_fecha(fecha):
    partes = fecha.lower().replace(".", "").split()

    if len(partes) != 3:
        raise ValueError(f"Fecha no reconocida: {fecha}")

    dia, mes, anio = partes

    return f"{int(dia):02d}/{MESES[mes]}/{anio}"


def extraer_datos():
    respuesta = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    respuesta.raise_for_status()
    respuesta.encoding = respuesta.apparent_encoding

    soup = BeautifulSoup(respuesta.text, "html.parser")

    for tabla in soup.find_all("table"):
        encabezados = [
            celda.get_text(" ", strip=True).lower()
            for celda in tabla.find_all("th")
        ]

        if not all(
            campo in encabezados
            for campo in ["mercado", "precio por kg", "fecha"]
        ):
            continue

        indices = {
            nombre: encabezados.index(nombre)
            for nombre in ["precio por kg", "fecha"]
        }

        registros = []

        for fila in tabla.find_all("tr")[1:]:
            celdas = fila.find_all(["td", "th"])

            if len(celdas) <= max(indices.values()):
                continue

            precio_texto = celdas[
                indices["precio por kg"]
            ].get_text(" ", strip=True)

            fecha_texto = celdas[
                indices["fecha"]
            ].get_text(" ", strip=True)

            coincidencia = re.search(
                r"\d[\d,]*(?:\.\d+)?",
                precio_texto
            )

            if not coincidencia:
                continue

            precio = float(
                coincidencia.group().replace(",", "")
            )

            fecha = convertir_fecha(fecha_texto)

            registros.append((fecha, precio))

        if registros:
            return registros

    return []


def guardar_datos(registros):
    fecha = registros[0][0]

    precios = [
        precio for fecha_registro, precio in registros
        if fecha_registro == fecha
    ]

    promedio = mean(precios)

    linea = (
        f"{fecha} | Nayarit | "
        f"Jitomate saladette | ${promedio:.2f}/kg"
    )

    ARCHIVO.touch(exist_ok=True)

    lineas = ARCHIVO.read_text(
        encoding="utf-8"
    ).splitlines()

    # Sustituir el registro si esa fecha ya existe.
    nuevas_lineas = [
        registro for registro in lineas
        if not registro.startswith(fecha + " |")
    ]

    nuevas_lineas.append(linea)

    ARCHIVO.write_text(
        "\n".join(nuevas_lineas) + "\n",
        encoding="utf-8"
    )

    print("Registro guardado:", linea)


def main():
    try:
        print("Consultando precios de Nayarit...")

        registros = extraer_datos()

        if not registros:
            print("No se encontraron precios.")
            return

        guardar_datos(registros)

        print("Proceso terminado.")

    except Exception as error:
        print("Error:", error)


if __name__ == "__main__":
    main()
