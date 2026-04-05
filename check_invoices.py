#!/usr/bin/env python3
"""
Invoice Checker
Reads the Excel output and reports missing invoices.
"""

import sys
from pathlib import Path
from openpyxl import load_workbook


def main():
    if len(sys.argv) != 2:
        print("Usage: python check_invoices.py <output_folder>")
        sys.exit(1)

    output_folder = Path(sys.argv[1])
    excel_path = output_folder / "nise_numbers.xlsx"

    if not excel_path.exists():
        print(f"Error: Excel file not found: {excel_path}")
        sys.exit(1)

    wb = load_workbook(str(excel_path))
    ws = wb.active

    missing = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        name, nise, estado = row[0], row[1], row[2]
        if estado != "Encontrada":
            missing.append({"name": name, "nise": nise})

    if not missing:
        print("Todas las facturas estan")
        sys.exit(0)
    else:
        print("Las siguientes facturas no se encontraron:")
        for entry in missing:
            print(f"  - {entry['name']} (NISE: {entry['nise']})")
        sys.exit(1)


if __name__ == "__main__":
    main()
