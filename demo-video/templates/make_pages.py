import json, re
lines = json.load(open('lines.json'))
ACCENT = {"s1":"留下来了吗","s2":"公司补贴","s3":"透明代理","s4":"零改变","s5":"完整记录",
          "s7":"一键新建会话","s8":"随时切换","s9":"自动热切换","s10":"全量、原始","s11":"数据自动成为资产"}
MAX = 22
caps, pages = [], {}
for ln in lines:
    sid, text = ln['id'], ln['text']
    # split on punctuation, keep delimiters
    parts = re.split(r'(?<=[，。；：？！—、])', text.replace('——','——'))
    parts = [p for p in parts if p.strip()]
    pgs, cur = [], ''
    for p in parts:
        if cur and len(cur) + len(p) > MAX: pgs.append(cur); cur = p
        else: cur += p
    if cur: pgs.append(cur)
    plist = []
    for i, pg in enumerate(pgs):
        pid = f"{sid}_p{i}"
        acc = ACCENT.get(sid)
        caps.append({"id": pid, "text": pg.strip('，；、'), "accent": acc if acc and acc in pg else None})
        plist.append({"pid": pid, "chars": len(pg)})
    total = sum(p['chars'] for p in plist)
    for p in plist: p['frac'] = p['chars'] / total
    pages[sid] = plist
json.dump(caps, open('caps.json','w'), ensure_ascii=False, indent=1)
json.dump(pages, open('pages.json','w'), ensure_ascii=False, indent=1)
print(f"{len(caps)} caption pages for {len(pages)} scenes")
for sid, pl in pages.items(): print(sid, [p['pid'] for p in pl])
