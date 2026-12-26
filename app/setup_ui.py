"""Small POSIX terminal UI with a line-oriented fallback."""
import os
import select
import shutil
import sys
import termios
import tty


def interactive():
    w,h = shutil.get_terminal_size()
    return (sys.stdin.isatty() and sys.stdout.isatty() and w>=68 and h>=22
            and os.getenv('TERM')!='dumb' and not os.getenv('SYNEDRIA_PLAIN'))


def paint(s, style):
    return f'\033[{style}m{s}\033[0m' if interactive() and 'NO_COLOR' not in os.environ else s


def accent(s):
    return paint(s,'1;38;2;255;131;198')


def violet(s):
    return paint(s,'1;38;2;196;155;255')


def signature():
    if not interactive():
        return 'Synedria Community Edition v1.0.0-beta.4.1  /  NYX'
    return '\n'.join((
        '  '+accent('▝█▄▄  ')+violet('  ▄▄█▘')+'    '+paint('Synedria','1')+' Community Edition v1.0.0-beta.4.1',
        '  '+accent('▐ ◈ ▀▄')+violet('▄▀ ◈ ▌')+'    '+accent('NYX')+'  '+paint('議會夜梟','2'),
        '  '+accent(' ▀▀▄ ▝')+violet('▘ ▄▀▀ '),
    ))


def header(n, label):
    if interactive():
        print('\033[2J\033[H',end='')
    print(signature())
    print('  '+paint('─'*60,'2'))
    tabs=['01 工作區','02 議會','03 服務','04 確認']
    print('  '+'    '.join(accent('▸ '+x) if i==n else violet('✓ '+x) if i<n else '  '+x for i,x in enumerate(tabs,1)))
    print('\n  '+paint(label,'1')+'\n')


def key():
    fd=sys.stdin.fileno()
    b=os.read(fd,1)
    if b==b'\x1b':
        if select.select([fd],[],[],0.15)[0] and os.read(fd,1) in (b'[',b'O') and select.select([fd],[],[],0.15)[0]:
            return {b'A':'up',b'B':'down',b'C':'down',b'D':'up'}.get(os.read(fd,1),'')
        raise EOFError
    if b in (b'q',b'Q',b'\x03',b'\x04',b''):
        raise EOFError
    return b.decode('ascii','ignore').lower()


def menu(step, title, rows, initial, multi=False):
    """Rows are (shortcut, title, detail). Selection order determines speaker order."""
    fd=sys.stdin.fileno()
    saved=termios.tcgetattr(fd)
    index=0 if multi else next(i for i,r in enumerate(rows) if r[0]==initial)
    picks=list(initial) if multi else []
    problem=''
    try:
        tty.setcbreak(fd)
        print('\033[?25l',end='')
        while True:
            header(step,title)
            for i,(code,text,note) in enumerate(rows):
                flag='›' if index==i else ' '
                mark=('['+str(picks.index(code)+1)+']' if code in picks else '[ ]') if multi else code
                line=f'  {flag}  {mark}   {text}'
                print((accent(line) if i==index else line)+'   '+(violet(note) if i==index else note))
            if multi:
                print('\n  '+(' → '.join(rows[int(v)-1][1].strip() for v in picks) or '尚未選席'))
                print('  '+(problem or '至少兩席。取消再勾選可調整順序。'))
            print('\n  '+paint('─'*60,'2'))
            print('  ↑ ↓ 移動   '+('Space 勾選   ' if multi else '')+'Enter 確認   Esc 離開',flush=True)
            ch=key()
            if ch in ('up','down'):
                index=(index+(1 if ch=='down' else -1))%len(rows)
            elif ch in ('\n','\r'):
                if not multi:
                    return rows[index][0]
                if len(picks)>=2:
                    return ','.join(picks)
                problem='請至少選擇兩位成員。'
            elif ch==' ' and multi:
                code=rows[index][0]
                picks.remove(code) if code in picks else picks.append(code)
                problem=''
            elif ch:
                index=next((i for i,r in enumerate(rows) if ch==r[0]),index)
    finally:
        termios.tcsetattr(fd,termios.TCSADRAIN,saved)
        print('\033[?25h',end='',flush=True)
