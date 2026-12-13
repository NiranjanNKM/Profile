# Run the untrusted PDF parser in a short-lived, resource-limited subprocess.
import io,re,resource,sys,unicodedata
resource.setrlimit(resource.RLIMIT_AS,(384*1024**2,384*1024**2))
resource.setrlimit(resource.RLIMIT_CPU,(5,5))
from pypdf import PdfReader
pdf=PdfReader(io.BytesIO(sys.stdin.buffer.read()))
if pdf.is_encrypted or not 1<=len(pdf.pages)<=15:
    sys.exit(1)
text=' '.join(page.extract_text() or '' for page in pdf.pages)
text=unicodedata.normalize('NFKC',text).casefold()
text=re.sub(r'[\w.+-]+@[\w.-]+|(?:\+?\d[\s().-]*){10,14}',' ',text)
text=re.sub(r'[^\w]','',text)
if len(text)>150000:
    sys.exit(1)
print(text)
