"""Genera el tablero horizontal para un Kindle Paperwhite 3."""
import json, os, shutil, sys, textwrap, time, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
URL = ("https://api.open-meteo.com/v1/forecast?latitude=-13.305&longitude=-72.116"
       "&current=temperature_2m,weather_code"
       "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
       "&timezone=America%2FLima&forecast_days=1")
CIELO = {0:"Despejado",1:"Mayormente despejado",2:"Parcialmente nublado",3:"Nublado",
 45:"Niebla",48:"Niebla con escarcha",51:"Llovizna ligera",53:"Llovizna",55:"Llovizna intensa",
 56:"Llovizna helada",57:"Llovizna helada",61:"Lluvia ligera",63:"Lluvia",65:"Lluvia fuerte",
 66:"Lluvia helada",67:"Lluvia helada",71:"Nieve ligera",73:"Nieve",75:"Nieve intensa",77:"Aguanieve",
 80:"Chubascos ligeros",81:"Chubascos",82:"Chubascos fuertes",85:"Chubascos de nieve",
 86:"Chubascos de nieve",95:"Tormenta",96:"Tormenta con granizo",99:"Tormenta con granizo"}

def descargar_clima(intentos=4, espera=20):
    # Un intento inicial y hasta 3 reintentos.
    for n in range(1, intentos + 1):
        try:
            with urllib.request.urlopen(URL, timeout=30) as resp:
                return json.load(resp)
        except Exception as e:
            if n == intentos:
                raise
            print(f"Falló el intento {n} ({e}). Reintento en {espera} s.", flush=True)
            time.sleep(espera)

def fuente(tam, negrita=False):
    for ruta in (f"/System/Library/Fonts/Supplemental/Georgia{' Bold' if negrita else ''}.ttf",
                 f"/usr/share/fonts/truetype/dejavu/DejaVuSerif{'-Bold' if negrita else ''}.ttf"):
        if os.path.exists(ruta):
            return ImageFont.truetype(ruta, tam)
    sys.exit("No encontré una tipografía compatible.")

def ajustar(d, texto, ancho, tam):
    while tam > 20 and d.textlength(texto, font=fuente(tam)) > ancho:
        tam -= 2
    return fuente(tam)

def logo(lienzo):
    src = Image.open(AQUI / "logo.jpg").convert("RGB")
    gris = src.convert("L")
    r, g, _ = src.split()
    rojo = ImageChops.multiply(r.point(lambda v: 255 if v > 140 else 0),
                               g.point(lambda v: 255 if v < 150 else 0))
    gris.paste(185, (0, 0), rojo)
    gris = gris.crop((110, 116, 1138, 1171))
    mascara = Image.new("L", (gris.width * 4, gris.height * 4), 0)
    ImageDraw.Draw(mascara).ellipse([4, 4, mascara.width - 5, mascara.height - 5], fill=255)
    alto = 720
    ancho = int(gris.width * alto / gris.height)
    x = 380 - ancho // 2
    lienzo.paste(gris.resize((ancho, alto), Image.LANCZOS), (x, 40),
                 mascara.resize((ancho, alto), Image.LANCZOS))
    ImageDraw.Draw(lienzo).ellipse([x, 40, x + ancho, 40 + alto], outline=0, width=3)

def main():
    # Si no hay datos reales, el programa se detiene y no toca el tablero anterior.
    try:
        if "--datos" in sys.argv:
            datos = json.loads(Path(sys.argv[sys.argv.index("--datos") + 1]).read_text())
            nota = "DATOS SIMULADOS"
        else:
            datos = descargar_clima()
            nota = None
        ahora_c = datos["current"]; dia = datos["daily"]
        temp = round(ahora_c["temperature_2m"])
        cielo = CIELO.get(ahora_c["weather_code"], "Sin descripción")
        maxima = round(dia["temperature_2m_max"][0]); minima = round(dia["temperature_2m_min"][0])
        lluvia = dia["precipitation_probability_max"][0]
    except Exception as e:
        sys.exit(f"No pude obtener el clima: {e}")

    ahora = datetime.now(timezone(timedelta(hours=-5)))
    frases = json.loads((AQUI / "frases.json").read_text(encoding="utf-8"))
    frase = frases[ahora.toordinal() % len(frases)]

    im = Image.new("L", (1448, 1072), 255)
    d = ImageDraw.Draw(im)
    d.rectangle([1220, 0, 1448, 1072], fill=0)
    dias = "LUN MAR MIÉ JUE VIE SÁB DOM".split()
    meses = "ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split()
    for t, y, f in [(dias[ahora.weekday()], 60, fuente(48)),
                    (str(ahora.day), 125, fuente(110, True)),
                    (meses[ahora.month - 1], 265, fuente(48))]:
        d.text((1334, y), t, font=f, fill=255, anchor="ma")
    logo(im)
    d.text((780, 50), "Urubamba", font=fuente(54, True), fill=0)
    d.text((780, 140), f"{temp}°", font=fuente(200), fill=0)
    d.text((785, 410), cielo, font=ajustar(d, cielo, 395, 36), fill=0)
    d.line([780, 490, 1180, 490], fill=0, width=4)
    rango = f"Máx. {maxima}°   Mín. {minima}°"
    d.text((785, 520), rango, font=ajustar(d, rango, 395, 40), fill=0)
    if lluvia is not None:
        d.text((785, 590), f"Prob. de lluvia: {lluvia} %", font=fuente(34), fill=0)
    d.text((785, 680), nota or f"Consultado: {ahora:%H:%M}", font=fuente(28), fill=60)
    d.text((785, 725), "Datos: Open-Meteo.com", font=fuente(24), fill=60)
    d.line([40, 820, 1180, 820], fill=0, width=4)
    lineas = textwrap.wrap(f"«{frase['texto'].rstrip('.')}».", 46)
    for i, linea in enumerate(lineas):
        d.text((610, 850 + i * 60), linea, font=ajustar(d, linea, 1140, 44), fill=0, anchor="ma")
    cita = f"F. Nietzsche, {frase['fuente']}"
    d.text((1180, 1020), cita, font=ajustar(d, cita, 1140, 28), fill=60, anchor="ra")

    salida = AQUI
    if "--salida" in sys.argv:
        salida = Path(sys.argv[sys.argv.index("--salida") + 1])
        salida.mkdir(parents=True, exist_ok=True)
    im.save(salida / "tablero_vista.png")
    im.transpose(Image.ROTATE_270).save(salida / "tablero_kindle.png")
    print("Tablero generado.")
    destino = Path("/Volumes/Kindle/documents")
    if "--copiar" in sys.argv:
        if destino.is_dir():
            shutil.copyfile(salida / "tablero_kindle.png", destino / "tablero_kindle.png")
            print("Copiado al Kindle. Expúlsalo antes de desconectar.")
        else:
            print("No encontré el Kindle conectado; no copié nada.")

if __name__ == "__main__":
    main()
