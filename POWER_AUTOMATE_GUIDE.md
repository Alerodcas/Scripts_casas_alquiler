# Power Automate Desktop Flow - Invoice Processor Integration

## Quick Start for Power Automate

This guide shows exactly how to integrate the Python script into your existing Power Automate Desktop Flow.

## Scenario
You have a variable `ThisMonthAttachments` containing a list of PDF file paths from emails, and you want to:
1. Process all PDFs
2. Get the output PDF and Excel file
3. Continue with additional workflow steps

## Implementation

### Solution A: Using "Run Python Script" Action (Easiest)

#### Prerequisites
- Python 3.7+ installed on the machine running the flow
- Dependencies installed: `pip install -r requirements.txt`
- Script location: `C:\Scripts\process_invoices.py`
- Output folder exists: `C:\InvoiceProcessing\output`

#### Flow Steps

**Step 1: Initialize Variables**
- Action: **Initialize variable**
- Name: `OutputFolder`
- Type: String
- Value: `C:\InvoiceProcessing\output`

**Step 2: Create JSON from File List**
- Action: **Compose**
- Inputs: 
```
json(string(variables('ThisMonthAttachments')))
```
- Outputs: `FileListJson`

**Step 3: Convert JSON to Text File (for stdin)**
- Action: **Create a new text file**
- File path: `%temp%\invoice_list.json`
- File content: 
```
outputs('Compose')
```
Where "Compose" is the name of your compose action from Step 2.

**Step 4: Execute Python Script**
- Action: **Run command line**
- Program: `cmd.exe`
- Arguments:
```
/c python "C:\Scripts\process_invoices.py" "C:\InvoiceProcessing\output" < "%temp%\invoice_list.json"
```

**Step 5: Parse Output**
- Action: **Parse JSON**
- Content: 
```
outputs('Run command line')
```
- Schema:
```json
{
  "type": "object",
  "properties": {
    "success": {
      "type": "boolean"
    },
    "pdf_output": {
      "type": "string"
    },
    "excel_output": {
      "type": "string"
    },
    "summary": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "invoice_number": {
            "type": "integer"
          },
          "nise": {
            "type": "string"
          }
        }
      }
    },
    "total_processed": {
      "type": "integer"
    }
  }
}
```

**Step 6: Use the Results**
```
PDF Output: body('Parse JSON')['pdf_output']
Excel Output: body('Parse JSON')['excel_output']
Total Processed: body('Parse JSON')['total_processed']
NISE List: body('Parse JSON')['summary']
```

---

### Solution B: Using PowerShell Script (More Control)

**Step 1: Run PowerShell Script**
- Action: **Run PowerShell script**
- Script:
```powershell
# Set paths
$scriptPath = "C:\Scripts\process_invoices.py"
$outputFolder = "C:\InvoiceProcessing\output"

# Get file list from Power Automate variable
# Note: This is passed from Power Automate context
$fileList = @()

# Convert input parameter to array (passed from Power Automate)
$inputFiles = '${ variables(''ThisMonthAttachments'') }'
if ($inputFiles -is [string]) {
    $fileList = $inputFiles.Split("`n") | Where-Object { $_.Trim() -ne '' }
} else {
    $fileList = $inputFiles
}

# Run Python script
$arguments = @(
    "`"$scriptPath`"",
    "`"$outputFolder`""
)
$arguments += ($fileList | ForEach-Object { "`"$_`"" })

$output = & python @arguments 2>&1
$result = $output -join "`n"

# Return JSON result
return $result
```

---

### Solution C: Manual Array Processing (When Variables Don't Convert Cleanly)

**Step 1: Create Processing Loop**
- Action: **Apply to each**
- Select an output from previous steps: `ThisMonthAttachments` (or each file)

**Step 2: Build Command String**
- Action: **Compose** (inside the loop)
- Inputs: Concatenate each file path

**Step 3: Run Script Once with All Files**
- Action: **Run command line** (after loop)
- Collect all paths from previous loop iterations
- Execute script with full file list

---

## After Processing: Next Steps

### Option 1: Email Results
```
Action: Send an email (V2)
To: YourEmail@company.com
Subject: Invoice Processing Complete
Body:
  Processed: body('Parse JSON')['total_processed'] invoices
  
  PDF: body('Parse JSON')['pdf_output']
  Excel: body('Parse JSON')['excel_output']
  
  NISE Numbers:
  (Create a table from body('Parse JSON')['summary'])
  
Attachments:
  - File: body('Parse JSON')['pdf_output']
  - File: body('Parse JSON')['excel_output']
```

### Option 2: Save to SharePoint/OneDrive
```
Action: Create file (OneDrive)
Location: /InvoiceProcessing/Outputs
File name: processed_invoices.pdf
File content: (read from body('Parse JSON')['pdf_output'])

Action: Create file (OneDrive)
Location: /InvoiceProcessing/Outputs
File name: nise_numbers.xlsx
File content: (read from body('Parse JSON')['excel_output'])
```

### Option 3: Import to Excel Online
```
Action: Add a row into a table (Excel Online)
Location: YourWorkbook
Table: ProcessedInvoices
Row:
  Invoice#: body('Parse JSON')['summary'][?]['invoice_number']
  NISE: body('Parse JSON')['summary'][?]['nise']
```

### Option 4: Error Handling
```
Action: Condition
If: body('Parse JSON')['success'] equals false

Then:
  Send email about failure
  Log error: body('Parse JSON')['error']

Else:
  Continue with success path
```

---

## Troubleshooting in Power Automate

### Issue: "Command not recognized"
**Solution**: 
- Verify Python is in PATH: `python --version` from Command Prompt
- Use full path to Python executable if needed:
```
C:\Users\YourUser\AppData\Local\Programs\Python\Python39\python.exe
```

### Issue: "File not found"
**Solution**:
- Ensure output folder exists and Power Automate has write permissions
- Use UNC paths for network folders: `\\server\share\folder`
- Avoid spaces in folder names or quote them: `"C:\My Folder\output"`

### Issue: "Module not found" (pytesseract, pdf2image, etc.)
**Solution**:
- Run dependencies install on the SAME machine that runs the flow:
```
pip install -r requirements.txt
```
- If using virtual environment, activate it first

### Issue: "No NISE found" for some invoices
**Solution**:
- This is expected for poor quality scans
- Check the output Excel - column will show "NOT_FOUND"
- Consider manual review of problematic invoices

### Issue: Script timeout in Power Automate
**Solution**:
- Power Automate timeout: 10 minutes default
- For many invoices, consider splitting into batches
- Or run locally and save results to shared location

---

## Testing the Flow

### Test 1: Minimal Setup
1. Create 1 test PDF
2. Set `ThisMonthAttachments = ["C:\test.pdf"]`
3. Run flow
4. Check: `C:\InvoiceProcessing\output\processed_invoices.pdf` exists

### Test 2: Multiple Files
1. Create 3 test PDFs
2. Set `ThisMonthAttachments = ["C:\test1.pdf", "C:\test2.pdf", "C:\test3.pdf"]`
3. Run flow
4. Check outputs have 3 pages and 3 NISE entries

### Test 3: Error Handling
1. Add a non-existent PDF to the list
2. Run flow
3. Verify error is captured without breaking the flow

---

## Final Checklist

- [ ] Python 3.7+ installed
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] Script copied to: `C:\Scripts\process_invoices.py`
- [ ] Output folder created: `C:\InvoiceProcessing\output`
- [ ] Power Automate can access both folders (permissions set)
- [ ] Test run successful with 1 PDF
- [ ] Test run successful with 3 PDFs
- [ ] Error handling configured
- [ ] Next steps (email, save, import) configured
- [ ] Flow scheduled or triggered by email rule

---

## Variable Mapping Reference

If your `ThisMonthAttachments` variable has a different structure, map it like this:

**If it's an object array with file path property:**
```
variables('ThisMonthAttachments')[0]['FilePath']
```

**If it's a string array:**
```
variables('ThisMonthAttachments')[0]
```

**If it's a single delimited string:**
```
split(variables('ThisMonthAttachments'), ';')
```

Adjust the parsing in Step 2-3 based on your actual variable structure.

---

Still have questions? Run the Python script directly first to ensure it works, then integrate the command into Power Automate.
