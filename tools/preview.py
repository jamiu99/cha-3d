"""生成单文件预览页 index.html（图片全部内联，双击即可打开）。
用法：uv run --no-project --with pillow python tools/preview.py
"""
import base64, html, io, re, time
from pathlib import Path
from PIL import Image

R = Path(__file__).resolve().parent.parent
CN = dict(default='中性', laugh='大笑', squeeze='眯眼笑', wink='单眼眨', stars='星星眼', bashful='害羞', love='心动',
          proud='得意', sly='坏笑', sleepy='困了', surprise='惊讶', omg='OMG', puzzled='疑惑', awkward='尴尬',
          dizzy='晕', please='求求了', bawl='大哭', angry='生气', disdain='不屑', speechless='无语')
POSE = {'overhead': '举手', 'cupped': '捧到嘴边', 'together': '合十', 'hug': '抱东西', 'hips': '叉腰', 'cheeks': '托腮', 'hide': '捂眼',
        'offer': '递东西', 'point': '指向', 'wave': '挥手', 'stride': '迈步', 'run': '奔跑', 'sit': '坐下', 'side-rest': '侧躺', 'prone': '趴着'}

def uri(p, w):
    """缩到 w 宽并转 WebP；动图原样内联。文件正在写入时返回 None。"""
    try:
        if p.suffix == '.gif':
            return 'data:image/gif;base64,' + base64.b64encode(p.read_bytes()).decode()
        im = Image.open(p); im.load()
        im = im.convert('RGBA'); im.thumbnail((w, w * 4)); b = io.BytesIO(); im.save(b, 'WEBP', quality=88)
        return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
    except Exception as e:
        print('跳过', p.name, e)

def label(p, names):
    k = re.sub(r'^([a-z]+\d*-)?\d+-', '', p.stem)
    return names.get(k, k)

def fig(p, name, w=640, cls=''):
    u = uri(p, w)
    return f'<figure class="{cls}"><button type="button" class="pic"><img src="{u}" alt="{html.escape(name)}"></button><figcaption>{html.escape(name)}</figcaption></figure>' if u else ''

def grid(items, cls='g5', **k):
    s = ''.join(fig(p, n, **k) for p, n in items)
    return f'<div class="grid {cls}">{s}</div>' if s else ''

def latest(folder, pat):
    """同一编号取最新一版，按编号排序。"""
    out = {}
    for p in sorted(folder.glob('*.png'), key=lambda p: p.stat().st_mtime):
        m = re.match(pat, p.stem)
        if m: out[m.group(1)] = p
    return [out[k] for k in sorted(out)]

secs = []
def sec(i, title, note, body):
    if body: secs.append((i, title, note, body))

viewer = R / 'web/dist/viewer.js'
if viewer.exists():
    sec('live', '可动的 3D 猹', '拖动旋转，滚轮或双指缩放，点一下猹会有反应。表情和动作都可以切换。', '<div id="cha"></div>')

LOOKS = [('vinyl', '软胶'), ('fur', '绒毛')]
def both(make):
    """两款各生成一份，由页面顶部的开关决定显示哪一份。"""
    parts = [(k, make(k)) for k, _ in LOOKS]
    return ''.join(f'<div data-set="{k}">{b}</div>' for k, b in parts if b)

name = lambda p: re.sub(r'^\d+-', '', p.stem)
sec('animated', '动图表情', '循环播放，240 像素成品。', both(lambda k: grid([(p, name(p)) for p in sorted((R / f'stickers/{k}/animated').glob('*.gif'))], 'g5')))
sec('static', '静态表情', '透明底，点图放大。', both(lambda k: grid([(p, name(p)) for p in sorted((R / f'stickers/{k}/static').glob('*.png'))], 'g5')))

VIEWS = [('front', '正面'), ('three', '3/4 前'), ('side', '侧面'), ('rear', '背面'), ('back', '3/4 后')]
def turn(k):
    d = R / f'renders/{k}'
    vs = [(n, uri(d / f'plates/view-{v}.png', 1100)) for v, n in VIEWS if (d / f'plates/view-{v}.png').exists()]
    vs = [(n, u) for n, u in vs if u]
    if not vs: return ''
    tabs = ''.join(f'<button type="button" aria-pressed="{"true" if i == 0 else "false"}" data-src="{u}">{n}</button>' for i, (n, u) in enumerate(vs))
    return f'<div class="turn"><button type="button" class="pic"><img src="{vs[0][1]}" alt="猹 3D 角色"></button><div class="tabs">{tabs}</div></div>'
sec('model', '渲染图', '高精度离线渲染，换角度看同一个模型。', both(turn))
sec('face', '表情', '20 个基础表情。', both(lambda k: grid([(p, label(p, CN)) for p in latest(R / f'renders/{k}/faces', r'expressions-(\d{2})')], 'g5', w=480)))
sec('pose', '姿势', '手脚和身体能做到的动作。', both(lambda k: grid([(p, label(p, POSE)) for p in latest(R / f'renders/{k}/poses', r'range-(\d{2})')], 'g5', w=480)))

nav = ''.join(f'<a href="#{i}">{t}</a>' for i, t, _, _ in secs)
main = ''.join(f'<section id="{i}"><h2>{t}</h2><p class="note">{n}</p>{b}</section>' for i, t, n, b in secs)
live_js = ('<script>' + viewer.read_text(encoding='utf-8').replace('</script', '<\\/script') + '</script>'
           '<script>window.chaView=mountCha(document.getElementById("cha"),{background:"#f4f4f2"})</script>') if viewer.exists() else ''
page = f'''<!DOCTYPE html>
<html lang="zh-CN" data-show="vinyl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>猹 3D 预览</title><style>
:root{{--ink:#141414;--sub:#5d5d58;--line:#e3e3df;--panel:#f4f4f2;--stage:#f4f4f2}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}
body{{margin:0;background:#fff;color:var(--ink);font:16px/1.6 "PingFang SC","Microsoft YaHei","Noto Sans SC",system-ui,sans-serif}}
header,main{{max-width:1320px;margin:0 auto;padding:0 32px}}header{{padding-top:48px}}
h1{{font-size:48px;line-height:1.15;margin:0}}header p{{margin:12px 0 0;color:var(--sub)}}
.bar{{position:sticky;top:0;z-index:2;background:#fff;border-bottom:1px solid var(--line);margin-top:28px}}
.bar>div{{max-width:1320px;margin:0 auto;padding:12px 32px;display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center}}
.bar a{{color:var(--ink);text-decoration:none}}.bar a:hover{{text-decoration:underline}}
[data-show=vinyl] [data-set=fur],[data-show=fur] [data-set=vinyl]{{display:none}}
.look{{margin-left:auto;display:flex;border:1px solid var(--line)}}.look button{{font:inherit;font-size:14px;padding:4px 14px;border:0;background:#fff;cursor:pointer}}.look button[aria-pressed=true]{{background:var(--ink);color:#fff}}
.bg{{display:flex;gap:8px;align-items:center;font-size:14px;color:var(--sub)}}
.bg button{{width:28px;height:28px;border:1px solid #b9b9b3;cursor:pointer;padding:0}}
.bg button[aria-pressed=true]{{outline:2px solid var(--ink);outline-offset:2px}}
section{{padding:48px 0 8px;scroll-margin-top:48px}}h2{{font-size:32px;line-height:1.2;margin:0}}
.note{{margin:6px 0 20px;color:var(--sub);font-size:14px}}
.grid{{display:grid;gap:16px}}.g2{{grid-template-columns:repeat(2,1fr)}}.g5{{grid-template-columns:repeat(5,1fr)}}.g6{{grid-template-columns:repeat(6,1fr)}}
figure{{margin:0;min-width:0}}figcaption{{font-size:14px;padding-top:6px}}
.pic{{display:block;width:100%;padding:0;border:0;background:var(--stage);cursor:zoom-in}}
.pic img{{display:block;width:100%;height:auto}}
.turn{{margin-bottom:16px}}.turn .pic img{{height:min(68vh,720px);object-fit:contain}}
.tabs{{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}}
.tabs button{{font:inherit;padding:6px 16px;border:1px solid var(--line);background:#fff;cursor:pointer}}
.tabs button[aria-pressed=true]{{background:var(--ink);color:#fff;border-color:var(--ink)}}
button:focus-visible,a:focus-visible{{outline:2px solid #2a6fdb;outline-offset:2px}}
dialog{{border:0;padding:0;max-width:96vw;max-height:96vh;background:var(--stage);cursor:zoom-out}}dialog::backdrop{{background:rgba(20,20,20,.72)}}
dialog img{{display:block;max-width:96vw;max-height:94vh;min-height:min(70vh,720px);object-fit:contain}}
footer{{height:64px}}
@media(max-width:860px){{header,main{{padding-left:16px;padding-right:16px}}.bar>div{{padding:10px 16px}}h1{{font-size:32px}}h2{{font-size:24px}}.g5,.g6{{grid-template-columns:repeat(2,1fr)}}.g2{{grid-template-columns:1fr}}.look{{margin-left:0}}}}
</style></head><body>
<header><h1>猹 3D 预览</h1><p>更新于 {time.strftime("%Y-%m-%d %H:%M")}。点任意图片可放大。</p></header>
<div class="bar"><div>{nav}<span class="look" role="group" aria-label="质感"><button type="button" data-k="vinyl" aria-pressed="true">软胶</button><button type="button" data-k="fur" aria-pressed="false">绒毛</button></span><span class="bg">底色
<button type="button" aria-label="浅灰" style="background:#f4f4f2" aria-pressed="true"></button><button type="button" aria-label="白色" style="background:#ffffff"></button><button type="button" aria-label="微信绿" style="background:#95ec69"></button><button type="button" aria-label="蓝灰" style="background:#9fb4c6"></button><button type="button" aria-label="深色" style="background:#1f1f1f"></button></span></div></div>
<main>{main}</main><footer></footer><dialog><img alt=""></dialog>
<script>
const one=(bs,b)=>bs.forEach(x=>x.setAttribute('aria-pressed',x===b));
const bg=[...document.querySelectorAll('.bg button')];bg.forEach(b=>b.onclick=()=>{{one(bg,b);document.documentElement.style.setProperty('--stage',b.style.backgroundColor);if(window.chaView)chaView.setBackground(b.style.backgroundColor)}});
document.querySelectorAll('.turn').forEach(t=>{{const tb=[...t.querySelectorAll('.tabs button')];tb.forEach(b=>b.onclick=()=>{{one(tb,b);t.querySelector('.pic img').src=b.dataset.src}})}});
const lk=[...document.querySelectorAll('.look button')];const show=k=>{{one(lk,lk.find(b=>b.dataset.k===k));document.documentElement.dataset.show=k}};lk.forEach(b=>b.onclick=()=>{{show(b.dataset.k);if(window.chaView)chaView.setLook(b.dataset.k)}});
// 3D 舞台上自带的质感按钮，点了也同步整页
const stage=document.getElementById('cha');if(stage)stage.addEventListener('click',e=>{{const b=e.target.closest('button[data-look]');if(b)show(b.dataset.look)}});
const d=document.querySelector('dialog'),di=d.querySelector('img');
document.querySelectorAll('.pic').forEach(b=>b.onclick=()=>{{const i=b.querySelector('img');di.src=i.src;di.alt=i.alt;d.showModal()}});d.onclick=()=>d.close();
</script>{live_js}</body></html>'''
(R / 'index.html').write_text(page, encoding='utf-8')
print('index.html', round(len(page) / 1e6, 1), 'MB;', '、'.join(t for _, t, _, _ in secs))
