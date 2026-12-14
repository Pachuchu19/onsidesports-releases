"""Distribution-only verification. No private source access and no APK signing keys."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error
from urllib.parse import urlparse, urljoin, quote

REPO='Pachuchu19/onsidesports-releases'
MAX=250*1024*1024

def fail(message): raise ValueError(message)
def run(args): return subprocess.check_output([str(x) for x in args],text=True,encoding='utf-8').strip()
def digest(path): return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()

def api(path,method='GET',payload=None,optional=False):
    if os.environ.get('GITHUB_ACTIONS')!='true':
        args=['gh','api',path,'--method',method]
        if payload is not None:args+=['--input','-']
        result=subprocess.run(args,input=None if payload is None else json.dumps(payload),text=True,encoding='utf-8',capture_output=True)
        if result.returncode:
            if optional and 'HTTP 404' in result.stderr:return None
            fail('GitHub API local operation failed; verify the existing gh login and repository access')
        return json.loads(result.stdout) if result.stdout else None
    if not os.environ.get('GH_TOKEN'):fail('Automatic repository token required in Actions')
    req=urllib.request.Request('https://api.github.com/'+path,
      headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'},
      method=method,data=None if payload is None else json.dumps(payload).encode())
    try:
        with urllib.request.urlopen(req,timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        if optional and e.code==404:return None
        raise

def download(url,destination,limit):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    opener=urllib.request.build_opener(NoRedirect())
    for hop in range(4):
        p=urlparse(url)
        if p.scheme!='https' or p.hostname not in {'github.com','raw.githubusercontent.com','release-assets.githubusercontent.com','objects.githubusercontent.com'} or p.username or p.password or p.port or p.fragment:fail('Untrusted download origin')
        try:
            # No Authorization headers on public asset/CDN downloads.
            with opener.open(urllib.request.Request(url,headers={'User-Agent':'OnSideSports-distribution-verifier','Cache-Control':'no-cache'}),timeout=60) as response:
                if response.status!=200:fail('Public asset unavailable')
                with destination.open('wb') as output:
                    total=0
                    while chunk:=response.read(1024*1024):
                        total+=len(chunk)
                        if total>limit:fail('Public asset too large')
                        output.write(chunk)
                return
        except urllib.error.HTTPError as e:
            if e.code not in {301,302,303,307,308}:raise
            url=urljoin(url,e.headers['Location'])
    fail('Too many redirects')

def semver(v):
    m=re.fullmatch(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)-beta\.([1-9]\d*)',v)
    if not m:fail('Invalid Android Beta version')
    return tuple(map(int,m.groups()))

def verify_manifest(directory,expected):
    cert=directory/'signing-certificate.der'
    if digest(cert)!=expected:fail('Public signing certificate differs from reviewed identity')
    subject=run(['openssl','x509','-inform','DER','-in',cert,'-noout','-subject'])
    if 'android debug' in subject.lower():fail('Debug signing identity rejected')
    public_key=run(['openssl','x509','-inform','DER','-in',cert,'-pubkey','-noout'])
    (directory/'public.pem').write_text(public_key,encoding='ascii')
    (directory/'signature.bin').write_bytes(base64.b64decode((directory/'manifest.sig').read_text(encoding='ascii').strip(),validate=True))
    run(['openssl','dgst','-sha256','-verify',directory/'public.pem','-signature',directory/'signature.bin',directory/'manifest.json'])

def main():
    if os.environ.get('GITHUB_REPOSITORY',REPO)!=REPO or os.environ.get('GITHUB_REF','refs/heads/main')!='refs/heads/main':fail('Promotion is restricted to this repository main branch')
    selected=os.environ.get('RELEASE_TAG','')
    if not selected.startswith('android-beta-v'):fail('Explicit Android Beta tag required')
    v=selected.removeprefix('android-beta-v');semver(v)
    expected=os.environ.get('ANDROID_SIGNING_SHA256','')
    if not re.fullmatch('[a-f0-9]{64}',expected):fail('Reviewed ANDROID_SIGNING_SHA256 required')
    prefix='repos/'+REPO
    repository=api(prefix)
    if repository['private'] or repository['default_branch']!='main':fail('Wrong distribution repository')
    release=api(prefix+'/releases/tags/'+quote(selected,safe=''))
    if release['draft'] or not release['prerelease'] or release['tag_name']!=selected:fail('Select an already published Beta release')
    apk=f'onsidesports-android-{v}.apk'
    names={apk,'manifest.json','manifest.sig','signing-certificate.der','SHA256SUMS.txt','RELEASE-NOTES.md'}
    if len(release['assets'])!=len(names) or {a['name'] for a in release['assets']}!=names:fail('Public release asset allowlist mismatch')
    with tempfile.TemporaryDirectory(prefix='onside-promotion-') as tmp:
        directory=Path(tmp)
        for asset in release['assets']:
            url=f'https://github.com/{REPO}/releases/download/{selected}/{asset["name"]}'
            if asset['browser_download_url']!=url:fail('Unexpected public asset URL')
            limit=MAX if asset['name']==apk else 131072
            download(url,directory/asset['name'],limit)
        verify_manifest(directory,expected)
        m=json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
        keys={'schema','platform','channel','package_id','version','version_code','notes','url','sha256','size_bytes','certificate_sha256','published_at'}
        if set(m)!=keys or m['schema']!=1 or m['platform']!='android' or m['channel']!='beta' or m['version']!=v or m['package_id']!='com.onsidesports.mobile' or m['certificate_sha256']!=expected:fail('Manifest identity mismatch')
        if not isinstance(m['version_code'],int) or not 1<=m['version_code']<=2100000000:fail('Invalid versionCode')
        if m['url']!=f'https://github.com/{REPO}/releases/download/{selected}/{apk}' or m['sha256']!=digest(directory/apk) or m['size_bytes']!=(directory/apk).stat().st_size:fail('APK integrity mismatch')
        if m['notes']!=(directory/'RELEASE-NOTES.md').read_text(encoding='utf-8'):fail('Release notes mismatch')
        checksums=''.join(f'{digest(directory/f)}  {f}\n' for f in sorted(names-{'SHA256SUMS.txt'}))
        if checksums!=(directory/'SHA256SUMS.txt').read_text(encoding='utf-8'):fail('SHA256SUMS mismatch')
        sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0'
        result=run([sdk/'apksigner','verify','--verbose','--print-certs',directory/apk])
        certs=re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([a-fA-F0-9]+)$',result,re.M)
        if len(certs)!=1 or certs[0].lower()!=expected or 'android debug' in result.lower():fail('Official APK signature verification failed')
        badging=run([sdk/'aapt','dump','badging',directory/apk])
        if not re.search(r"^package: name='com\.onsidesports\.mobile' versionCode='"+str(m['version_code'])+r"' versionName='"+re.escape(v)+r"'",badging,re.M) or re.search(r'^application-debuggable',badging,re.M):fail('APK application/version mismatch')
        head=api(prefix+'/git/ref/heads/main')['object']['sha']
        files={}
        for extension in ['json','sig']:
            files[extension]=api(prefix+f'/contents/channels/android/beta.{extension}?ref={head}',optional=True)
        if (files['json'] is None)!=(files['sig'] is None):fail('Incomplete previous channel; review before promotion')
        same=False
        if files['json'] is not None:
            previous_bytes=base64.b64decode(files['json']['content'])
            previous_sig=base64.b64decode(files['sig']['content'])
            (directory/'previous.json').write_bytes(previous_bytes)
            (directory/'previous.bin').write_bytes(base64.b64decode(previous_sig.strip(),validate=True))
            run(['openssl','dgst','-sha256','-verify',directory/'public.pem','-signature',directory/'previous.bin',directory/'previous.json'])
            previous=json.loads(previous_bytes)
            if previous.get('certificate_sha256')!=expected or previous.get('package_id')!=m['package_id']:fail('Previous channel identity mismatch')
            same=previous_bytes==(directory/'manifest.json').read_bytes() and previous_sig==(directory/'manifest.sig').read_bytes()
            if not same and (previous['version_code']>=m['version_code'] or semver(previous['version'])>=semver(v)):fail('Channel downgrade or conflicting same version blocked')
        if not same:
            base_tree=api(prefix+'/git/commits/'+head)['tree']['sha']
            tree=[]
            for extension in ['json','sig']:
                content=base64.b64encode((directory/f'manifest.{extension}').read_bytes()).decode()
                blob=api(prefix+'/git/blobs','POST',{'content':content,'encoding':'base64'})
                tree.append({'path':f'channels/android/beta.{extension}','mode':'100644','type':'blob','sha':blob['sha']})
            new_tree=api(prefix+'/git/trees','POST',{'base_tree':base_tree,'tree':tree})
            commit=api(prefix+'/git/commits','POST',{'message':'Promote Android Beta '+v,'tree':new_tree['sha'],'parents':[head]})
            api(prefix+'/git/refs/heads/main','PATCH',{'sha':commit['sha'],'force':False})
        # Verify public CDN visibility, including paired signature. No token sent.
        for attempt in range(3):
            visible=True
            for extension in ['json','sig']:
                target=directory/f'visible.{extension}'
                download(f'https://raw.githubusercontent.com/{REPO}/main/channels/android/beta.{extension}?check={time.time_ns()}',target,131072)
                visible=visible and target.read_bytes()==(directory/f'manifest.{extension}').read_bytes()
            if visible:
                print('Published Android Beta verified and promoted: '+v)
                return
            time.sleep(2)
        fail('Promotion committed; public CDN propagation pending. Retry this same tag; do not replace assets.')

if __name__=='__main__':
    try:main()
    except Exception as error:
        print('Android promotion stopped: '+(str(error) if isinstance(error,ValueError) else type(error).__name__),file=sys.stderr)
        sys.exit(1)
