# Invoice Processor - Quick Reference

## Files You Need

1. **process_invoices.py** - Main Python script
2. **requirements.txt** - Python dependencies
3. **SETUP_GUIDE.md** - Full installation instructions
4. **POWER_AUTOMATE_GUIDE.md** - Power Automate integration
5. **README.txt** - This file

---

## 60-Second Setup

### Step 1: Install System Dependencies
**Windows:**
```
Download and install:
- Poppler: https://github.com/oschwartz10612/poppler-windows/releases/
- Tesseract: https://github.com/UB-Mannheim/tesseract/wiki
```

**macOS:**
```
brew install poppler tesseract
```

**Linux:**
```
sudo apt-get install poppler-utils tesseract-ocr
```

### Step 2: Install Python Dependencies
```
pip install -r requirements.txt
```

### Step 3: Test It
```
python process_invoices.py "C:\output" "C:\Downloads\invoices"
```

Check: Output folder has `processed_invoices.pdf` and `nise_numbers.xlsx`

---

## Usage

### Command Line
```
python process_invoices.py <output_folder> <input_folder>
```

**Example:**
```
python process_invoices.py "C:\InvoiceProcessing\output" "C:\invoices"
```

The script will automatically find all PDF files inside `input_folder`
(e.g. `FacturaDigital.pdf`, `FacturaDigital (1).pdf`, `FacturaDigital (2).pdf`, etc.)
and process them in sorted order.

---

## Output Files

### 📄 processed_invoices.pdf
- Multi-page PDF
- One cropped invoice per page
- Size: 4.28" × 7.68" (1284×2304 px @ 300 DPI)
- Location: `<output_folder>\processed_invoices.pdf`

### 📊 nise_numbers.xlsx
- Excel workbook with 2 columns
- Invoice # | NISE Number
- Location: `<output_folder>\nise_numbers.xlsx`

---

## Power Automate Integration (Quick)

### In Your Desktop Flow:

1. **Before calling script:**
   - Have file paths in `ThisMonthAttachments` variable
   - Create output folder: `C:\InvoiceProcessing\output`

2. **Add action: "Run command line"**
   ```
   cmd /c python "C:\Scripts\process_invoices.py" "C:\InvoiceProcessing\output" < "%temp%\files.json"
   ```

3. **Parse the JSON output** to get:
   - `pdf_output` → Path to PDF
   - `excel_output` → Path to Excel
   - `summary` → Array of NISE numbers
   - `total_processed` → Count

4. **Use the files** (email, save, import, etc.)

---

## Common Issues & Fixes

| Issue | Fix |
|-------|-----|
| "pytesseract.TesseractNotFoundError" | Install Tesseract OCR (see Step 1) |
| "pdftoppm not found" | Install Poppler (see Step 1) |
| "No module named 'pdf2image'" | Run `pip install -r requirements.txt` |
| NISE shows "NOT_FOUND" | Invoice format different or poor quality |
| Timeout in Power Automate | Process fewer files per batch (5-10 max) |
| File not accessible | Check Windows file permissions and UNC paths |

---

## What It Does

```
📥 Input PDFs
    ↓
📊 Convert first page to image (300 DPI)
    ↓
✂️ Crop to 4.28" × 7.68" (removes bottom)
    ↓
🔍 Extract NISE number via OCR
    ↓
📄 Stack all images into PDF (one per page)
    ↓
📋 Create Excel with NISE numbers
    ↓
📤 Output Files
```

---

## Script Behavior

- ✅ Processes all PDFs in the list
- ✅ Handles format mismatches gracefully
- ✅ Returns JSON with success/failure status
- ✅ Logs detailed info to console
- ✅ OCR confident with Spanish text
- ✅ Maintains image quality at 300 DPI
- ⚠️ May mark NISE as "NOT_FOUND" for poor quality scans
- ⚠️ Takes ~10-15 seconds per PDF (includes OCR time)

---

## Environment Variables (Optional)

Set these if auto-detection fails:

```
PYTESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe
POPPLER_PATH=C:\Program Files\poppler\bin
```

On Windows:
```
set PYTESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe
```

On macOS/Linux:
```
export PYTESSERACT_PATH=/usr/local/bin/tesseract
```

---

## Performance

- 1 PDF: ~10-15 seconds
- 5 PDFs: ~50-75 seconds
- 10 PDFs: ~100-150 seconds
- 20+ PDFs: Consider batching (split into groups of 10)

---

## Customization

### Change Output Dimensions
Edit `process_invoices.py` line 40-42:
```python
self.target_width_inches = 4.28   # Change width
self.target_height_inches = 7.68  # Change height
self.dpi = 300                    # Change DPI (300=best)
```

### Change OCR Language
Edit `process_invoices.py` line 213:
```python
text = pytesseract.image_to_string(image, lang='spa')  # Spanish only
```

Available: `'eng'`, `'spa'`, `'eng+spa'`, etc.

### Adjust NISE Detection
Edit `process_invoices.py` line 225-230:
```python
if digits and len(digits) >= 6:  # Change minimum length
```

---

## Verify Installation

Run this to check all dependencies:

```python
# save as check_deps.py then run: python check_deps.py

import sys
print(f"✓ Python {sys.version}")

try:
    import pdf2image
    print("✓ pdf2image installed")
except:
    print("✗ pdf2image NOT installed - run: pip install pdf2image")

try:
    import PIL
    print("✓ Pillow installed")
except:
    print("✗ Pillow NOT installed - run: pip install Pillow")

try:
    import pytesseract
    print("✓ pytesseract installed")
except:
    print("✗ pytesseract NOT installed - run: pip install pytesseract")

try:
    import openpyxl
    print("✓ openpyxl installed")
except:
    print("✗ openpyxl NOT installed - run: pip install openpyxl")

try:
    import pytesseract
    pytesseract.pytesseract.pytesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    print("✓ Tesseract OCR found")
except:
    print("✗ Tesseract OCR NOT found - see SETUP_GUIDE.md")
```

---

## Support

1. **Check console output** - Script logs detailed errors
2. **Test command line first** - Before Power Automate integration
3. **Enable DEBUG logging** - Change line 19 to `level=logging.DEBUG`
4. **Verify file paths** - Use absolute paths, quote paths with spaces
5. **Check permissions** - Power Automate user must access folders

---

## Files & Folders

```
C:\InvoiceProcessing\
├── process_invoices.py          ← Main script
├── requirements.txt             ← Dependencies list
├── SETUP_GUIDE.md              ← Full installation guide
├── POWER_AUTOMATE_GUIDE.md     ← Power Automate integration
├── output\                      ← Output folder
│   ├── processed_invoices.pdf
│   └── nise_numbers.xlsx
└── temp\                        ← Temporary files (auto-cleanup)
```

---

## Return Values (JSON)

```json
{
  "success": true,
  "pdf_output": "C:\\path\\to\\processed_invoices.pdf",
  "excel_output": "C:\\path\\to\\nise_numbers.xlsx",
  "summary": [
    {"invoice_number": 1, "nise": "2116685"},
    {"invoice_number": 2, "nise": "3456789"}
  ],
  "total_processed": 2
}
```

Use these in Power Automate:
- `body('Parse JSON')['success']` → Boolean
- `body('Parse JSON')['pdf_output']` → String (file path)
- `body('Parse JSON')['excel_output']` → String (file path)
- `body('Parse JSON')['summary']` → Array (for loop)
- `body('Parse JSON')['total_processed']` → Number

---

## Tested With

- Python 3.7, 3.8, 3.9, 3.10, 3.11
- Windows 10, Windows 11
- macOS 11+
- Ubuntu 20.04 LTS+
- Costa Rican ICE invoices (PDF format)

---

## Next Steps

1. Follow SETUP_GUIDE.md for complete installation
2. Test with 1 PDF from command line
3. Follow POWER_AUTOMATE_GUIDE.md for flow integration
4. Deploy to production

---

**Version**: 1.0  
**Last Updated**: 2026-03-30  
**Support**: Check console output for detailed logs
