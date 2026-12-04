"""Hash-bound clip reuse; unfinished/changed clips are never cache hits."""
import hashlib,json
from pathlib import Path

def fingerprint(source_sha,arguments,renderer_sha):
 return hashlib.sha256(json.dumps({'sourceSha256':source_sha,'arguments':list(map(str,arguments)),'rendererSha256':renderer_sha},sort_keys=True).encode()).hexdigest()

def reusable(path,receipt,expected):
 path=Path(path)
 if not path.is_file() or not receipt or receipt.get('fingerprint')!=expected or path.stat().st_size==0:return False
 return hashlib.sha256(path.read_bytes()).hexdigest()==receipt.get('sha256')
