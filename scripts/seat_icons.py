"""Small numbered seat markers for webhook messages, deterministic PNG, no fonts."""
import struct
import zlib

COLORS=['915534','356c86','62499d','146a5d','8d4163','536320','694735','414777']
DIGITS=['010110010010111','111001111100111','111001111001111','101101111001001',
        '111100111001111','111100111101111','111001010010010','111101111101111']


def icon(n):
    def part(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    base=bytes.fromhex(COLORS[n])
    rows=bytearray()
    for y in range(96):
        rows.append(0)
        for x in range(96):
            i,j=(x-33)//10,(y-23)//10
            mark=0<=i<3 and 0<=j<5 and DIGITS[n][j*3+i]=='1'
            ring=39**2<(x-48)**2+(y-48)**2<41**2
            rows.extend(b'\xff\xfa\xf0' if mark or ring else base)
    return (b'\x89PNG\r\n\x1a\n'+part(b'IHDR',struct.pack('>IIBBBBB',96,96,8,2,0,0,0))
            +part(b'IDAT',zlib.compress(bytes(rows),9))+part(b'IEND',b''))
