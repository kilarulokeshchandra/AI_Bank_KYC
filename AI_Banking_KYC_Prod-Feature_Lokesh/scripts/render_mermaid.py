import urllib.parse
import urllib.request
from pathlib import Path

mmd_path = Path('docs/diagrams/architecture-flow.mmd')
svg_path = Path('docs/diagrams/architecture-flow.svg')
png_path = Path('docs/diagrams/architecture-flow.png')

if not mmd_path.exists():
    print('Input file not found:', mmd_path)
    raise SystemExit(1)

m = mmd_path.read_text(encoding='utf-8')
enc = urllib.parse.quote(m, safe='')

base = 'https://mermaid.ink'

# fetch svg
svg_url = f"{base}/svg/{enc}"
print('Fetching SVG from', svg_url)
with urllib.request.urlopen(svg_url) as r:
    svg_data = r.read()
    svg_path.write_bytes(svg_data)
    print('Saved SVG to', svg_path, 'bytes=', len(svg_data))

# fetch png
png_url = f"{base}/png/{enc}"
print('Fetching PNG from', png_url)
with urllib.request.urlopen(png_url) as r:
    png_data = r.read()
    png_path.write_bytes(png_data)
    print('Saved PNG to', png_path, 'bytes=', len(png_data))

print('Done')