"""Download the user-shared SBAN archive; Google confirmation is parsed, never executed."""
import argparse
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import urllib.parse
import urllib.request

class DownloadForm(HTMLParser):
    def __init__(self):
        super().__init__(); self.action=None; self.fields={}
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=='form': self.action=attrs.get('action')
        if tag=='input' and attrs.get('name'): self.fields[attrs['name']]=attrs.get('value','')

def download(file_id, output, expected_sha256=None):
    output=Path(output)
    if output.exists(): raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    url='https://drive.google.com/uc?'+urllib.parse.urlencode(dict(export='download',id=file_id))
    response=urllib.request.urlopen(url,timeout=120)
    if 'text/html' in response.headers.get('Content-Type',''):
        form=DownloadForm();form.feed(response.read().decode());response.close()
        if not form.action: raise RuntimeError('No public download form; check sharing permissions')
        parsed=urllib.parse.urlparse(form.action)
        if parsed.scheme!='https' or parsed.hostname not in {'drive.google.com','drive.usercontent.google.com'}:
            raise ValueError('Unexpected download destination')
        response=urllib.request.urlopen(form.action+'?'+urllib.parse.urlencode(form.fields),timeout=120)
    if 'text/html' in response.headers.get('Content-Type',''):
        response.close();raise RuntimeError('Expected archive, received HTML')
    partial=output.with_suffix(output.suffix+'.part')
    digest=hashlib.sha256()
    with response,partial.open('xb') as f:
        while chunk:=response.read(8*1024*1024):
            digest.update(chunk);f.write(chunk)
    if expected_sha256 and digest.hexdigest()!=expected_sha256:
        raise ValueError('Archive checksum mismatch; partial retained for diagnosis')
    partial.rename(output)
    print('Saved',output,'SHA256',digest.hexdigest())

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--file-id',default='1abmem6yvmEnadwKEga92ffTiId5VcxAf');p.add_argument('--output',default='/workspace/datasets/SBAN.zip');p.add_argument('--sha256');a=p.parse_args();download(a.file_id,a.output,a.sha256)
