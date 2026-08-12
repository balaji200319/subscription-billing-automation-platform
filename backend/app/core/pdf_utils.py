from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO
from datetime import datetime


def generate_invoice_pdf_bytes(invoice, items, customer=None):
    """Return PDF bytes for a simple invoice rendering. Expects invoice to have invoice_number, issued_at, due_date, subtotal, tax, discount, total."""
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    margin = 40
    y = height - margin

    # Header
    c.setFont("Helvetica-Bold", 16)
    c.drawString(margin, y, "Invoice")
    c.setFont("Helvetica", 10)
    c.drawString(width - 200, y, f"Invoice #: {invoice.invoice_number}")
    y -= 20
    c.drawString(width - 200, y, f"Issued: {invoice.issued_at.strftime('%Y-%m-%d') if invoice.issued_at else ''}")
    y -= 15
    c.drawString(width - 200, y, f"Due: {invoice.due_date.strftime('%Y-%m-%d') if invoice.due_date else ''}")
    y -= 25

    # Customer
    if customer:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(margin, y, customer.name if getattr(customer, 'name', None) else '')
        y -= 15
        c.setFont("Helvetica", 10)
        if getattr(customer, 'email', None):
            c.drawString(margin, y, f"Email: {customer.email}")
            y -= 12
        if getattr(customer, 'billing_address', None):
            c.drawString(margin, y, f"Address: {customer.billing_address}")
            y -= 12

    y -= 10

    # Table header
    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin, y, "Description")
    c.drawString(margin + 300, y, "Qty")
    c.drawString(margin + 340, y, "Unit")
    c.drawString(margin + 420, y, "Total")
    y -= 12
    c.line(margin, y, width - margin, y)
    y -= 12
    c.setFont("Helvetica", 10)

    # Items
    for it in items:
        if y < 80:
            c.showPage()
            y = height - margin
        desc = getattr(it, 'description', '')
        qty = getattr(it, 'quantity', 1)
        unit = getattr(it, 'unit_price', 0)
        total = getattr(it, 'total', 0)
        c.drawString(margin, y, str(desc)[:60])
        c.drawString(margin + 300, y, str(qty))
        c.drawString(margin + 340, y, f"{unit:.2f}")
        c.drawString(margin + 420, y, f"{total:.2f}")
        y -= 14

    y -= 10
    c.line(margin, y, width - margin, y)
    y -= 12

    # Totals
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(width - margin, y, f"Subtotal: {invoice.subtotal:.2f}")
    y -= 14
    c.drawRightString(width - margin, y, f"Tax: {invoice.tax:.2f}")
    y -= 14
    c.drawRightString(width - margin, y, f"Discount: {invoice.discount:.2f}")
    y -= 14
    c.drawRightString(width - margin, y, f"Total: {invoice.total:.2f}")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()
