# Luz de las facturas → Google Sheets (Alquileres)

## Qué hace
1. `process_invoices.py` (igual que antes: PDF para imprimir + Excel) ahora además:
   - lee de cada factura el **NISE**, el **Total por pagar**, el **Mes al Cobro** y la fecha de emisión;
   - agrega las columnas **Monto** y **Mes al cobro** al Excel `nise_numbers.xlsx`;
   - guarda `facturas_luz.json` en la carpeta Output.
2. `enviar_luz_sheets.py` manda esos montos al Google Sheets:
   - **Mes:** la factura con *Mes al Cobro OCTUBRE* se pone en **Noviembre** (así se ha cobrado siempre; se comprobó con 2026). La de DICIEMBRE va a **Enero** del año siguiente.
   - **Casa:** se busca por **NISE** (no por nombre), así que no importa si el galerón cambió de nombre.
   - **NISE compartido** (Casa #17 y #19): divide la factura entre las casas que pagan alquiler ese mes.
   - **No pisa nada:** si la casa ya tenía un monto distinto, lo reporta y no lo cambia (use `--reemplazar` para cambiarlo).
   - Avisa qué casas quedan sin luz, qué NISE no está en la hoja (ej. Casa Guapinol) y facturas que son de otro año.
   - El alquiler ya está puesto en cada mes, así que el TOTAL del mes queda listo apenas entra la luz.

## Configuración (una vez)
1. Copie `sheets_config.example.json` como **`sheets_config.json`** y ponga la URL `/exec` de la aplicación web y la clave (Config del Google Sheets).
   - `sheets_config.json` está en `.gitignore` para que la clave no se suba a GitHub.
2. El Google Sheets debe tener el **Codigo.gs** nuevo y una **Nueva versión** de la implementación.

## Power Automate: agregar un tercer paso (después de check_invoices)
```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"
$outputFolder = "${OutputFolder.FullName}"
$scriptPath = "C:\Users\alero\Documents\Github\Scripts_casas_alquiler\enviar_luz_sheets.py"

& python "$scriptPath" "$outputFolder" 2>&1
```
El texto que imprime es el resumen (escritas, a revisar, faltantes). Si quiere, mándelo por correo o notificación en el flujo.

## A mano
```
python enviar_luz_sheets.py "C:\Users\alero\Documents\Local_Casas_alquiler\12-2026\Output"
python enviar_luz_sheets.py "...\Output" --reemplazar     # reemplaza montos distintos
python factura_luz.py "factura.pdf"                       # ver lo que se lee de una factura
```
Se puede correr las veces que quiera: lo que ya está igual no se toca.
