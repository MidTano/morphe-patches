#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Append a Quick Settings service without rebuilding existing APK resources."""
import copy
import re
import struct as s
import sys
import zipfile as z

ANDROID = 'http://schemas.android.com/apk/res/android'
SERVICE = 'app.hxreborn.extension.vpnsuper.VpnQuickTile'
PACKAGE = 'com.free.vpn.super.hotspot.open'
ICON = 0x7f08052e
NO = 0xffffffff


def patch_xml(xml):
    def read(fmt, offset): return s.unpack_from('<' + fmt, xml, offset)
    assert read('HHI', 0) == (3, 8, len(xml)), 'Unsupported manifest header'
    typ, head, size, count, styles, flags, start, style_start = read('HH6I', 8)
    assert (typ, head, styles, flags, style_start) == (1, 28, 0, 0, 0), 'Unexpected string pool'
    data = bytearray(xml[8 + start:8 + size]); off = list(read(f'{count}I', 36))
    strings = []
    for pos in off:
        length, = s.unpack_from('<H', data, pos)
        assert length < 0x8000
        strings.append(data[pos + 2:pos + 2 + 2 * length].decode('utf-16le'))
    i = 8 + size
    kind, h, n = read('HHI', i)
    assert (kind, h) == (0x180, 8)
    ids = list(read(f'{(n-8)//4}I', i+8)); i += n

    def intern(t):
        if t not in strings:
            val = t.encode('utf-16le'); off.append(len(data)); strings.append(t)
            data.extend(s.pack('<H', len(val)//2) + val + b'\0\0')
        return strings.index(t)

    def attr(resid, kind, value):
        return (ids.index(resid), kind, value)

    def node(kind, body):
        return s.pack('<HHIII', kind, 16, 16+len(body), 0, NO) + body

    def tag(name, attrs=(), children=b''):
        name = intern(name); values = b''
        for key, kind, value in sorted(attrs):
            raw = intern(value) if kind == 3 else NO
            values += s.pack('<IIIHBBI', intern(ANDROID), key, raw, 8, 0, kind, raw if kind == 3 else value)
        return (node(0x102, s.pack('<II6H', NO, name, 20,20,len(attrs),0,0,0) + values)
                + children + node(0x103, s.pack('<II', NO, name)))

    name = lambda value: attr(0x01010003, 3, value)
    assert SERVICE not in strings, 'Tile is already installed'
    app = strings.index('application'); end_app = None
    package = version = None
    while i < len(xml):
        kind, h, n = read('HHI', i)
        assert n >= h >= 8 and i+n <= len(xml)
        if kind == 0x102 and strings[read('I', i+20)[0]] == 'manifest':
            startattr, sizeattr, num = read('HHH', i+24)
            for a in range(num):
                ns, key, raw, _, _, k, v = read('IIIHBBI', i+16+startattr+a*sizeattr)
                if ns == NO and strings[key] == 'package' and k == 3: package = strings[v]
                if key < len(ids) and ids[key] == 0x0101021b: version = v
        if kind == 0x103 and read('I', i+20)[0] == app: end_app = i
        i += n
    assert (package, version) == (PACKAGE, 23600), 'Requires VPN Super Unlimited Proxy 2.36.0 (23600)'
    assert end_app is not None, 'Missing application end tag'
    service = tag('service', [attr(0x01010001,3,'VPN Super'), attr(0x01010002,1,ICON), name(SERVICE),
                              attr(0x01010006,3,'android.permission.BIND_QUICK_SETTINGS_TILE'),
                              attr(0x01010010,18,NO)],
                  tag('intent-filter', children=tag('action', [name('android.service.quicksettings.action.QS_TILE')])) +
                  tag('meta-data', [name('android.service.quicksettings.TOGGLEABLE_TILE'),attr(0x01010024,18,NO)]))
    data += b'\0' * (-len(data) % 4)
    start = 28+4*len(off)
    pool = s.pack('<HH6I',1,28,start+len(data),len(off),0,0,start,0)+s.pack(f'<{len(off)}I',*off)+data
    body = pool + xml[8+size:end_app] + service + xml[end_app:]
    return s.pack('<HHI',3,8,len(body)+8) + body


def overlay(source, dex, output):
    with z.ZipFile(source) as src, z.ZipFile(output, 'w') as out:
        names=src.namelist()
        assert len(names) == len(set(names)), 'Duplicate entries in input'
        indexes=[int(m[1] or 1) for n in names if (m:=re.fullmatch(r'classes(\d*)\.dex',n))]
        assert indexes
        for entry in src.infolist():
            n=entry.filename
            if re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|DSA|EC))',n,re.I):
                continue
            b=src.read(entry)
            out.writestr(copy.copy(entry), patch_xml(b) if n=='AndroidManifest.xml' else b)
        out.writestr(f'classes{max(indexes)+1}.dex',open(dex,'rb').read(),z.ZIP_DEFLATED)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit('Usage: overlay.py input.apk classes.dex unsigned.apk')
    overlay(*sys.argv[1:])
