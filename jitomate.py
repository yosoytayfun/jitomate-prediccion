
import requests
import re
from bs4 import BeautifulSoup
from pathlib import Path

URL = "https://preciosdemexico.mx/precio-del-jitomate-saladette-hoy/nayarit/"

ARCHIVO = Path("historial_jitomate.txt")


def extraer_datos():

    respuesta = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    respuesta.raise_for_status()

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
            for nombre in ["mercado", "precio por kg", "fecha"]
        }

        registros = []

        for fila in tabla.find_all("tr")[1:]:

            celdas = fila.find_all(["td", "th"])

            if len(celdas) <= max(indices.values()):
                continue

            mercado = celdas[indices["mercado"]].get_text(
                " ", strip=True
            )

            precio_texto = celdas[indices["precio por kg"]].get_text(
                " ", strip=True
            )

            fecha = celdas[indices["fecha"]].get_text(
                " ", strip=True
            )

            coincidencia = re.search(
                r"\d[\d,]*(?:\.\d+)?",
                precio_texto
            )

            if not coincidencia:
                continue

            precio = float(coincidencia.group().replace(",", ""))

            registros.append((fecha, mercado, precio))

        if registros:
            return registros

    return []


def guardar_datos(registros):

    ARCHIVO.touch(exist_ok=True)

    existentes = set(
        ARCHIVO.read_text(encoding="utf-8").splitlines()
    )

    with ARCHIVO.open("a", encoding="utf-8") as archivo:

        for fecha, mercado, precio in registros:

            linea = (
                f"{fecha} | {mercado} | "
                f"Jitomate saladette | ${precio:.2f}/kg"
            )

            if linea not in existentes:
                archivo.write(linea + "\n")
                existentes.add(linea)
                print("Guardado:", linea)
            else:
                print("Ya existía:", linea)


def main():

    try:
        print("Consultando precios de Nayarit...")

        registros = extraer_datos()

        if not registros:
            print("No se encontró la tabla esperada.")
            return

        guardar_datos(registros)

        print("Proceso terminado.")

    except requests.RequestException as error:
        print("Error de conexión:", error)

    except Exception as error:
        print("Error:", error)


if __name__ == "__main__":
    main()
