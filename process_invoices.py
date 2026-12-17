#!/usr/bin/env python3
"""
Invoice PDF Processor
Converts PDF pages to images, crops them, extracts NISE numbers, and creates output files.
"""

import sys
import json
import os
from pathlib import Path
from typing import List, Tuple
import logging

# Third-party imports
from pdf2image import convert_from_path
from PIL import Image
import pdfplumber
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from factura_luz import leer_factura

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class InvoiceProcessor:
    def __init__(self, output_folder: str, config_path: str = None):
        """
        Initialize the processor.

        Args:
            output_folder: Directory where output files will be saved
            config_path:   Optional path to nise_config.json
        """
        self.output_folder = Path(output_folder)
        self.output_folder.mkdir(parents=True, exist_ok=True)

        # Dimensions at 300 DPI
        self.target_width_inches = 7.8
        self.target_height_inches = 4.28
        self.dpi = 300

        self.target_width_px = int(self.target_width_inches * self.dpi)
        self.target_height_px = int(self.target_height_inches * self.dpi)

        self.cropped_images = []
        self.nise_numbers = []
        self.facturas = {}   # (nise, anio, mes) -> datos de la factura (monto, mes al cobro…)

        # Load NISE config (name + copies per NISE)
        self.config = {}
        if config_path:
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
                logger.info(f"Loaded config with {len(self.config)} NISE entries")
            except Exception as e:
                logger.warning(f"Could not load config file: {e}")

        logger.info(f"Initialized processor with target size: {self.target_width_px}x{self.target_height_px}px")
    
    def pdf_to_image(self, pdf_path: str) -> Image.Image:
        """
        Convert the first page of a PDF to an image.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            PIL Image object
        """
        logger.info(f"Converting PDF to image: {pdf_path}")
        try:
            images = convert_from_path(pdf_path, dpi=self.dpi, first_page=1, last_page=1)
            if not images:
                raise ValueError("No images extracted from PDF")
            return images[0]
        except Exception as e:
            logger.error(f"Error converting PDF {pdf_path}: {e}")
            raise
    
    def crop_image(self, image: Image.Image) -> Image.Image:
        """
        Crop image to target dimensions (4.28" × 7.68" at 300 DPI).
        Removes from the bottom, no distortion.
        
        Args:
            image: PIL Image object
            
        Returns:
            Cropped PIL Image object
        """
        logger.info(f"Cropping image from {image.size} to {self.target_width_px}x{self.target_height_px}")
        
        # Get current dimensions
        width, height = image.size
        
        # Crop from top-left, remove from bottom
        # Use full width if image is narrower, or crop to target width
        crop_width = min(width, self.target_width_px)
        crop_height = min(height, self.target_height_px)
        
        # Crop box: (left, top, right, bottom)
        crop_box = (0, 0, crop_width, crop_height)
        cropped = image.crop(crop_box)
        
        logger.info(f"Cropped to {cropped.size}")
        return cropped
    
    def extract_nise_number(self, pdf_path: str) -> str:
        """
        Extract NISE number directly from PDF embedded text using pdfplumber.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            NISE number as string, or 'NOT_FOUND' if not found
        """
        try:
            logger.info("Extracting NISE number from PDF text")
            with pdfplumber.open(pdf_path) as pdf:
                text = pdf.pages[0].extract_text() or ''

            logger.debug(f"Extracted text:\n{text}")
            lines = text.split('\n')
            for i, line in enumerate(lines):
                if 'NISE' in line.upper():
                    for candidate in [line] + (lines[i+1:i+2] if i + 1 < len(lines) else []):
                        digits = ''.join(c for c in candidate if c.isdigit())
                        if len(digits) >= 6:
                            logger.info(f"Found NISE: {digits}")
                            return digits

            logger.warning("NISE number not found in PDF text")
            return 'NOT_FOUND'

        except Exception as e:
            logger.error(f"Error extracting NISE: {e}")
            return 'ERROR'
    
    def process_pdf(self, pdf_path: str) -> bool:
        """
        Process a single PDF file.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Processing: {pdf_path}")
            
            # Convert PDF to image
            image = self.pdf_to_image(pdf_path)
            
            # Crop image
            cropped = self.crop_image(image)
            
            # Extract NISE number directly from PDF text
            nise = self.extract_nise_number(pdf_path)
            
            # Store for later
            self.cropped_images.append(cropped)
            self.nise_numbers.append(nise)
            
            logger.info(f"Successfully processed {pdf_path} (NISE: {nise})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to process {pdf_path}: {e}")
            return False
    
    def create_output_pdf(self, images: list) -> str:
        """
        Create a Letter-size PDF (8.5"x11"), two invoices per page.
        The images list already has duplicates applied for multi-copy NISEs.

        Args:
            images: List of (PIL Image, nise_str) tuples in final print order

        Returns:
            Path to the output PDF file
        """
        if not images:
            raise ValueError("No images to save")

        output_path = self.output_folder / "processed_invoices.pdf"
        logger.info(f"Creating output PDF: {output_path}")

        try:
            page_w = int(8.5 * self.dpi)
            page_h = int(11.0 * self.dpi)
            margin = int(0.1 * self.dpi)

            slot_w = page_w - 2 * margin
            slot_h = (page_h - 3 * margin) // 2

            pages = []
            for i in range(0, len(images), 2):
                page = Image.new('RGB', (page_w, page_h), 'white')

                for slot_idx in range(2):
                    img_idx = i + slot_idx
                    if img_idx >= len(images):
                        break

                    if images[img_idx] is None:
                        continue
                    img = images[img_idx].copy()
                    if img.mode != 'RGB':
                        img = img.convert('RGB')

                    img.thumbnail((slot_w, slot_h), Image.LANCZOS)

                    x = margin + (slot_w - img.width) // 2
                    y = margin if slot_idx == 0 else page_h - margin - img.height

                    page.paste(img, (x, y))

                pages.append(page)

            pages[0].save(
                str(output_path),
                save_all=True,
                append_images=pages[1:],
                optimize=False,
                resolution=self.dpi
            )

            logger.info(f"PDF created successfully: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error creating PDF: {e}")
            raise
    
    def create_output_excel(self) -> str:
        """
        Create an Excel file listing found and missing NISEs with house names.

        Returns:
            Path to the output Excel file
        """
        output_path = self.output_folder / "nise_numbers.xlsx"
        logger.info(f"Creating output Excel: {output_path}")

        try:
            workbook = Workbook()
            ws = workbook.active
            ws.title = "NISE Numbers"

            # Styles
            header_fill  = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            found_fill   = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
            missing_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
            header_font  = Font(bold=True, color="FFFFFF")
            missing_font = Font(color="C00000")
            center       = Alignment(horizontal='center', vertical='center')

            # Header
            # Último monto leído por NISE (para mostrarlo en el Excel)
            monto_por_nise = {}
            for (n, a, m), d in sorted(self.facturas.items(), key=lambda kv: (kv[0][1] or 0, kv[0][2])):
                monto_por_nise[n] = (d['monto'], d.get('mes_cobro') or '')

            for col, title in enumerate(['Casa / Nombre', 'NISE', 'Estado', 'Monto', 'Mes al cobro'], start=1):
                cell = ws.cell(row=1, column=col, value=title)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = center

            found_nises = set(n for n in self.nise_numbers if n not in ('NOT_FOUND', 'ERROR'))
            row = 2

            if self.config:
                # Write config entries in order: found first, then missing
                for nise, entry in self.config.items():
                    name = entry.get('name', '')
                    if nise in found_nises:
                        status = 'Encontrada'
                        fill = found_fill
                        font = Font()
                    else:
                        status = 'Faltante'
                        fill = missing_fill
                        font = missing_font

                    monto, mes = monto_por_nise.get(nise, (None, ''))
                    for col, val in enumerate([name, nise, status, monto, mes], start=1):
                        cell = ws.cell(row=row, column=col, value=val)
                        cell.fill = fill
                        cell.font = font
                        cell.alignment = center
                    ws.cell(row=row, column=4).number_format = '#,##0.00'
                    row += 1

                # NISEs found in PDFs but absent from config — include with a warning color
                unknown_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
                unknown_font = Font(color="7F6000")
                unexpected = [n for n in self.nise_numbers
                              if n not in ('NOT_FOUND', 'ERROR') and n not in self.config]
                for nise in unexpected:
                    for col, val in enumerate(['(Desconocido)', nise, 'No en config'], start=1):
                        cell = ws.cell(row=row, column=col, value=val)
                        cell.fill = unknown_fill
                        cell.font = unknown_font
                        cell.alignment = center
                    row += 1
            else:
                # No config — just list what was found
                for nise in self.nise_numbers:
                    for col, val in enumerate(['', nise, ''], start=1):
                        ws.cell(row=row, column=col, value=val).alignment = center
                    row += 1

            ws.column_dimensions['A'].width = 22
            ws.column_dimensions['B'].width = 14
            ws.column_dimensions['C'].width = 14
            ws.column_dimensions['D'].width = 14
            ws.column_dimensions['E'].width = 14

            workbook.save(str(output_path))
            logger.info(f"Excel file created successfully: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error creating Excel: {e}")
            raise
    
    def create_facturas_json(self) -> str:
        """
        Guarda facturas_luz.json en la carpeta de salida: NISE, monto, mes al cobro y año.
        Lo usa enviar_luz_sheets.py para poner la luz en el Google Sheets.
        """
        output_path = self.output_folder / "facturas_luz.json"
        facturas = []
        for (nise, anio, mes), d in sorted(self.facturas.items(), key=lambda kv: (kv[0][1] or 0, kv[0][2], kv[0][0])):
            facturas.append({
                "nise": nise,
                "monto": d["monto"],
                "mes_cobro": d.get("mes_cobro"),
                "mes_num": mes,
                "anio": anio,
                "fecha_emitida": d.get("fecha_emitida"),
                "archivo": Path(d.get("archivo", "")).name,
                "casa_config": self.config.get(nise, {}).get("name", "") if self.config else "",
            })
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump({"facturas": facturas}, f, ensure_ascii=False, indent=2)
        logger.info(f"Facturas de luz guardadas: {output_path} ({len(facturas)})")
        return str(output_path)

    def process_all(self, pdf_files: List[str]) -> Tuple[str, str, List[dict]]:
        """
        Process all PDF files and create output files.

        Args:
            pdf_files: List of PDF file paths

        Returns:
            Tuple of (pdf_output_path, excel_output_path, summary_list)
        """
        logger.info(f"Starting batch processing of {len(pdf_files)} files")

        successful = 0
        failed = 0
        seen_nises = set()

        for pdf_file in pdf_files:
            # Datos de cobro (monto, mes) de TODAS las facturas, aunque se repita el NISE
            try:
                datos = leer_factura(pdf_file)
                if datos.get('nise') and datos.get('monto') is not None and datos.get('mes_num'):
                    self.facturas[(datos['nise'], datos['anio'], datos['mes_num'])] = datos
                else:
                    logger.warning(f"No se pudo leer monto/mes de {pdf_file}: {datos}")
            except Exception as e:
                logger.warning(f"No se pudo leer monto/mes de {pdf_file}: {e}")

            nise = self.extract_nise_number(pdf_file)
            if nise in seen_nises:
                logger.info(f"Skipping duplicate NISE {nise}: {pdf_file}")
                continue
            seen_nises.add(nise)
            if self.process_pdf(pdf_file):
                successful += 1
            else:
                failed += 1

        logger.info(f"Processing complete: {successful} successful, {failed} failed")

        # Build final image list: interleave first-half casas (top) with second-half casas (bottom)
        if self.config:
            nise_to_img = {
                nise: img
                for img, nise in zip(self.cropped_images, self.nise_numbers)
                if nise not in ('NOT_FOUND', 'ERROR')
            }

            config_keys = list(self.config.keys())
            split_idx = len(config_keys) // 2  # first half → top slots, second half → bottom slots

            top_images = []
            bottom_images = []
            for i, nise in enumerate(config_keys):
                if nise not in nise_to_img:
                    continue
                img = nise_to_img[nise]
                copies = self.config[nise].get('copies', 1)
                target = top_images if i < split_idx else bottom_images
                for _ in range(copies):
                    target.append(img)

            # Pair top and bottom into a flat list; None fills an empty slot
            max_len = max(len(top_images), len(bottom_images)) if (top_images or bottom_images) else 0
            final_images = []
            for i in range(max_len):
                final_images.append(top_images[i] if i < len(top_images) else None)
                final_images.append(bottom_images[i] if i < len(bottom_images) else None)
        else:
            final_images = list(self.cropped_images)

        # Create output files
        pdf_output   = self.create_output_pdf(final_images)
        excel_output = self.create_output_excel()
        self.facturas_output = self.create_facturas_json()

        # Create summary (reflects actual copies in PDF)
        summary = [
            {"invoice_number": i + 1, "nise": nise,
             "name": self.config.get(nise, {}).get('name', '') if self.config else ''}
            for i, nise in enumerate(self.nise_numbers)
        ]

        return pdf_output, excel_output, summary


def main():
    """Main entry point for the script."""

    if len(sys.argv) != 3:
        print("Usage: python process_invoices.py <output_folder> <input_folder>")
        sys.exit(1)

    output_folder = sys.argv[1]
    input_folder  = sys.argv[2]
    config_path   = Path(__file__).parent / "nise_config.json"

    # Validate input folder
    input_path = Path(input_folder)
    if not input_path.is_dir():
        logger.error(f"Input folder does not exist or is not a directory: {input_folder}")
        sys.exit(1)

    # Find all PDF files in the input folder, sorted by name
    pdf_files = sorted(
        [str(p) for p in input_path.iterdir() if p.suffix.lower() == '.pdf']
    )

    if not pdf_files:
        logger.error(f"No PDF files found in: {input_folder}")
        sys.exit(1)

    logger.info(f"Found {len(pdf_files)} PDF file(s) in {input_folder}")

    # Validate output folder
    try:
        output_path = Path(output_folder)
        output_path.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.error(f"Error accessing output folder: {e}")
        sys.exit(1)
    
    # Process files
    try:
        processor = InvoiceProcessor(output_folder, str(config_path))
        pdf_output, excel_output, summary = processor.process_all(pdf_files)
        
        # Output results as JSON
        result = {
            "success": True,
            "pdf_output": pdf_output,
            "excel_output": excel_output,
            "facturas_luz": getattr(processor, "facturas_output", None),
            "summary": summary,
            "total_processed": len(summary)
        }
        
        print(json.dumps(result, indent=2))
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        result = {
            "success": False,
            "error": str(e)
        }
        print(json.dumps(result, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
