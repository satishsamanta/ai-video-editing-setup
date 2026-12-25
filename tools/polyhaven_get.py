"""Download Poly Haven (CC0) assets with their textures.
python polyhaven_get.py <out_dir> <res> <id> [<id> ...]   (models/textures as .blend, hdris as .hdr)"""
import json, os, sys, urllib.request
out, res, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
UA = {'User-Agent': 'video-workspace-asset-fetch/1.0'}
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
def save(url, path):
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url); open(path, 'wb').write(data)
for aid in ids:
    files = json.loads(get(f'https://api.polyhaven.com/files/{aid}'))
    d = os.path.join(out, aid)
    if 'hdri' in files:
        f = files['hdri'][res]['hdr']; save(f['url'], os.path.join(d, os.path.basename(f['url'])))
    else:
        f = files['blend'][res]['blend']
        save(f['url'], os.path.join(d, os.path.basename(f['url'])))
        for rel, inc in f.get('include', {}).items():
            save(inc['url'], os.path.join(d, rel))
    json.dump({'id': aid, 'source': f'https://polyhaven.com/a/{aid}', 'license': 'CC0 1.0'}, open(os.path.join(d, 'license.json'), 'w'))
    print('OK', aid)
