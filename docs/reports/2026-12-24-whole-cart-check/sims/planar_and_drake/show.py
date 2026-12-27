import sys,json
for l in open(sys.argv[1]):
    try: d=json.loads(l)
    except Exception: print(l[:200]); continue
    print(d['item'][:50],d['level'],'%.3g'%d['value'],'any %.2f'%d['any'],{k:round(v,2) for k,v in d.items() if k not in('item','level','value','any') and v>0.03})
