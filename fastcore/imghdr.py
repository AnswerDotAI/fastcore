"Recognize image file formats from their first few bytes."

from .xtras import maybe_open

__all__ = ['what']

def what(file, h=None):
    "Recognize the image header in a path, open binary file or supplied bytes `h`. Return None for an unknown format."
    if h is None:
        with maybe_open(file, 'rb') as f:
            if f is file: pos = f.tell()
            h = f.read(32)
            if f is file: f.seek(pos)
    if h[6:10] in (b'JFIF', b'Exif') or h[:4] in (b'\xff\xd8\xff\xdb', b'\xff\xd8\xff\xe2', b'\xff\xd8\xff\xe1', b'\xff\xd8\xff\xfe'): return 'jpeg'
    if h.startswith(b'\x89PNG\r\n\x1a\n'): return 'png'
    if h.startswith((b'GIF87a', b'GIF89a')): return 'gif'
    if h.startswith((b'MM', b'II')): return 'tiff'
    if h.startswith(b'\x01\xda'): return 'rgb'
    if h.startswith(b'P') and len(h)>=3 and h[2] in b' \t\n\r':
        if h[1] in b'14': return 'pbm'
        if h[1] in b'25': return 'pgm'
        if h[1] in b'36': return 'ppm'
    if h.startswith(b'\x59\xa6\x6a\x95'): return 'rast'
    if h.startswith(b'#define '): return 'xbm'
    if h.startswith(b'BM'): return 'bmp'
    if h.startswith(b'RIFF') and h[8:12]==b'WEBP': return 'webp'
    if h.startswith(b'\x76\x2f\x31\x01'): return 'exr'
