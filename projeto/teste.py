from pathlib import Path
import tempfile,sys,shutil,sqlite3,zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent/'app/src/main/python'))
import erp
with tempfile.TemporaryDirectory() as folder:
 r=Path(folder);key='';n=0
 def run(op,**kw):
    global n
    n+=1
    return erp.action(r,dict(op=op,key=key,token='teste-numero-'+str(n),**kw))
 key=run('blank',label='Comercial Teste')['key']
 cid=run('client',nome='José',telefone='',documento='',endereco='')
 pid=run('product',codigo='A1',descricao='Farinha',preco='125,50',estoque='10')
 items=[dict(id=pid,q='2',price='125,50')]
 for k in ['Fiado','Prazo','Recebido']:
    d=run('move',kind=k,cid=cid,items=items,account=1,bank=1,center=1,due='2099-10-10')
    if k!='Recebido':
        d.update(city='Inhumas / GO',place='Inhumas / GO')
        run('pdf',**d);assert (r/'saida').read_bytes().startswith(b'%PDF-')
 assert run('home')['fiado']==251 and run('home')['titulos']['Receber']==251
 assert run('list',type='produtos')[0]['estoque']==4
 try:run('move',kind='Fiado',cid=cid,items=items*3,due='2099-10-10')
 except ValueError:pass
 else:raise AssertionError
 assert run('list',type='produtos')[0]['estoque']==4
 pay=run('move',kind='Pagamento',cid=cid,value='100')
 assert run('home')['fiado']==151
 pay.update(city='Inhumas',place='Inhumas');run('pdf',**pay)
 assert run('rest',mid=2,due='2099-10-10')['n']==15100
 for k in erp.LISTS:run('list',type=k)
 for k in ['diario','razao','balancete','dre','pendencias']:run('report',kind=k,start='2000-01-01',end='2099-12-31')
 run('backup');shutil.copy(r/'saida',r/'entrada')
 k2=run('import',label='Cópia')['key'];assert k2!=key
 key=k2;assert run('home')['fiado']==151
 run('move',kind='Pagamento',cid=cid,value='151')
 assert run('home')['fiado']==0
 key=run('use',id=next(x['id'] for x in run('bases')['bases'] if x['id']!=k2))['key']
 assert run('home')['fiado']==151
 (r/'entrada').write_bytes(b'invalid')
 try:run('import')
 except ValueError:pass
 else:raise AssertionError
 assert run('home')['fiado']==151
 print('OK: vendas, estoque, fiado, baixa, PDF, relatórios, backup, bases separadas, arquivo inválido')
