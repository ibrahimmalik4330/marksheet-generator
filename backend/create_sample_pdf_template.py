"""
Script to create a sample fillable PDF template for testing.

This creates a PDF with form fields matching the mapping_v1.json configuration.
Run this script to generate a test template.
"""

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.units import inch, cm
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, DictionaryObject, ArrayObject, TextStringObject, NumberObject
import io


def create_sample_marksheet_pdf(output_path: str):
    """Create a sample fillable PDF marksheet template."""
    
    # Create PDF with reportlab
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    # Title
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width/2, height - 1*cm, "STUDENT MARKSHEET")
    
    # Metadata section
    c.setFont("Helvetica-Bold", 10)
    y = height - 2.5*cm
    
    c.drawString(1*cm, y, "Exam Name:")
    c.drawString(10*cm, y, "Grade:")
    y -= 0.7*cm
    c.drawString(1*cm, y, "Issued Date:")
    c.drawString(10*cm, y, "Max Total:")
    
    # Student info section
    y -= 1.2*cm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(1*cm, y, "Student Information")
    c.line(1*cm, y - 0.2*cm, 19*cm, y - 0.2*cm)
    
    y -= 0.8*cm
    c.setFont("Helvetica", 10)
    c.drawString(1*cm, y, "GR No:")
    c.drawString(7*cm, y, "Student Name:")
    y -= 0.6*cm
    c.drawString(1*cm, y, "Father Name:")
    
    # Marks section
    y -= 1.2*cm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(1*cm, y, "Subject Marks")
    c.line(1*cm, y - 0.2*cm, 19*cm, y - 0.2*cm)
    
    # Subject grid
    y -= 0.8*cm
    c.setFont("Helvetica", 10)
    subjects_left = [
        ("English (100):", "english"),
        ("Maths (100):", "maths"),
        ("Science (100):", "science"),
        ("Social Studies (100):", "social_studies"),
        ("Computer Studies (50):", "computer_studies"),
        ("Chemistry (100):", "chemistry"),
    ]
    
    subjects_right = [
        ("Physics (100):", "physics"),
        ("Urdu (100):", "urdu"),
        ("Islamiat (100):", "islamiat"),
        ("Sindhi (50):", "sindhi"),
    ]
    
    start_y = y
    for label, field in subjects_left:
        c.drawString(1*cm, y, label)
        y -= 0.6*cm
    
    y = start_y
    for label, field in subjects_right:
        c.drawString(10*cm, y, label)
        y -= 0.6*cm
    
    # Total section
    y -= 0.6*cm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(1*cm, y, "Total:")
    c.drawString(10*cm, y, "Percentage:")
    
    # Remarks section
    y -= 1.2*cm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(1*cm, y, "Remarks")
    c.line(1*cm, y - 0.2*cm, 19*cm, y - 0.2*cm)
    
    y -= 0.8*cm
    c.setFont("Helvetica", 10)
    c.drawString(1*cm, y, "Behaviour:")
    y -= 0.6*cm
    c.drawString(1*cm, y, "Teacher's Remarks:")
    
    c.save()
    
    # Now add form fields using pypdf
    buffer.seek(0)
    reader = PdfReader(buffer)
    writer = PdfWriter()
    writer.append_pages_from_reader(reader)
    
    # Define form fields with positions
    fields = [
        # Metadata fields
        ("exam_name", 3.5*cm, height - 2.5*cm, 6*cm, 0.5*cm),
        ("grade", 12*cm, height - 2.5*cm, 3*cm, 0.5*cm),
        ("issued_date", 3.5*cm, height - 3.2*cm, 4*cm, 0.5*cm),
        ("max_total", 12*cm, height - 3.2*cm, 3*cm, 0.5*cm),
        
        # Student info
        ("gr_no", 3*cm, height - 5.1*cm, 3*cm, 0.5*cm),
        ("student_name", 10.5*cm, height - 5.1*cm, 7*cm, 0.5*cm),
        ("father_name", 4*cm, height - 5.7*cm, 8*cm, 0.5*cm),
        
        # Subject marks (left column)
        ("english", 5*cm, height - 7.7*cm, 2*cm, 0.5*cm),
        ("maths", 5*cm, height - 8.3*cm, 2*cm, 0.5*cm),
        ("science", 5*cm, height - 8.9*cm, 2*cm, 0.5*cm),
        ("social_studies", 5*cm, height - 9.5*cm, 2*cm, 0.5*cm),
        ("computer_studies", 5*cm, height - 10.1*cm, 2*cm, 0.5*cm),
        ("chemistry", 5*cm, height - 10.7*cm, 2*cm, 0.5*cm),
        
        # Subject marks (right column)
        ("physics", 14*cm, height - 7.7*cm, 2*cm, 0.5*cm),
        ("urdu", 14*cm, height - 8.3*cm, 2*cm, 0.5*cm),
        ("islamiat", 14*cm, height - 8.9*cm, 2*cm, 0.5*cm),
        ("sindhi", 14*cm, height - 9.5*cm, 2*cm, 0.5*cm),
        
        # Totals
        ("total", 3*cm, height - 11.9*cm, 3*cm, 0.5*cm),
        ("percentage", 13*cm, height - 11.9*cm, 3*cm, 0.5*cm),
        
        # Remarks
        ("behaviour", 3.5*cm, height - 13.7*cm, 10*cm, 0.5*cm),
        ("teachers_remarks", 5*cm, height - 14.3*cm, 12*cm, 0.5*cm),
    ]
    
    # Create AcroForm
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject({
        NameObject("/Fields"): ArrayObject([]),
        NameObject("/NeedAppearances"): NameObject("/true")
    })
    
    page = writer.pages[0]
    
    for field_name, x, y, w, h in fields:
        # Create text field annotation
        field = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject("/Tx"),  # Text field
            NameObject("/T"): TextStringObject(field_name),
            NameObject("/Rect"): ArrayObject([
                NumberObject(float(x)),
                NumberObject(float(y)),
                NumberObject(float(x + w)),
                NumberObject(float(y + h))
            ]),
            NameObject("/F"): NumberObject(4),  # Print flag
            NameObject("/Ff"): NumberObject(0),  # Field flags
        })
        
        # Add field to page annotations
        if "/Annots" not in page:
            page[NameObject("/Annots")] = ArrayObject([])
        page["/Annots"].append(writer._add_object(field))
        
        # Add to AcroForm fields
        writer._root_object["/AcroForm"]["/Fields"].append(writer._objects[-1])
    
    # Write output
    with open(output_path, "wb") as f:
        writer.write(f)
    
    print(f"Created sample PDF template: {output_path}")
    print(f"Form fields added: {len(fields)}")
    print("\nField names:")
    for name, *_ in fields:
        print(f"  - {name}")


if __name__ == "__main__":
    create_sample_marksheet_pdf("../sample_marksheet_template.pdf")
