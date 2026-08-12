from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO


def generate_table_pdf_bytes(title: str, headers: list, rows: list):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    margin = 40
    y = height - margin

    c.setFont("Helvetica-Bold", 14)
    c.drawString(margin, y, title)
    y -= 24

    c.setFont("Helvetica-Bold", 10)
    x_positions = []
    # distribute columns evenly
    col_count = max(len(headers), 1)
    col_width = (width - 2 * margin) / col_count
    for idx, h in enumerate(headers):
        x = margin + idx * col_width
        x_positions.append(x)
        c.drawString(x, y, str(h)[:30])
    y -= 14
    c.line(margin, y, width - margin, y)
    y -= 12
    c.setFont("Helvetica", 9)

    for r in rows:
        if y < margin + 60:
            c.showPage()
            y = height - margin
            c.setFont("Helvetica-Bold", 10)
            for idx, h in enumerate(headers):
                c.drawString(margin + idx * col_width, y, str(h)[:30])
            y -= 20
            c.setFont("Helvetica", 9)
        for idx, h in enumerate(headers):
            val = r.get(h, '') if isinstance(r, dict) else (r[idx] if idx < len(r) else '')
            text = str(val)
            c.drawString(margin + idx * col_width, y, text[:50])
        y -= 12

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()
