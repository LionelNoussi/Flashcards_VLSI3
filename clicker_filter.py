import fitz  # PyMuPDF
import os
import re
from pathlib import Path

def natural_sort_key(s):
    return [int(text) if text.isdigit() else text.lower() for text in re.split('([0-9]+)', str(s))]

def is_bluish(color_int):
    """Decodes PyMuPDF color and checks if blue is dominant."""
    if color_int is None: return False
    r = (color_int >> 16) & 255
    g = (color_int >> 8) & 255
    b = color_int & 255
    # Logic: Blue > Red and Blue > Green with a minimum brightness
    return b > r and b > g and b > 40 

def process_clicker_slides(input_folder, output_folder, output_filename="Review_Master.pdf"):
    if not os.path.exists(output_folder): os.makedirs(output_folder)
    
    master_pdf = fitz.open()
    input_path = Path(input_folder)
    pdf_files = sorted([f for f in input_path.glob("*.pdf")], key=natural_sort_key)

    checkmarks = ["(✓)", "✓", "✔"]

    for pdf_file in pdf_files:
        print(f"Checking: {pdf_file.name}...")
        doc = fitz.open(pdf_file)
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_dict = page.get_text("dict")
            full_text = page.get_text()
            full_text_lower = full_text.lower()
            
            has_checkmark = any(symbol in full_text for symbol in checkmarks)
            has_clicker_word = "clicker" in full_text_lower
            has_blue_header = False
            is_warmup = False
            
            # Header Analysis (Top 25% of the page)
            page_height = page.rect.height
            for block in page_dict["blocks"]:
                if "lines" in block:
                    for line in block["lines"]:
                        for span in line["spans"]:
                            # If text is in the header zone
                            if span["origin"][1] < (page_height * 0.25):
                                span_text = span["text"].lower()
                                
                                # 1. Check for "warmup" or "warm up" in the header text
                                if "warmup" in span_text or "warm up" in span_text:
                                    is_warmup = True
                                
                                # 2. Check for blue color
                                if is_bluish(span["color"]):
                                    has_blue_header = True
            
            # Match Logic: 
            # (Checkmark + Blue Header OR Checkmark + Clicker word) 
            # AND must NOT be a warmup slide
            if has_checkmark and (has_blue_header or has_clicker_word) and not is_warmup:
                print(f"  [MATCH] Page {page_num} (Blue: {has_blue_header}, Clicker: {has_clicker_word})")
                
                # Insert Question Page (Redacted)
                master_pdf.insert_pdf(doc, from_page=page_num, to_page=page_num)
                q_page = master_pdf[-1]
                for symbol in checkmarks:
                    for inst in q_page.search_for(symbol):
                        h_pad = 6 if symbol == "(✓)" else 2
                        rect = inst + (-h_pad, 7.2, h_pad, -4)
                        q_page.draw_rect(rect, color=(1, 1, 1), fill=(1, 1, 1))
                
                # Insert Answer Page (Original)
                master_pdf.insert_pdf(doc, from_page=page_num, to_page=page_num)
            elif is_warmup:
                print(f"  [SKIPPED] Page {page_num} identified as Warmup.")

        doc.close()

    if len(master_pdf) > 0:
        final_path = Path(output_folder) / output_filename
        master_pdf.save(str(final_path))
        print(f"\nSUCCESS: {len(master_pdf)//2} slides saved to {final_path}")
    else:
        print("\nFAILURE: No slides matched the criteria.")
    
    master_pdf.close()

if __name__ == "__main__":
    SOURCE = "/Users/lionel/Documents/Uni/MA Semester 2/VLSI 3/Slides_cropped2"
    DESTINATION = "/Users/lionel/CodingProjects/clicker_gui"
    process_clicker_slides(SOURCE, DESTINATION)