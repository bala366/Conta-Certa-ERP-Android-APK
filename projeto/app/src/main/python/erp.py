from motor import *
from motor import _cents47 as cents, _amount47 as amount, _money47 as br, _new47, _balances47, _ledger47, _cont48_report
from estrutura import SQL
from contextlib import contextmanager

def now():return datetime.now().isoformat(timespec='seconds')
def today():return now()[:10]
def check(ok,msg):
    if not ok:raise ValueError(msg)
def allrows(c,q,args=()):return [dict(x) for x in c.execute(q,args)]
def one(c,q,args=()):
    r=c.execute(q,args).fetchone()
    check(r is not None,'Registro não encontrado.')
    return dict(r)
def scalar(c,q,args=()):return (c.execute(q,args).fetchone() or [None])[0]
def dbpath(root,key):
    check(re.fullmatch('[a-f0-9]{32}',key),'Selecione uma base.')
    f=root/(key+'.db')
    check(f.is_file(),'Base ausente.')
    return f

@contextmanager
def connect(f):
    with closing(sqlite3.connect(str(f))) as c:
        c.row_factory=sqlite3.Row
        c.execute('PRAGMA trusted_schema=OFF')
        with c:yield c

def activate(root,key):
    dbpath(root,key)
    tmp=root/'atual.tmp';tmp.write_text(key);tmp.replace(root/'atual')

def validate(c):
    check(not scalar(c,"SELECT count(*) FROM sqlite_master WHERE type IN ('trigger','view') OR upper(sql) LIKE 'CREATE VIRTUAL%'"),'Estrutura não reconhecida.')
    check(c.execute('PRAGMA integrity_check').fetchall()[0][0]=='ok','Falha na integridade da cópia.')
    for t,cols in dict(clientes='id,nome,documento,telefone,endereco',produtos='codigo,descricao,estoque,preco',titulos='valor_baixado,vencimento',fiado='id,cliente_id,tipo,data,valor',empresa_config='razao_social,cnpj',vendas='numero,total',plano_contas='codigo,natureza',lancamentos_integrados='origem,evento',fiado_auditoria_v047='acao',contab_class_v049='ref').items():
        c.execute('SELECT '+cols+' FROM '+t+' LIMIT 0')

def install(root,label,blank=False):
    key=uuid.uuid4().hex;tmp=root/'novo.tmp';tmp.unlink(missing_ok=True)
    original=root/'entrada'
    try:
        if blank:
            with connect(tmp) as c:
                c.executescript(SQL)
                c.execute('INSERT INTO empresa_config(id,razao_social) VALUES(1,?)',(label,))
                c.execute("INSERT INTO plano_contas(codigo,nome,natureza,grupo) VALUES('3.01.001','Vendas','Receita','Vendas')")
                c.execute("INSERT INTO centros_custo(codigo,descricao) VALUES('01','Geral')")
                c.execute("INSERT INTO bancos(nome) VALUES('Caixa geral')")
        elif zipfile.is_zipfile(original):
            with zipfile.ZipFile(original) as z:
                entries=[a for a in z.infolist() if a.filename.replace('\\','/').split('/')[-1]=='conta_certa.db']
                check(len(entries)==1 and entries[0].file_size<=1024**3,'Use o ZIP de dados exportado pelo Conta Certa, até 1 GB.')
                with z.open(entries[0]) as src,tmp.open('wb') as out:shutil.copyfileobj(src,out)
        else:shutil.copyfile(original,tmp)
        with tmp.open('rb') as f:check(f.read(16)==b'SQLite format 3\x00','Selecione um ZIP de dados ou backup .db do Conta Certa.')
        with connect(tmp) as c:
            validate(c)
            c.execute("CREATE TABLE IF NOT EXISTS documentos52(ref TEXT PRIMARY KEY,cid INTEGER,criado TEXT,base TEXT,pdf BLOB NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS venda_titulo52(vid INTEGER PRIMARY KEY,tid INTEGER NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS android_docs(id TEXT PRIMARY KEY,conteudo TEXT)")
            c.execute("CREATE TABLE IF NOT EXISTS android_operacoes(id TEXT PRIMARY KEY)")
            company=scalar(c,"SELECT coalesce(nullif(razao_social,''),fantasia) FROM empresa_config LIMIT 1")
            count=scalar(c,'select count(*) from clientes')
        tmp.replace(root/(key+'.db'))
        (root/(key+'.json')).write_text(json.dumps(dict(id=key,label=label or company or 'Base',empresa=company,data=now(),clientes=count)))
        activate(root,key)
    finally:
        tmp.unlink(missing_ok=True)
        if not blank:original.unlink(missing_ok=True)

def backup(root,f):
    out=root/'saida'
    with connect(f) as c:
        validate(c)
        with closing(sqlite3.connect(str(root/'backup.tmp'))) as b:
            c.backup(b);validate(b)
    try:
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:z.write(root/'backup.tmp','dados/conta_certa.db')
        with zipfile.ZipFile(out) as z:check(z.testzip() is None,'Erro no backup.')
    finally:(root/'backup.tmp').unlink(missing_ok=True)

def doc(c,cid,n,ref,due,detail,bal=None):
    check(n>0,'Valor inválido.')
    client=one(c,'SELECT nome,documento,telefone,endereco FROM clientes WHERE id=?',(cid,))
    emp=one(c,'SELECT * FROM empresa_config WHERE id=1')
    city=' / '.join(filter(None,[emp['cidade'],emp['uf']]))
    d=dict(ref=ref,cid=cid,n=n,value=br(n),words=ext52(n),date=date_to_br(today()),due=date_to_br(due),name=client['nome'],cpf=client['documento'],address=client['endereco'],phone=client['telefone'],company=emp['razao_social'] or emp['fantasia'],tax=emp['cnpj'],city=city,place=city,detail=detail,bal=bal)
    c.execute('INSERT INTO android_docs VALUES(?,?)',(ref,json.dumps(d)))
    return d

def movement(c,p):
    cid=int(p['cid']);dt=today();kind=p['kind'];detail=p.get('detail','').strip() or kind
    check(kind in ['Pagamento','Fiado','Prazo','Recebido'],'Tipo inválido.')
    due=date_to_db(p.get('due','')) if kind in ('Fiado','Prazo') else dt
    check(due>=dt,'Confira o vencimento.')
    items=[];total=0;order='A-'+uuid.uuid4().hex[:10].upper()
    if p.get('items'):
        check(kind!='Pagamento','Pagamento não contém itens.')
        for item in p['items']:
            prod=one(c,'SELECT * FROM produtos WHERE id=?',(int(item['id']),))
            q=Decimal(str(item['q']).replace(',','.'))
            check(0<q<=999999 and q==q.quantize(Decimal('.001')),'Quantidade inválida (até 3 casas).')
            price=amount(item['price']);v=int((q*price).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
            check(v>0,'Valor do item inválido.')
            check(c.execute('UPDATE produtos SET estoque=estoque-? WHERE id=? AND estoque>=?',(float(q),prod['id'],float(q))).rowcount==1,'Estoque insuficiente para '+prod['descricao'])
            items.append((prod,float(q),price/100,v/100));total+=v
    else:
        check(kind in ('Fiado','Pagamento'),'Inclua um produto.')
        total=amount(p['value'])
    check(total<10**14,'Total muito alto.')
    cli=one(c,'SELECT nome FROM clientes WHERE id=?',(cid,))['nome']
    if kind in ('Fiado','Pagamento'):
        if items:
            pid=c.execute("INSERT INTO fiado_pedidos(cliente_id,data,total,observacao) VALUES(?,?,?,?)",(cid,dt,total/100,detail)).lastrowid
            detail='Pedido fiado nº '+str(pid)
            for prod,q,price,v in items:
                c.execute("INSERT INTO fiado_itens(pedido_id,produto_id,quantidade,preco_unitario,desconto,total) VALUES(?,?,?,?,0,?)",(pid,prod['id'],q,price,v))
        else:check(not re.fullmatch(r'Pedido fiado nº\s*\d+',detail,re.I),'Descrição reservada.')
        for prod,q,price,v in items:stock(c,prod,q,'Fiado',str(pid),cli)
        mid=_new47(c,cid,dt,'Compra' if kind=='Fiado' else kind,detail,total)
        bal=_balances47(c)[cid]
        if kind=='Pagamento':
            rec=doc(c,cid,total,f'AR-{mid}',dt,detail,saldo52(bal))
            if bal>0:rec['remaining']=br(bal)
            return rec
        if bal<=0:return {'notice':'Venda registrada. Crédito do cliente cobriu a dívida.'}
        return doc(c,cid,min(total,bal),f'AF-{mid}',due,detail)
    acc=int(p['account']);cc=int(p['center']);paid=kind=='Recebido'
    bank=int(p['bank']) if paid else None
    one(c,"SELECT id FROM plano_contas WHERE id=? AND ativo=1 AND natureza='Receita' AND grupo!='Grupo'",(acc,))
    one(c,'SELECT id FROM centros_custo WHERE id=? AND ativo=1',(cc,))
    if paid:one(c,'SELECT id FROM bancos WHERE id=?',(bank,))
    val=total/100
    vid=c.execute('INSERT INTO vendas(numero,data,cliente_id,cliente_nome,plano_id,centro_custo_id,banco_id,condicao,vencimento,subtotal,desconto,total,observacao,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,0,?,?,?)',(order,dt,cid,cli,acc,cc,bank,'Recebido' if paid else 'Em aberto',due,val,val,detail,now())).lastrowid
    for prod,q,price,v in items:
        c.execute('INSERT INTO venda_itens(venda_id,produto_id,codigo,descricao,quantidade,preco,desconto,total) VALUES(?,?,?,?,?,?,0,?)',(vid,prod['id'],prod['codigo'],prod['descricao'],q,price,v))
        stock(c,prod,q,'Venda',order,cli)
    oid=vid
    if not paid:
        oid=c.execute("INSERT INTO titulos(tipo,pessoa,participante_id,documento,emissao,competencia,vencimento,valor,plano_id,observacao,lancar_financeiro,lancar_contabilidade,origem,centro_custo_id) VALUES('Receber',?,?,?,?,?,?,?,?,?,1,1,'venda',?)",(cli,cid,order,dt,dt,due,val,acc,detail,cc)).lastrowid
        c.execute('INSERT INTO venda_titulo52 VALUES(?,?)',(vid,oid))
    c.execute("INSERT INTO lancamentos_integrados(origem,origem_id,evento,data,competencia,natureza,participante_id,participante,plano_id,banco_id,valor,realizado,afeta_dre,contabil,historico,documento) VALUES(?,?,?,?,?,'Receita',?,?,?,?,?,?,1,1,?,?)",('venda' if paid else 'titulo',oid,'realizado' if paid else 'previsao',due,dt,cid,cli,acc,bank,val,int(paid),detail,order))
    return {'notice':'Venda recebida e estoque atualizado.'} if paid else doc(c,cid,total,f'AV-{vid}',due,order)

def stock(c,prod,q,source,number,cli):
    c.execute("INSERT INTO estoque_movimentos(produto_id,data,tipo,quantidade,custo_unitario,origem,documento,observacao) VALUES(?,?,'Saída',?,?,?,?,?)",(prod['id'],today(),-q,prod['custo'] or 0,source,number,cli))

def document(c,ref):
    d=json.loads(scalar(c,'SELECT conteudo FROM android_docs WHERE id=?',(ref,)))
    if ref.startswith('AV-'):
        t=one(c,'SELECT t.* FROM venda_titulo52 v JOIN titulos t ON v.tid=t.id WHERE v.vid=?',(int(ref[3:]),))
        check(t['status']=='Em aberto' and cents(t['valor'])-cents(t['valor_baixado'])==d['n'],'Título baixado ou alterado.')
    else:
        mid=int(ref[3:]);r=one(c,'SELECT * FROM fiado WHERE id=? AND cliente_id=?',(mid,d['cid']))
        check(not scalar(c,'SELECT count(*) FROM fiado_estornos_v047 WHERE original_id=?',(mid,)),'Pagamento estornado.')
        if d['bal'] is None:
            check(scalar(c,'SELECT max(id) FROM fiado WHERE cliente_id=?',(d['cid'],))==mid and _balances47(c)[d['cid']]>=d['n'],'Há movimentos posteriores. Confira o saldo.')
    return d

def savepdf(c,root,p):
    ref=p['ref']
    blob=scalar(c,'SELECT pdf FROM documentos52 WHERE ref=?',(ref,))
    if blob is None:
        d=document(c,ref)
        for key in ['name','cpf','address','phone','company','tax','city','place']:
            d[key]=' '.join((p.get(key) or '').split())
        check(all(d[k] for k in ('name','company','city','place')),'Preencha cliente, credor e os dois locais.')
        d['date']=date_to_br(today())
        if d['bal'] is None:check(date_to_db(d['due'])>=today(),'Vencimento passado.')
        from papel import render
        blob=render(d)
        c.execute('INSERT INTO documentos52 VALUES(?,?,?,?,?)',(ref,d['cid'],now(),'Android V053',blob))
    (root/'saida').write_bytes(blob)

LISTS={
'clientes':"SELECT id,nome,documento,telefone,codigo_externo,endereco FROM clientes ORDER BY nome",
'produtos':"SELECT id,descricao,codigo,ncm,estoque,preco,custo,unidade FROM produtos ORDER BY descricao",
'vendas':"SELECT id,cliente_nome,numero,data,condicao,total FROM vendas ORDER BY id DESC",
'Pagar':"SELECT id,pessoa,documento,vencimento,valor,valor_baixado,status FROM titulos WHERE tipo='Pagar' ORDER BY vencimento DESC",
'Receber':"SELECT id,pessoa,documento,vencimento,valor,valor_baixado,status FROM titulos WHERE tipo='Receber' ORDER BY vencimento DESC",
'bancos':"SELECT id,nome,agencia,conta,saldo FROM bancos",
'fornecedores':"SELECT id,nome,documento,telefone FROM fornecedores ORDER BY nome",
'boletos':"SELECT id,cliente,codigo,vencimento,total,situacao FROM boletos ORDER BY id DESC",
'plano':"SELECT id,nome,codigo,natureza,grupo FROM plano_contas ORDER BY codigo",
'centros':"SELECT id,descricao,codigo FROM centros_custo",
'cheques':"SELECT id,cliente,valor_cheque valor,vencimento,juros,total FROM cheques_calculos ORDER BY id DESC",
'pdf':"""SELECT d.ref,cl.nome,d.criado,'PDF' estado FROM documentos52 d LEFT JOIN clientes cl ON cl.id=d.cid
 UNION ALL SELECT a.id,'Documento Android',NULL,'Preparar' FROM android_docs a WHERE NOT EXISTS(SELECT 1 FROM documentos52 d WHERE d.ref=a.id) ORDER BY 3 DESC"""}

def action(root,p):
    op=p['op']
    if op=='import':install(root,p.get('label','').strip())
    if op=='blank':
        check(p['label'].strip(),'Informe a razão social.')
        install(root,p['label'].strip(),True)
    if op=='use':activate(root,p['id'])
    key=(root/'atual').read_text() if (root/'atual').exists() else ''
    if op in ['bases','use','import','blank']:
        return dict(key=key,bases=[json.loads(f.read_text()) for f in sorted(root.glob('*.json'),key=lambda f:f.stat().st_mtime,reverse=True)])
    f=dbpath(root,key)
    check(p.get('key')==key,'A base mudou. Volte ao início.')
    if op=='backup':backup(root,f);return True
    with connect(f) as c:
        if op=='home':
            bal=_balances47(c)
            return dict(clientes=scalar(c,'SELECT count(*) FROM clientes'),produtos=scalar(c,'SELECT count(*) FROM produtos'),fiado=sum(max(0,x) for x in bal.values())/100,devedores=sum(x>0 for x in bal.values()),titulos={r[0]:r[1] for r in c.execute("SELECT tipo,sum(max(0,valor-coalesce(valor_baixado,0))) FROM titulos WHERE status='Em aberto' GROUP BY tipo")},recent=allrows(c,"SELECT cliente_nome,numero,data,total FROM vendas ORDER BY id DESC LIMIT 5"))
        if op=='list':
            k=p['type'];rows=allrows(c,LISTS[k])
            if k=='clientes':
                bal=_balances47(c)
                for r in rows:r['saldo']=bal.get(r['id'],0)/100
            return rows
        if op=='ledger':
            cid=int(p['cid']);rows=_ledger47(c,cid)[4]
            return dict(client=one(c,LISTS['clientes'].split(' ORDER BY')[0]+' WHERE id=?',(cid,)),rows=[dict(id=r['id'],data=r['data'],descricao=r['descricao'],tipo=r['tipo'],valor=v/100,saldo=b/100) for r,v,b in reversed(rows)])
        if op=='sale':return allrows(c,'SELECT descricao,quantidade,preco,desconto,total FROM venda_itens WHERE venda_id=?',(p['id'],))
        if op=='options':
            return dict(account=allrows(c,"SELECT id,codigo||' · '||nome nome FROM plano_contas WHERE ativo=1 AND natureza='Receita' AND grupo!='Grupo' ORDER BY codigo"),center=allrows(c,'SELECT id,descricao nome FROM centros_custo WHERE ativo=1'),bank=allrows(c,'SELECT id,nome FROM bancos'))
        if op=='report':
            check(p['kind'] in ['diario','razao','balancete','dre','pendencias'],'Relatório desconhecido.')
            return _cont48_report(c,p['kind'],p['start'],p['end'])[:3]
        if op=='doc':return document(c,p['ref'])
        c.execute('BEGIN IMMEDIATE')
        if op=='pdf':savepdf(c,root,p);return True
        if op=='rest':
            mid=int(p['mid']);ref=f'AS-{mid}'
            if scalar(c,'SELECT id FROM android_docs WHERE id=?',(ref,)):return document(c,ref)
            d=document(c,f'AR-{mid}');cid=d['cid'];due=date_to_db(p['due'])
            check(due>=today() and scalar(c,'SELECT max(id) FROM fiado WHERE cliente_id=?',(cid,))==mid,'Confira o vencimento e a última baixa.')
            return doc(c,cid,_balances47(c)[cid],ref,due,'Saldo após baixa '+str(mid))
        check(re.fullmatch('[a-zA-Z0-9-]{8,80}',p['token']),'Operação inválida.')
        check(c.execute('INSERT OR IGNORE INTO android_operacoes VALUES(?)',(p['token'],)).rowcount,'Operação já gravada. Confira o histórico.')
        if op=='move':return movement(c,p)
        if op=='client':
            check(p['nome'].strip(),'Informe o nome.')
            return c.execute("INSERT INTO clientes(nome,documento,telefone,endereco,situacao) VALUES(?,?,?,?,'Ativo')",tuple(p[k].strip() for k in ('nome','documento','telefone','endereco'))).lastrowid
        if op=='product':
            check(p['descricao'].strip(),'Informe a descrição.')
            q=Decimal(p['estoque'].replace(',','.'));check(0<=q<10**9,'Quantidade inválida.')
            return c.execute('INSERT INTO produtos(codigo,descricao,preco,estoque,custo,unidade) VALUES(?,?,?,?,0,?)',(p['codigo'],p['descricao'],amount(p['preco'])/100,float(q),'UN')).lastrowid
        raise ValueError('Operação inválida.')

def call(folder,req):
    try:return json.dumps({'data':action(Path(folder),json.loads(req))},ensure_ascii=True,allow_nan=False)
    except Exception as e:return json.dumps({'error':str(e) or 'Confira o arquivo e os campos.'})
