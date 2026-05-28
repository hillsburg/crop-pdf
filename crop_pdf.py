import sys
import pymupdf

def crop_pdf(input_path, output_path, margin_pct=10):
    doc = pymupdf.open(input_path)
    out = pymupdf.open()

    for page in doc:
        rect = page.rect
        w, h = rect.width, rect.height
        margin_x = w * margin_pct / 100
        margin_y = h * margin_pct / 100

        clip = pymupdf.Rect(margin_x, margin_y, w - margin_x, h - margin_y)
        new_page = out.new_page(width=clip.width, height=clip.height)
        new_page.show_pdf_page(new_page.rect, doc, page.number, clip=clip)

    out.save(output_path)
    out.close()
    doc.close()
    print(f"Done: {output_path}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python crop_pdf.py <input.pdf> [output.pdf] [margin%]")
        print("Example: python crop_pdf.py doc.pdf cropped.pdf 10")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else input_file.replace(".pdf", "_cropped.pdf")
    margin = float(sys.argv[3]) if len(sys.argv) > 3 else 10

    crop_pdf(input_file, output_file, margin)
