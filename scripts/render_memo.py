from pathlib import Path
import re
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
root=Path(__file__).resolve().parents[1]
# Built-in Helvetica keeps reproduction portable; spell INR as Rs in the PDF.
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='MemoBody',fontName='Helvetica',fontSize=10,leading=14,textColor=colors.HexColor('#253e37'),spaceAfter=11))
styles.add(ParagraphStyle(name='MemoTitle',fontName='Helvetica-Bold',fontSize=24,leading=28,textColor=colors.HexColor('#153b3a'),spaceAfter=12))
styles.add(ParagraphStyle(name='MemoMeta',fontName='Helvetica',fontSize=9,leading=12,textColor=colors.HexColor('#657668'),spaceAfter=18))
parts=(root/'memo.md').read_text().replace('₹','Rs ').replace('—','-').replace('–','-').split('\n\n')
flow=[]
for i,part in enumerate(parts):
 part=part.strip()
 if not part: continue
 part=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',part)
 if i==0: flow.append(Paragraph(part.lstrip('# '),styles['MemoTitle']))
 elif i==1: flow.append(Paragraph(part,styles['MemoMeta']))
 else: flow.append(Paragraph(part,styles['MemoBody']))
def footer(canvas,doc):
 canvas.setStrokeColor(colors.HexColor('#cbd6c6'));canvas.line(42,36,A4[0]-42,36)
 canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#657668'));canvas.drawString(42,24,'PRIVATE ENGAGEMENT  |  Kestrel Home  |  Evidence: Apr-Jun 2026 holdout');canvas.drawRightString(A4[0]-42,24,'1')
SimpleDocTemplate(str(root/'memo.pdf'),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=39,bottomMargin=45).build(flow,onFirstPage=footer,onLaterPages=footer)
from pypdf import PdfReader
assert len(PdfReader(root/'memo.pdf').pages)==1,'Memo must fit one page'
print('memo.pdf: one page')
