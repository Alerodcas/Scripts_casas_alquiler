# Invoice PDF Processor - Setup & Usage Guide

## Overview
This Python script processes electricity bill PDFs (from Costa Rican ICE), extracts NISE numbers via OCR, crops images to 4.28" × 7.68", and generates:
1. **processed_invoices.pdf** - Multi-page PDF with all cropped invoice images
2. **nise_numbers.xlsx** - Excel file with extracted NISE numbers

## Prerequisites

### System Requirements
- Windows 10+ or macOS/Linux
- Python 3.7+
- 2GB+ free disk space

### Required Software
Before running the script, install these system dependencies:

#### Windows
1. **Poppler** (required for pdf2image)
   - Download from: https://github.com/oschwartz10612/poppler-windows/releases/
   - Extract to: `C:\Program Files\poppler\bin`
   - OR add the extraction folder to your system PATH

2. **Tesseract OCR** (required for pytesseract)
   - Download from: https://github.com/UB-Mannheim/tesseract/wiki
   - Install with default settings (typically `C:\Program Files\Tesseract-OCR`)
   - Python will auto-detect it, or set environment variable:
     ```
     set PYTESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe
     ```

#### macOS
```bash
brew install poppler
brew install tesseract
```

#### Linux (Ubuntu/Debian)
```bash
sudo apt-get install poppler-utils
sudo apt-get install tesseract-ocr
```

## Installation

### Step 1: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Verify Installation
```bash
python process_invoices.py --version  # Check if script runs
```

## Usage

### Direct Command Line
```bash
python process_invoices.py "C:\output_folder" "C:\path\to\invoice1.pdf" "C:\path\to\invoice2.pdf"
```

### With JSON Input (recommended for Power Automate)
```bash
python process_invoices.py "C:\output_folder"
```
Then pipe JSON array via stdin:
```json
[
  "C:\\path\\to\\invoice1.pdf",
  "C:\\path\\to\\invoice2.pdf",
  "C:\\path\\to\\invoice3.pdf"
]
```

## Power Automate Integration (Desktop Flow)

### Setup Steps

1. **Create a folder for outputs** (that Power Automate can access)
   - Example: `C:\InvoiceProcessing\output`

2. **Install the Python dependencies** on your machine:
   - Open PowerShell as Administrator
   - Run: `pip install -r requirements.txt`

3. **Place the script** where Power Automate can access it
   - Recommended: `C:\InvoiceProcessing\process_invoices.py`

### Power Automate Configuration

**In your Desktop Flow:**

#### Step 1: Convert Variable to JSON String
Create an action that converts your `ThisMonthAttachments` variable to a JSON string.

**Action**: Run JavaScript
```javascript
return JSON.stringify(ThisMonthAttachments);
```
**Output**: `JsonFileList`

#### Step 2: Run Python Script
**Action**: Run a Command
```
cmd /c python "C:\InvoiceProcessing\process_invoices.py" "C:\InvoiceProcessing\output" < "%temp%\file_list.json"
```

Or **Action**: Execute a PowerShell Script
```powershell
$fileList = @(
    "C:\Attachments\invoice1.pdf",
    "C:\Attachments\invoice2.pdf"
)

$output = & python "C:\InvoiceProcessing\process_invoices.py" "C:\InvoiceProcessing\output" @fileList

return $output
```

#### Step 3: Capture Output
The script returns JSON with these fields:
```json
{
  "success": true,
  "pdf_output": "C:\\InvoiceProcessing\\output\\processed_invoices.pdf",
  "excel_output": "C:\\InvoiceProcessing\\output\\nise_numbers.xlsx",
  "summary": [
    {"invoice_number": 1, "nise": "2116685"},
    {"invoice_number": 2, "nise": "3456789"}
  ],
  "total_processed": 2
}
```

#### Step 4: Use Output Files
- **PDF**: `%output%['pdf_output']` → Send via email or save to document management
- **Excel**: `%output%['excel_output']` → Import to database or archive

## Output Files

### processed_invoices.pdf
- Multi-page PDF, one cropped invoice per page
- Each page: 4.28" × 7.68" at 300 DPI (1284×2304 pixels)
- Contains the top portion of each invoice (no bottom content)

### nise_numbers.xlsx
| Invoice # | NISE Number |
|-----------|-------------|
| 1         | 2116685     |
| 2         | 3456789     |
| 3         | 5678901     |

## Troubleshooting

### Error: "pytesseract.TesseractNotFoundError"
**Solution**: Tesseract OCR not found. Install it and add to PATH:
- Windows: Verify `C:\Program Files\Tesseract-OCR\tesseract.exe` exists
- Or set: `set PYTESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe`

### Error: "pdftoppm not found"
**Solution**: Poppler not installed. Download from:
https://github.com/oschwartz10612/poppler-windows/releases/

### Error: "NISE number not found"
**Output**: NISE will be marked as 'NOT_FOUND' in Excel. This occurs if:
- Invoice format is different than expected
- Image quality is too poor for OCR
- NISE label is missing

### Script runs slow
- First run processes OCR (slower)
- Subsequent runs cache results
- Optimize by processing in smaller batches

## Advanced Options

### Adjusting Crop Dimensions
Edit `process_invoices.py`, lines ~40-42:
```python
self.target_width_inches = 4.28
self.target_height_inches = 7.68
self.dpi = 300
```

### Language Support for OCR
Edit line ~213 in `process_invoices.py`:
```python
text = pytesseract.image_to_string(image, lang='eng+spa')
```
- `'spa'` = Spanish only
- `'eng'` = English only
- `'eng+spa'` = Both (recommended for Costa Rican invoices)

## Testing

### Test with Sample PDFs
```bash
python process_invoices.py "C:\test_output" "C:\sample1.pdf" "C:\sample2.pdf"
```

Then check:
- `C:\test_output\processed_invoices.pdf` exists
- `C:\test_output\nise_numbers.xlsx` exists
- NISE numbers extracted correctly

## Support & Debugging

### Enable Verbose Logging
Edit line ~19 in `process_invoices.py`:
```python
level=logging.DEBUG  # Changed from INFO
```

Then run and check the console output for detailed error messages.

### Performance Metrics
- ~10-15 seconds per PDF (including OCR)
- For 10 invoices: ~100-150 seconds
- After first run, results are cached

## Important Notes

1. **Tesseract Quality**: OCR accuracy depends on invoice image quality. Blurry scans may have issues.
2. **Spanish Language**: Script is configured for Spanish text recognition. Adjust if needed.
3. **DPI Setting**: Using 300 DPI ensures good OCR accuracy. Don't reduce below this.
4. **File Permissions**: Ensure Power Automate has write access to the output folder.
5. **PDF Format**: Script expects standard PDF format. Scanned/image-only PDFs work best.

---

Need help? Check the console output for specific error messages.
