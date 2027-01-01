from html import escape
from datetime import datetime, timezone

CSS = """
*{box-sizing:border-box}body{background:#f5f6ef;color:#152f2c;font:16px/1.5 system-ui;margin:0 auto;padding:5vw;max-width:1180px}
header,nav,article{display:flex;align-items:center;gap:18px;flex-wrap:wrap}
header{justify-content:space-between;border-bottom:1px solid #b4c6be;padding-bottom:18px}
h1{font-size:clamp(35px,5vw,68px);letter-spacing:-.05em;line-height:1.04;margin-bottom:12px}
p,time{color:#455b54}nav{margin:32px 0 16px;gap:8px}button{background:white;border:1px solid #c4d2c8;border-radius:6px;padding:12px;cursor:pointer;color:inherit;font-weight:bold}
button[aria-pressed=true]{background:#153e37;color:white}
article{background:white;border-bottom:1px solid #dde4dd;padding:20px;display:grid;grid-template-columns:110px 1fr 1.4fr;overflow-wrap:anywhere}
strong{font-size:13px;text-transform:uppercase;letter-spacing:.06em}.error{color:#ad3020}.review{color:#805600}.unknown{color:#555c88}
[hidden]{display:none}code{font:15px/1.5 Consolas,monospace}
@media(max-width:680px){article{grid-template-columns:1fr;gap:6px}}
@media print{nav{display:none}article{break-inside:avoid}}
"""


def report(rows, summary):
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%d · %H:%M UTC')
    content = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SEO Diff Agent | {escape(summary)}</title><style>{CSS}</style>
<header><b>SEO Diff Agent / 1.0</b><time>{stamp}</time></header>
<h1>{escape(summary)}</h1><p>Review signals in the original HTML. Unknown means the check was incomplete.</p><nav>"""
    for key in ('all', 'error', 'review', 'unknown'):
        count = sum(key == 'all' or key == r['severity'] for r in rows)
        content += f'<button data-key="{key}" aria-pressed="{str(key == "all").lower()}">{key.upper()} · {count}</button>'
    content += '</nav><main>'
    for row in rows:
        kind = escape(row['severity'])
        content += (f'<article class="{kind}"><strong>{kind}</strong>'
                    f'<code>{escape(row["path"])}</code><span>{escape(row["issue"])}</span></article>')
    return content + """</main><p id="empty">No findings in this selection.</p>
<script>
const buttons=document.querySelectorAll('button'), items=document.querySelectorAll('article');
for(const b of buttons)b.onclick=()=>{
 for(const a of buttons)a.setAttribute('aria-pressed',String(a===b));
 for(const item of items)item.hidden=b.dataset.key!=='all'&&!item.classList.contains(b.dataset.key);
 document.querySelector('#empty').hidden=!!document.querySelector('article:not([hidden])');
};
buttons[0].click();
</script></html>"""
