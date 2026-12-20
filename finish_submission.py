"""Run after recording and uploading the personally narrated video."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from urllib.parse import urlparse
import os,subprocess,sys
root=Path(__file__).resolve().parent
os.chdir(root)
subprocess.run([sys.executable,'verify_project.py'],check=True)
def link(label):
 while True:
  url=input(label+' (paste the full https link): ').strip()
  if urlparse(url).scheme=='https' and urlparse(url).netloc:return url
  print('Please paste a valid https link.')
video=link('Your narrated video')
repo=link('Your GitHub repository')
readme=Path('README.md')
s=readme.read_text(encoding='utf8').split('<!-- submission links -->')[0].rstrip()
readme.write_text(s+'\n\n<!-- submission links -->\n## Submission links\n\n[Recorded walkthrough](<'+video+'>) · [Repository](<'+repo+'>)\n',encoding='utf8')
output=root.parent/'Poonam_Final_Submission.zip'
i=1
while output.exists():
 i+=1
 output=root.parent/f'Poonam_Final_Submission_{i}.zip'
with ZipFile(output,'x',ZIP_DEFLATED,compresslevel=1) as z:
 for name in Path('submission_files.txt').read_text(encoding='utf8').splitlines():
  f=Path(name)
  if f.is_absolute() or '..' in f.parts or f.is_symlink():raise ValueError(name)
  z.write(f,'icu-sepsis-early-warning-poonam-lonkar/'+f.as_posix())
with ZipFile(output) as z:
 if z.testzip():raise ValueError('ZIP integrity check failed')
print('Verified ZIP:',output)
print('Video linked in README. Push the updated README to GitHub and check link access before submitting.')
