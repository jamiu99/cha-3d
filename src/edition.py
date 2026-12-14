"""CHA edition metadata, used by both Blender and Pillow."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
import sys

# Blender passes script arguments after --; Pillow receives them directly.
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
LOOKS={'vinyl':'B','fur':'A'}
EDITION=args.pop(0) if args and args[0] in LOOKS else 'vinyl'
OUT=ROOT/'stickers'/EDITION
SHOW=ROOT/'renders'/EDITION
TMP=ROOT/'renders'/'tmp'/EDITION

def select():
    from look import set_look
    set_look(LOOKS[EDITION])
    print('Finish:',EDITION,flush=True)
TITLES='我猹 吃瓜 送你瓜 偷瓜 开心 OMG 不屑 晚安 冻住 Power 我看看 收到 谢谢 求求了 裂开 下班 加班 比心 记者猹 大哭'.split()
def stem(i):return f'{i:02d}-{TITLES[i-1]}'

# 80 ms is an exact number of ticks in either GIF or WebP.
TICK=80
CYCLES={2:18,5:16,8:22,20:16,16:12,18:16,6:14,7:18,13:20,12:16}
# Preview the same four beats even when a previous full take exists on disk.
PROOF={2:(0,5,7,11),5:(2,4,8,13),8:(0,6,12,18),20:(0,3,6,11),16:(0,3,6,9),
       18:(1,4,6,8),6:(0,4,6,10),7:(0,5,9,12),13:(0,5,8,15),12:(0,3,6,10)}
def frames(i):return TMP/'cycles'/f'{i:02d}'
