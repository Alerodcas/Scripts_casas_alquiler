#!/usr/bin/env python3
"""
Envía al Google Sheets de Alquileres los montos de luz leídos de las facturas.

Uso (Power Automate, después de process_invoices.py):
    python enviar_luz_sheets.py "<carpeta Output>"            # no reemplaza montos ya escritos
    python enviar_luz_sheets.py "<carpeta Output>" --reemplazar  # reemplaza si el monto es distinto

Lee <carpeta Output>/facturas_luz.json (lo crea process_invoices.py).
La dirección y la clave se toman de sheets_config.json (misma carpeta que este script):
    {"url": "https://script.google.com/macros/s/.../exec", "clave": "..."}

El Google Sheets decide en qué mes va cada factura (Mes al Cobro + 1), busca la casa
por NISE y divide la factura si dos casas comparten el mismo NISE.
Solo usa la librería estándar de Python.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

try:  # consola de Windows: que tildes y símbolos no rompan el script
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    reemplazar = "--reemplazar" in sys.argv
    if len(args) != 1:
        print("Uso: python enviar_luz_sheets.py <carpeta_output> [--reemplazar]")
        return 2

    carpeta = Path(args[0])
    archivo = carpeta / "facturas_luz.json"
    cfg_path = Path(__file__).parent / "sheets_config.json"

    if not archivo.exists():
        print(f"No encontré {archivo}. Primero corra process_invoices.py.")
        return 2
    if not cfg_path.exists():
        print(f"Falta {cfg_path} con la URL del Google Sheets y la clave (vea sheets_config.example.json).")
        return 2

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    facturas = json.loads(archivo.read_text(encoding="utf-8")).get("facturas", [])
    if not facturas:
        print("No hay facturas para enviar.")
        return 0

    cuerpo = json.dumps({
        "k": cfg["clave"],
        "accion": "luz",
        "reemplazar": reemplazar,
        "facturas": [{"nise": f["nise"], "monto": f["monto"], "mes": f["mes_num"], "anio": f["anio"],
                      "archivo": f.get("archivo", ""), "nombre": f.get("casa_config", "")} for f in facturas],
    }).encode("utf-8")

    ultimo_error = ""
    for intento in range(1, 4):
        try:
            req = urllib.request.Request(cfg["url"], data=cuerpo, method="POST",
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as r:   # sigue la redirección de Google solo
                texto = r.read().decode("utf-8", errors="replace")
            try:
                res = json.loads(texto)
            except json.JSONDecodeError:
                ultimo_error = "Google no devolvió datos (¿la aplicación web está en 'Cualquier persona'?): " + texto[:200]
                break
            print(res.get("mensaje", texto))
            return 0 if res.get("ok") else 1
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            ultimo_error = f"Intento {intento}: sin conexión con Google ({e})"
            print(ultimo_error)
            time.sleep(5 * intento)

    print("No se pudo enviar la luz al Google Sheets. " + ultimo_error)
    print("Las facturas siguen guardadas en " + str(archivo) + "; puede volver a correr este script.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
