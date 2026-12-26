"""Interactive initialization of a new owner workspace, using only local resources."""
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile

import roster

MODES = ('快議','圓桌','盲評','辯論','分工')
PEOPLE = tuple(roster.CLI)
SETTINGS = 'studio-settings.json'
from setup_ui import interactive, menu, header as section, accent


def ask(label, default, check, error):
    while True:
        value = input(f'  {label}  [{default}]  › ').strip() or default
        if value.lower() == '/q':
            raise EOFError
        if check(value):
            return value
        print('  ! ' + error)


def available(port):
    if not re.fullmatch(r'[0-9]{4,5}', port) or not 1024 <= int(port) <= 65535 or int(port) in (8787,8790):
        return False
    try:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', int(port)))
        return True
    except OSError:
        return False


def selection(raw):
    items = [x.strip() for x in raw.replace('，', ',').split(',')]
    return 2 <= len(items) <= 4 and len(set(items)) == len(items) and all(x in ('1','2','3','4') for x in items)


def plan(old):
    section(1, '工作區')
    print('  /q 離開，Enter 採用預設值。名稱僅顯示於登入後的工作台。')
    name = ask('助理顯示名稱', old.get('assistant','Kairos'),
               lambda s: re.fullmatch(r'[\w一-鿿 .-]{1,32}',s), '請用 1–32 字的中英文、數字、空格或 . _ -')
    project = ask('專案代號',old.get('project','AI-Lab'),
                  lambda s: re.fullmatch(r'[A-Za-z0-9_一-鿿-]{1,48}',s), '請用 1–48 字的中英文、數字、底線或短橫線')
    section(2, '團隊與議事規則')
    rows = []
    for i, person in enumerate(PEOPLE, 1):
        profile = json.loads((roster.DEFAULTS / (person+'.json')).read_text())
        cli = '找到 CLI' if shutil.which(roster.CLI[person]) else '未找到 CLI'
        rows.append((str(i),person.ljust(9),profile['role']+' · '+cli))
        if not interactive():print(f'  {i}   {person:9} {profile["role"]}  ·  {cli}')
    print('  示範可使用所有席位。正式模式需另確認登入。')
    raw = menu(2,'選擇席位 · 示範不需要 CLI',rows,old.get('seats','1,2,3,4').split(','),True) if interactive() else ask('依序選席，首席主持快議', old.get('seats','1,2,3,4'), selection, '請以逗號分隔 2–4 個不重複編號')
    people = [PEOPLE[int(x)-1] for x in raw.replace('，',',').split(',')]
    print('  1 快議   2 圓桌   3 盲評   4 辯論   5 分工')
    valid = [str(i) for i,n in enumerate((2,2,3,4,3),1) if n <= len(people)]
    details = ('獨立提案，首席總結','具名提案及交叉評論','匿名互評，排除自評','正方、反方、查核、裁決','首席拆解，末席驗收')
    options = [(i, MODES[int(i)-1],details[int(i)-1]) for i in valid]
    choice = menu(2,'預設討論方式',options,old.get('choice') if old.get('choice') in valid else '1') if interactive() else ask('預設討論方式',old.get('choice','1') if old.get('choice') in valid else '1',
                 lambda a: a in valid, '目前人數可選 ' + ' / '.join(valid))
    section(3, '本機服務')
    port = ask('Studio 連接埠',old.get('port','8891'),available,'請選可用的 1024–65535，排除 8787、8790')
    print('  1 示範 · 固定回覆，資料會儲存')
    print('  2 正式 · 啟動需再確認，會議可能外送資料並計費')
    mode = menu(3,'啟動偏好',[('1','示範','固定回覆，不呼叫模型'),('2','正式','啟動時需確認，會議可能外送資料並計費')],old.get('mode','1')) if interactive() else ask('啟動偏好', old.get('mode','1'), lambda v: v in ('1','2'), '請選 1 或 2')
    return dict(assistant=name,project=project,seats=','.join(str(PEOPLE.index(x)+1) for x in people),people=people,choice=choice,
                discussion=MODES[int(choice)-1],port=str(int(port)),mode=mode)


def install(root, p):
    root.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.synedria-',dir=root.parent) as tmp:
        stage = Path(tmp)/'workspace'
        env = dict(os.environ,KAIROS_HOME=str(stage))
        def run(*args):
            proc = subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('main.py')),*args],
                                  env=env, capture_output=True, text=True)
            if proc.returncode:
                raise ValueError('初始化失敗，未套用設定。' + proc.stderr.strip()[-300:])
        run('init','--project',p['project'])
        for f in (stage/'config/agents').glob('*.json'):
            profile = json.loads(f.read_text())
            profile['enabled'] = profile['name'] in p['people']
            f.write_text(json.dumps(roster.validate(profile),ensure_ascii=False,indent=2))
        templates = json.loads(Path(__file__).with_name('teams.json').read_text())
        subset = [t for t in templates if set(t['agents']) <= set(p['people'])]
        (stage/'teams.json').write_text(json.dumps(subset,ensure_ascii=False,indent=2))
        settings = dict(assistant=p['assistant'],port=int(p['port']),seats=p['people'],
                        discussion=p['discussion'],startup='demo' if p['mode']=='1' else 'live')
        (stage/SETTINGS).write_text(json.dumps(settings,ensure_ascii=False,indent=2)+'\n')
        run('status')
        root.mkdir(mode=0o700)
        try:
            stage.rename(root)
        except OSError:
            try:
                root.rmdir()
            except OSError:
                pass
            raise


def wizard(root):
    print(accent('\n  Synedria Community Edition v1.0.0-beta.4.1  /  NYX') + '\n  私人議會 · 首次設定\n')
    print('  資料目錄  ',root)
    if root.exists() or root.is_symlink():
        raise ValueError('目錄已存在，未覆寫。已有工作區請用 ./synedria start，另建請指定 SYNEDRIA_HOME。')
    print('  Enter 採用預設值   /q 離開   安裝不呼叫模型')
    p = {}
    try:
        while True:
            p = plan(p)
            section(4, '確認設定')
            print('  工作區    ',p['project'],' / ',p['assistant'])
            print('  預設席位  ',' → '.join(p['people']))
            print('  討論方式  ',p['discussion'])
            print('  啟動偏好  ', '示範' if p['mode']=='1' else '正式，啟動時需確認')
            print('  Studio     http://127.0.0.1:'+p['port'])
            print('  SQLite     Schema 5 · 本機備份 · LINE / OpenAB 關閉')
            print('  儲存位置  ',root)
            action = ask('Y 建立   E 修改   N 取消','N',lambda x: x.lower() in ('y','e','n'),'請輸入 Y、E 或 N').lower()
            if action=='y':
                break
            if action=='n':
                raise EOFError
    except (EOFError,KeyboardInterrupt):
        print('\n  已取消，未建立工作區。')
        return
    install(root,p)
    print(accent('\n  ✓ 已建立工作區')+'   服務尚未啟動')
    print('  ./synedria start   啟動 Studio\n  ./synedria token   查看私人登入碼\n  ./synedria status  檢查設定')
