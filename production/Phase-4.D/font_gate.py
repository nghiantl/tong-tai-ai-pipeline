"""Local SFNT font gate. No download, no bundled fonts, no automatic approval."""
import argparse,json,struct,re
from pathlib import Path
import text_plan as t
def cmap_glyphs(path,chars):
    b=Path(path).read_bytes()
    t.check(len(b)<=64*1024*1024 and b[:4] in (b"\x00\x01\x00\x00",b"OTTO"),"single SFNT TTF/OTF required")
    def u16(p):return struct.unpack_from(">H",b,p)[0]
    def u32(p):return struct.unpack_from(">I",b,p)[0]
    tables={}
    for i in range(u16(4)):
        p=12+16*i;off=u32(p+8);size=u32(p+12)
        t.check(off+size<=len(b),"invalid table bounds")
        tables[b[p:p+4]]=(off,size)
    base,size=tables[b"cmap"];end=base+size
    covered=set()
    for i in range(u16(base+2)):
        p=base+4+8*i;platform=u16(p);encoding=u16(p+2)
        if not (platform==0 or platform==3 and encoding in (1,10)):continue
        s=base+u32(p+4);t.check(s+4<=end,"cmap bounds");fmt=u16(s)
        if fmt==12:
            limit=s+u32(s+4);n=u32(s+12);t.check(limit<=end and s+16+12*n<=limit,"format12 bounds")
            for j in range(n):
                p=s+16+12*j;a,z,g=u32(p),u32(p+4),u32(p+8)
                covered.update(c for c in chars if a<=c<=z and g+c-a!=0)
        elif fmt==4:
            limit=s+u16(s+2);n=u16(s+6)//2;ends=s+14;starts=ends+2*n+2;delta=starts+2*n;offset=delta+2*n
            t.check(limit<=end and offset+2*n<=limit,"format4 bounds")
            for j in range(n):
                a,z,d,o=u16(starts+2*j),u16(ends+2*j),u16(delta+2*j),u16(offset+2*j)
                for c in chars:
                    if a<=c<=z:
                        if o:
                            p=offset+2*j+o+2*(c-a);t.check(p+2<=limit,"glyph bounds");g=u16(p);g=(g+d)&65535 if g else 0
                        else:g=(c+d)&65535
                        if g:covered.add(c)
    return covered
def inspect(font,license_file,source,expected_font=None,expected_license=None):
    font=Path(font);license_file=Path(license_file)
    t.check(font.is_file() and license_file.is_file(),"font and OFL text required")
    t.check(source.startswith("https://github.com/notofonts/"),"Noto upstream provenance URL required")
    lic=license_file.read_text(encoding="utf-8-sig")
    t.check("SIL OPEN FONT LICENSE" in lic.upper() and "VERSION 1.1" in lic.upper(),"OFL 1.1 declaration required")
    fsha,lsha=t.sha(font),t.sha(license_file)
    if expected_font is not None:t.check(fsha==expected_font and lsha==expected_license,"font/license hash mismatch")
    chars={ord(c) for x in t.suite() for c in x["text"] if c!="\n"}
    prod={ord(c) for c in t.TITLE+t.QUOTE if c!="\n"}
    covered=cmap_glyphs(font,chars|prod)
    missing=sorted(chars-covered);t.check(not missing,"missing synthetic glyphs: "+str(missing))
    return {"font_sha256":fsha,"license_sha256":lsha,"source":source,"license":"OFL-1.1 declared","synthetic_glyphs":len(chars),"missing_synthetic":[],"missing_production":[f"U+{c:04X}" for c in sorted(prod-covered)],"production_authorized":False,"provenance_status":"owner_supplied_not_independently_authenticated"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--font",required=True);p.add_argument("--license",required=True);p.add_argument("--source",required=True);a=p.parse_args();print(json.dumps(inspect(a.font,a.license,a.source)))
