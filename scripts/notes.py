from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
from pathlib import Path
c=Canvas('reports/Narration.pdf',pagesize=(595,842))
def write(x,y,s,n=11,b=False,col='#17374A'):
 c.setFillColor(HexColor(col));c.setFont('Helvetica-Bold' if b else 'Helvetica',n);c.drawString(x,y,s)
def stamp(n):return f'{n//2:02d}:{n%2*30:02d}'
for i,line in enumerate(Path('reports/walkthrough.txt').read_text().splitlines()):
 k,title,s=line.split('|')
 if i%4==0:
  write(36,796,'POONAM SUNIL LONKAR     /     ICU EARLY WARNING                                   '+str(i//4+1)+'  OF  5',11,True,'#007665')
  write(36,752,'Walkthrough   /   '+stamp(i)+' to '+stamp(i+4),23,True)
  write(36,726,'Each scene lasts 30 seconds. Speak for 25 to 28 seconds and pause at the change.',11)
 y=677-161*(i%4)
 write(36,y,stamp(i)+' - '+stamp(i+1),12,True,'#007665')
 write(142,y,title,14,True)
 rows=simpleSplit(s,'Helvetica',12,510)
 assert len(rows)<=7
 for j,row in enumerate(rows):write(36,y-25-16*j,row,12)
 if i%4==3:
  write(36,38,'Research and education only     /     PhysioNet 2019     /     Speaker notes',10,False,'#007665')
  c.showPage()
c.save()
