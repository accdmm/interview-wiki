import os, json, re, html

ROOT = os.path.dirname(os.path.abspath(__file__))
WIKI = os.path.join(ROOT, "wiki")

pages = []
def add_dir(dirpath, prefix):
    for name in sorted(os.listdir(dirpath)):
        if not name.endswith(".md"):
            continue
        path = os.path.join(dirpath, name)
        md = open(path, encoding="utf-8").read()
        m = re.search(r"^#\s+(.+)$", md, re.M)
        title = m.group(1).strip() if m else name[:-3]
        pid = (prefix + "/" if prefix else "") + name[:-3]
        pages.append({"id": pid, "title": title, "md": md})

add_dir(WIKI, "")
add_dir(os.path.join(ROOT, "CVTE"), "CVTE")

data = json.dumps(pages, ensure_ascii=False).replace("</", "<\\/")

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>面试知识库 · 速办智库 AI 应用开发</title>
<style>
  :root{--bg:#f7f8fa;--card:#fff;--text:#1f2329;--muted:#646a73;--line:#e4e7ec;--accent:#2e6be6;--code:#f2f4f7;}
  *{box-sizing:border-box}
  html,body{margin:0;height:100%}
  body{font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif;color:var(--text);background:var(--bg);display:flex}
  #side{width:290px;min-width:290px;height:100vh;overflow:auto;background:var(--card);border-right:1px solid var(--line);padding:18px 14px}
  #side h1{font-size:15px;margin:0 0 4px 4px}
  #side .sub{font-size:12px;color:var(--muted);margin:0 0 14px 4px}
  #search{width:100%;padding:8px 10px;border:1px solid var(--line);border-radius:8px;outline:none;font-size:13px;margin-bottom:10px}
  #search:focus{border-color:var(--accent)}
  .nav a{display:block;padding:8px 10px;border-radius:8px;color:var(--text);text-decoration:none;font-size:13.5px;margin-bottom:2px}
  .nav a:hover{background:#f0f4ff}
  .nav a.active{background:#e8efff;color:var(--accent);font-weight:600}
  .nav .none{color:var(--muted);font-size:12px;padding:8px 10px}
  #main{flex:1;height:100vh;overflow:auto;padding:28px 36px 60px}
  #content{max-width:900px;margin:0 auto;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:28px 34px 40px}
  #content h1{font-size:24px;margin:0 0 16px;padding-bottom:10px;border-bottom:1px solid var(--line)}
  #content h2{font-size:18px;margin:26px 0 10px}
  #content h3{font-size:15.5px;margin:20px 0 8px}
  #content p,#content li{font-size:14px;line-height:1.75}
  #content ul,#content ol{padding-left:22px}
  #content li{margin:4px 0}
  #content code{background:var(--code);padding:1px 5px;border-radius:4px;font-size:12.5px;font-family:Consolas,monospace}
  #content pre{background:#0f172a;color:#e2e8f0;padding:14px 16px;border-radius:8px;overflow:auto}
  #content pre code{background:transparent;color:inherit;padding:0}
  #content table{border-collapse:collapse;width:100%;margin:12px 0;font-size:13px}
  #content th:first-child,#content td:first-child{min-width:5.5em}
  #content th,#content td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
  #content th{background:#f5f7fb}
  #content blockquote{margin:10px 0;padding:6px 14px;border-left:3px solid var(--accent);background:#f5f8ff;color:#364152}
  #content a.wikilink{color:var(--accent);text-decoration:none;border-bottom:1px dashed var(--accent)}
  #content hr{border:none;border-top:1px solid var(--line);margin:20px 0}
  .top{display:flex;justify-content:space-between;align-items:center;max-width:900px;margin:0 auto 12px;color:var(--muted);font-size:12px}
  @media (max-width:820px){#side{display:none}#main{padding:18px}}
</style>
</head>
<body>
<aside id="side">
  <h1>面试知识库</h1>
  <div class="sub">速办智库 · AI 应用开发</div>
  <input id="search" placeholder="搜索题目 / 关键词，如 SSE、缓存、超时">
  <div class="nav" id="nav"></div>
</aside>
<main id="main">
  <div class="top"><span id="crumb"></span><span>← → 键盘方向键切换页面</span></div>
  <div id="content"></div>
</main>
<script>
const PAGES = __DATA__;
const byId = {};
PAGES.forEach(p => byId[p.id] = p);
let current = null;

function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}

function inline(s){
  s = esc(s);
  s = s.replace(/`([^`]+)`/g, (m,c)=>('<code>'+c+'</code>'));
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/\[([^\]]+)\]\(([^)]+\.md)\)/g, (m,t,tgt)=>{
    const id = decodeURIComponent(tgt).replace(/\.md$/,'');
    return '<a class="wikilink" href="#" data-page="'+id+'">'+t+'</a>';
  });
  s = s.replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  return s;
}

function renderMarkdown(md){
  const lines = md.replace(/\r\n/g,'\n').split('\n');
  const out = [];
  let i = 0;
  while(i < lines.length){
    const line = lines[i];
    if(/^```/.test(line)){
      const buf=[]; i++;
      while(i<lines.length && !/^```/.test(lines[i])){buf.push(lines[i]); i++;}
      i++;
      out.push('<pre><code>'+esc(buf.join('\n'))+'</code></pre>');
      continue;
    }
    if(/^\s*$/.test(line)){ i++; continue; }
    const h = line.match(/^(#{1,6})\s+(.*)$/);
    if(h){ const lv=Math.min(h[1].length,4); out.push('<h'+lv+'>'+inline(h[2])+'</h'+lv+'>'); i++; continue; }
    if(/^\|/.test(line) && i+1<lines.length && /^\s*\|?\s*:?-{3,}/.test(lines[i+1])){
      const rows=[];
      const split = l => l.trim().replace(/^\|/,'').replace(/\|$/,'').split('|').map(c=>c.trim());
      rows.push(split(line)); i+=2;
      while(i<lines.length && /^\|/.test(lines[i])){ rows.push(split(lines[i])); i++; }
      let t='<table><thead><tr>';
      rows[0].forEach(c=>t+='<th>'+inline(c)+'</th>');
      t+='</tr></thead><tbody>';
      for(let r=1;r<rows.length;r++){
        t+='<tr>'; rows[r].forEach(c=>t+='<td>'+inline(c)+'</td>'); t+='</tr>';
      }
      t+='</tbody></table>';
      out.push(t); continue;
    }
    if(/^\s*[-*]\s+/.test(line)){
      const buf=[];
      while(i<lines.length && /^\s*[-*]\s+/.test(lines[i])){ buf.push(lines[i].replace(/^\s*[-*]\s+/,'')); i++; }
      out.push('<ul>'+buf.map(x=>'<li>'+inline(x)+'</li>').join('')+'</ul>');
      continue;
    }
    if(/^\s*\d+\.\s+/.test(line)){
      const buf=[];
      while(i<lines.length && /^\s*\d+\.\s+/.test(lines[i])){ buf.push(lines[i].replace(/^\s*\d+\.\s+/,'')); i++; }
      out.push('<ol>'+buf.map(x=>'<li>'+inline(x)+'</li>').join('')+'</ol>');
      continue;
    }
    if(/^>\s?/.test(line)){
      const buf=[];
      while(i<lines.length && /^>\s?/.test(lines[i])){ buf.push(lines[i].replace(/^>\s?/,'')); i++; }
      out.push('<blockquote>'+buf.map(x=>inline(x)).join('<br>')+'</blockquote>');
      continue;
    }
    if(/^---+\s*$/.test(line)){ out.push('<hr>'); i++; continue; }
    const buf=[];
    while(i<lines.length && !/^\s*$/.test(lines[i]) && !/^(#{1,6})\s+|^```|^\s*[-*]\s+|^\s*\d+\.\s+|^>|^\||^---+\s*$/.test(lines[i])){
      buf.push(lines[i]); i++;
    }
    if(buf.length) out.push('<p>'+buf.map(x=>inline(x)).join('<br>')+'</p>');
    else { out.push('<p>'+inline(lines[i])+'</p>'); i++; }
  }
  return out.join('\n');
}

function navList(filter){
  const nav = document.getElementById('nav');
  const q = (filter||'').trim().toLowerCase();
  nav.innerHTML = '';
  let count = 0;
  PAGES.forEach(p=>{
    const hay = (p.title+' '+p.md).toLowerCase();
    if(q && !hay.includes(q)) return;
    const a = document.createElement('a');
    a.textContent = p.title;
    a.href = '#';
    if(p.id === current) a.className = 'active';
    a.onclick = (e)=>{e.preventDefault(); openPage(p.id);};
    nav.appendChild(a); count++;
  });
  if(!count){ nav.innerHTML = '<div class="none">没有匹配的页面</div>'; }
}

function openPage(id, push){
  if(!byId[id]) return;
  current = id;
  const p = byId[id];
  document.getElementById('content').innerHTML = renderMarkdown(p.md);
  document.getElementById('crumb').textContent = 'wiki / ' + p.id + '.md';
  document.getElementById('content').querySelectorAll('a.wikilink').forEach(a=>{
    a.onclick = (e)=>{e.preventDefault(); openPage(a.dataset.page);};
  });
  document.getElementById('main').scrollTop = 0;
  if(push !== false) history.replaceState(null,'','#'+encodeURIComponent(id));
  navList(document.getElementById('search').value);
}

document.getElementById('search').addEventListener('input', (e)=>navList(e.target.value));
document.addEventListener('keydown', (e)=>{
  if(document.activeElement === document.getElementById('search')) return;
  const order = PAGES.map(p=>p.id);
  const idx = order.indexOf(current);
  if(e.key==='ArrowRight' && idx < order.length-1) openPage(order[idx+1]);
  if(e.key==='ArrowLeft' && idx > 0) openPage(order[idx-1]);
});

const start = decodeURIComponent((location.hash||'').replace(/^#/,'')) || (PAGES[0] && PAGES[0].id);
openPage(byId[start] ? start : (PAGES[0]&&PAGES[0].id), false);
</script>
</body>
</html>
"""

out_path = os.path.join(ROOT, "interview-wiki.html")
open(out_path, "w", encoding="utf-8").write(HTML.replace("__DATA__", data))
print("written", out_path, "pages", len(pages))
