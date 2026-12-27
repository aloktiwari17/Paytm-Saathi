"""Write static frontend route documentation without starting FastAPI."""
import ast,json
from pathlib import Path

root=Path(__file__).resolve().parent
dest=root.parent/'docs'
dest.mkdir(exist_ok=True)
routes=[]
for mod in ['main','auth','push','evidence','claim_routes','harness','speech_routes','tickets','loans','workflows','context_tools','decisions','coaching',
            *['ai/routes/'+n for n in ('intent','speech','insurance','loan','fraud','twin')]]:
    source=root/'app'/(mod+'.py')
    try:doc=ast.parse(source.read_text('utf-8-sig'))
    except UnicodeDecodeError: raise RuntimeError(source)
    prefix='/api/v1'+('/ai' if mod.startswith('ai/') else '/tickets' if mod=='tickets' else '')
    if mod == 'push':
        prefix += '/me/push'
    elif mod == 'evidence':
        prefix += '/claims/{claim_id}/files'
    for f in ast.walk(doc):
        if not isinstance(f,ast.FunctionDef | ast.AsyncFunctionDef):continue
        for dec in f.decorator_list:
            if not isinstance(dec,ast.Call) or not isinstance(dec.func,ast.Attribute):continue
            method=dec.func.attr.upper()
            if method not in ('GET','POST','PATCH','PUT','DELETE'):continue
            path=dec.args[0]
            url=prefix+(path.value if isinstance(path,ast.Constant) else path.values[-1].value)
            if mod == "main" and isinstance(path, ast.Constant):
                url = path.value
            kw={k.arg:ast.unparse(k.value) for k in dec.keywords}
            fields={}
            args=f.args.args
            defaults=[None]*(len(args)-len(f.args.defaults))+f.args.defaults
            for a,default in zip(args,defaults):
                typ=ast.unparse(a.annotation) if a.annotation else ''
                if typ in ('Owner','Request','Response','Session') or a.arg in ('token','db','cfg'):continue
                fields[a.arg]=typ+(' = '+ast.unparse(default) if default else '')
            auth='demo bearer'
            if mod=='main' or url.endswith('/auth/demo'):auth='public'
            if mod=='auth' and f.name=='renew':auth='renew bearer'
            if mod.startswith('ai/'):auth='utility'
            if mod=='ai/routes/speech':auth='live bearer + consent'
            if mod=='ai/routes/insurance' and 'intake' in url:auth='bearer if persisted'
            if mod=='speech_routes' and method=='POST':auth='bearer + live consent'
            routes.append(dict(method=method,path=url,auth=auth,handler=f.name,parameters=fields,
                response=kw.get('response_model',ast.unparse(f.returns) if f.returns else 'JSON'),
                source='backend/app/'+mod+'.py#L'+str(f.lineno)))
routes.sort(key=lambda r:(r['path'],r['method']))
(dest/'frontend_routes.json').write_text(json.dumps(routes,indent=2,ensure_ascii=False),encoding='utf8')
lines=['# Saathi HTTP routes','', 'Generated from route declarations. [Screen flows and payloads](Frontend_API.md). Parameters use Python schema names. Click a handler for its implementation.','','|Method|Path|Auth|Inputs|Response|Handler|','|---|---|---|---|---|---|']
for r in routes:
    inputs=', '.join(k+': '+v for k,v in r['parameters'].items()).replace('|','&#124;')
    lines.append("|{method}|`{path}`|{auth}|{inputs}|{response}|[{handler}](../{source})|".format(**r,inputs=inputs or '—'))
(dest/'Frontend_Routes.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
