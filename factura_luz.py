#!/usr/bin/env python3
"""
Lee los datos de cobro de una factura eléctrica del ICE (PDF):
NISE, total por pagar, "Mes al Cobro" y fecha de emisión.

La luz de la factura con "Mes al Cobro OCTUBRE" se le cobra al inquilino en NOVIEMBRE
(se comprobó con la hoja de 2026). Eso lo resuelve el Google Sheets al recibir los datos.
"""
import re
import unicodedata

import pdfplumber

MESES = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO",
         "SETIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]


def _sin_tildes(s: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def numero_mes(nombre: str) -> int:
    """'OCTUBRE' -> 10. Acepta SETIEMBRE y SEPTIEMBRE. 0 si no se reconoce."""
    n = _sin_tildes(nombre or '').upper().strip().replace('SEPTIEMBRE', 'SETIEMBRE')
    return MESES.index(n) + 1 if n in MESES else 0


def _monto(txt: str) -> float:
    return float(txt.replace(',', ''))


def leer_texto(pdf_path: str) -> str:
    with pdfplumber.open(pdf_path) as pdf:
        return pdf.pages[0].extract_text() or ''


def datos_factura(texto: str) -> dict:
    """Devuelve {nise, monto, mes_cobro, mes_num, anio, fecha_emitida}. Campos None si no se encuentran."""
    d = {"nise": None, "monto": None, "mes_cobro": None, "mes_num": 0, "anio": None, "fecha_emitida": None}

    m = re.search(r'NISE\D{0,20}?(\d{5,})', texto)
    if m:
        d["nise"] = m.group(1)

    m = re.search(r'Total por pagar.*?¢\s*([\d,]+\.\d{2})', texto, re.S)
    if not m:  # respaldo: línea "Total ¢ x"
        m = re.search(r'^\s*Total\s+¢\s*([\d,]+\.\d{2})', texto, re.M)
    if m:
        d["monto"] = _monto(m.group(1))

    m = re.search(r'Mes al Cobro\s+([A-ZÁÉÍÓÚ]+)', texto, re.I)
    if m:
        d["mes_cobro"] = m.group(1).upper()
        d["mes_num"] = numero_mes(m.group(1))

    m = re.search(r'Fecha Emitida.*?(\d{2})/(\d{2})/(\d{4})', texto, re.S)
    if not m:
        m = re.search(r'Fecha Lectura Actual.*?(\d{2})/(\d{2})/(\d{4})', texto, re.S)
    if m:
        d["fecha_emitida"] = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        anio, mes_emision = int(m.group(3)), int(m.group(2))
        # Normalmente el mes al cobro es el mismo mes de emisión.
        # Si se emitió en enero pero el mes al cobro es diciembre, es del año anterior (y al revés).
        if d["mes_num"]:
            if d["mes_num"] - mes_emision > 6:
                anio -= 1
            elif mes_emision - d["mes_num"] > 6:
                anio += 1
        d["anio"] = anio
    return d


def leer_factura(pdf_path: str) -> dict:
    d = datos_factura(leer_texto(pdf_path))
    d["archivo"] = str(pdf_path)
    return d


if __name__ == '__main__':
    import sys, json
    for f in sys.argv[1:]:
        print(json.dumps(leer_factura(f), ensure_ascii=False))
