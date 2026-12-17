import sqlite3, json, os, hashlib, re, zipfile, uuid, shutil, unicodedata
import json as _json47
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from contextlib import closing

def date_to_db(s):
    """Aceita DD/MM/AAAA (tela) ou AAAA-MM-DD (legado) e devolve AAAA-MM-DD para o banco."""
    s=str(s or '').strip()
    if not s:return ''
    for fmt in ('%d/%m/%Y','%Y-%m-%d'):
        try:return datetime.strptime(s,fmt).strftime('%Y-%m-%d')
        except ValueError:pass
    raise ValueError('Data inválida. Use DD/MM/AAAA.')

def date_to_br(s):
    """Converte datas do banco/legado para DD/MM/AAAA na tela e nos relatórios."""
    s=str(s or '').strip()
    if not s:return ''
    for fmt in ('%Y-%m-%d','%d/%m/%Y'):
        try:return datetime.strptime(s,fmt).strftime('%d/%m/%Y')
        except ValueError:pass
    m=re.match(r'^(\d{4})-(\d{2})-(\d{2})([ T].*)$',s)
    if m:return f"{m.group(3)}/{m.group(2)}/{m.group(1)}{m.group(4)}"
    return s

def money(v):
    try:return ('R$ {:,.2f}'.format(float(v))).replace(',','X').replace('.',',').replace('X','.')
    except:return 'R$ 0,00'

def _money47(n):return money(n/100)

def _cents47(v):
    return int((Decimal(str(v or 0))*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))

def _amount47(text):
    s=str(text).strip().replace('R$','').replace(' ','')
    if ',' in s:s=s.replace('.','').replace(',','.')
    d=Decimal(s)
    if not d.is_finite() or d<=0 or d>Decimal('999999999.99'):raise ValueError('Informe um valor positivo válido.')
    n=_cents47(d)
    if n<=0:raise ValueError('Valor mínimo: R$ 0,01.')
    return n

def _sign47(t):return 1 if t in ('Compra','Venda','Saldo anterior','Ajuste a débito','Estorno de pagamento','Estorno de crédito') else -1

def _kind47(t):return 'Venda' if t=='Compra' else t

def _ledger47(c,cid,ini='',fim=''):
    rows=c.execute('SELECT * FROM fiado WHERE cliente_id=?',(cid,)).fetchall()
    rows=sorted(rows,key=lambda r:(date_to_db(r['data']),r['id']))
    opening=0;plus=minus=0;out=[];sales=payments=0
    for r in rows:
        dt=date_to_db(r['data']);v=_cents47(r['valor'])*_sign47(r['tipo'])
        if ini and dt<ini:opening+=v;continue
        if fim and dt>fim:continue
        plus+=max(v,0);minus+=max(-v,0)
        if r['tipo'] in ('Compra','Venda'):sales+=v
        if r['tipo']=='Pagamento':payments-=v
        out.append((r,v,opening+plus-minus))
    return opening,plus,minus,opening+plus-minus,out,sales,payments

def _balances47(c):
    balances={}
    for r in c.execute('SELECT cliente_id,tipo,valor FROM fiado'):
        cid=r[0];balances[cid]=balances.get(cid,0)+_sign47(r[1])*_cents47(r[2])
    return balances

def _audit47(c,cid,mid,action,old=None,new=None):
    c.execute('INSERT INTO fiado_auditoria_v047(movimento_id,cliente_id,acao,data_hora,anterior,novo) VALUES(?,?,?,?,?,?)',(mid,cid,action,datetime.now().isoformat(timespec='seconds'),_json47.dumps(dict(old),ensure_ascii=False) if old is not None else None,_json47.dumps(dict(new),ensure_ascii=False) if new is not None else None))

def _row47(c,mid):
    r=c.execute('SELECT * FROM fiado WHERE id=?',(mid,)).fetchone()
    if not r:raise ValueError('Movimento não encontrado.')
    return r

def _integrate47(c,r,old=None):
    # Saldo inicial/ajustes/créditos não são novas receitas. Pagamento realiza caixa, sem nova DRE.
    typ=r['tipo'];mid=r['id'];cid=r['cliente_id'];dt=r['data'];value=r['valor']
    if old is not None and old['banco_id'] is not None:raise ValueError('Movimento com banco vinculado: use a rotina financeira original para corrigir.')
    c.execute("DELETE FROM lancamentos_integrados WHERE origem='fiado' AND origem_id=?",(mid,))
    if typ not in ('Compra','Venda','Pagamento'):return
    cl=c.execute('SELECT nome FROM clientes WHERE id=?',(cid,)).fetchone()
    acc=c.execute("SELECT id FROM plano_contas WHERE ativo=1 AND natureza='Receita' AND classificacao='Resultado' AND grupo!='Grupo' AND codigo='3.01.001' LIMIT 1").fetchone()
    account=old['plano_id'] if old is not None else (acc[0] if acc else None)
    c.execute('''INSERT INTO lancamentos_integrados(origem,origem_id,evento,data,competencia,natureza,participante_id,participante,plano_id,banco_id,valor,realizado,afeta_dre,contabil,historico,documento) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',('fiado',mid,'movimento',dt,dt,'Receita',cid,cl[0],account,None,value,int(typ=='Pagamento'),int(typ!='Pagamento'),1,r['descricao'],typ))

def _new47(c,cid,dt,typ,desc,n,integrate=True):
    dt=date_to_db(dt)
    if not dt or n<=0:raise ValueError('Informe data e valor positivo.')
    if not c.execute('SELECT 1 FROM clientes WHERE id=?',(cid,)).fetchone():raise ValueError('Cliente não encontrado.')
    if typ=='Saldo anterior' and c.execute('SELECT 1 FROM fiado WHERE cliente_id=? AND tipo=?',(cid,typ)).fetchone():raise ValueError('Já existe saldo anterior cadastrado. Edite o movimento existente.')
    mid=c.execute('INSERT INTO fiado(cliente_id,data,tipo,descricao,valor) VALUES(?,?,?,?,?)',(cid,dt,typ,desc,n/100)).lastrowid
    r=_row47(c,mid)
    if integrate:_integrate47(c,r)
    _audit47(c,cid,mid,'INCLUIR',new=r)
    return mid

def _norm_ncm_desc(s):
    import unicodedata
    s=unicodedata.normalize('NFKD',str(s or '')).encode('ascii','ignore').decode().upper()
    s=re.sub(r'[^A-Z0-9]+',' ',s)
    stop={'UN','UND','KG','SC','PCT','PC','BD','LT','CX','FD'}
    return ' '.join(x for x in s.split() if x not in stop).strip()

def _cont49_catalog(c):
    catalog={'1.01.02.001 | Clientes a receber':'Ativo','1.01.01.002 | Cheques em carteira':'Ativo','2.01.01.001 | Fornecedores e obrigações a pagar':'Passivo','1.01.03.001 | Estoque de mercadorias':'Ativo','2.01.02.001 | Empréstimos a pagar':'Passivo','2.03.01.001 | Capital social':'PL','2.03.02.001 | Resultados acumulados':'PL'}
    for b in c.execute('SELECT id,nome FROM bancos'):
        catalog[f"1.01.01.B{b['id']} | {b['nome']}"]='Ativo'
    for p in c.execute("SELECT * FROM plano_contas WHERE grupo!='Grupo' AND ativo=1 AND classificacao='Resultado'"):
        if p['natureza'] in ('Receita','Despesa'):
            catalog[p['codigo']+' | '+p['nome']]=p['natureza']
    return catalog

def _cont49_sig(dt,doc,hist,n):
    return hashlib.sha256(_json47.dumps([dt,str(doc or ''),str(hist or ''),n],ensure_ascii=False).encode()).hexdigest()

def _cont49_build(c):
    entries=[];pending=[];candidates={};catalog=_cont49_catalog(c)
    plans={r['id']:dict(r) for r in c.execute('SELECT * FROM plano_contas')}
    banks={r['id']:r['nome'] for r in c.execute('SELECT id,nome FROM bancos')}
    clients={r['id']:r['nome'] for r in c.execute('SELECT id,nome FROM clientes')}
    overrides={r['ref']:dict(r) for r in c.execute('SELECT * FROM contab_class_v049')}
    ar='1.01.02.001 | Clientes a receber';ap='2.01.01.001 | Fornecedores e obrigações a pagar';cheque='1.01.01.002 | Cheques em carteira'
    def bank(b):return f'1.01.01.B{b} | {banks[b]}' if b in banks else None
    def issue(ref,dt,why):pending.append([ref,dt or '',why])
    def acct(pid,nat):
        p=plans.get(pid)
        if not p or p['grupo']=='Grupo' or p['natureza']!=nat or p['classificacao']!='Resultado' or not p['ativo']:return None
        code=p['codigo'];name=_norm_ncm_desc(p['nome'])
        # Categorias financeiras que podem ser patrimoniais, baixas ou duplicidades.
        if code.startswith('3.03.') or code in ('3.02.001','3.02.003','3.02.004','3.02.005','3.02.006','3.02.007','3.02.008','3.02.010','3.02.014','3.02.015','3.02.017','4.06.006','4.06.007','4.06.008','4.06.004','4.03.003') or any(x in name for x in ('EMPRESTIMO','TRANSFERENCIA','IMOBILIZADO','ESTORNO','PARCELAMENTO','ADIANTAMENTO','AMORTIZACAO','A IDENTIFICAR','A DESCONTAR','PAGAMENTO FORNECEDOR','COMPRA MERCADORIA','MERCADORIAS PARA REVENDA')):return None
        return code+' | '+p['nome']
    def pair(ref,dt,doc,hist,d,k,n,why='',force=False):
        try:dt=date_to_db(dt);v=_cents47(n)
        except Exception:issue(ref,dt,'Data ou valor inválido. Corrija na origem.');return None
        if not dt or v<=0:issue(ref,dt,'Data ou valor inválido. Corrija na origem.');return None
        doc=str(doc or '');hist=str(hist or '');sig=_cont49_sig(dt,doc,hist,v)
        candidates[ref]=(dt,doc,hist,v,sig,d,k)
        o=overrides.get(ref)
        if o and not force and o['assinatura']==sig and o['debito'] in catalog and o['credito'] in catalog and o['debito']!=o['credito']:
            d,k=o['debito'],o['credito'];why=''
        elif o and not force:why='Classificação anterior desatualizada. Revise novamente.'
        if why or not d or not k or d==k or d not in catalog or k not in catalog:
            issue(ref,dt,why or 'Contrapartida não identificada. Selecione as contas.');return None
        entry=(dt,ref,doc,hist,d,k,v);entries.append(entry);return entry
    integrated=[dict(r) for r in c.execute('SELECT * FROM lancamentos_integrados WHERE COALESCE(estornado,0)=0')]
    by_fiado={r['origem_id']:r for r in integrated if r['origem']=='fiado'}
    for t in c.execute('SELECT * FROM titulos WHERE COALESCE(lancar_contabilidade,1)=1'):
        ref='TÍTULO '+str(t['id']);dt=t['competencia'] or t['emissao'];rec=t['tipo']=='Receber';hist=str(t['pessoa'] or '')+' | '+str(t['observacao'] or '');a=acct(t['plano_id'],'Receita' if rec else 'Despesa')
        principal=pair(ref+'-C',dt,t['documento'],hist,ar if rec else a,a if rec else ap,t['valor'],'' if a else 'Classifique a operação por competência; categoria financeira insuficiente.')
        if _cents47(t['valor_baixado'])>0:
            bd=t['data_baixa'];b=bank(t['banco_id'])
            if not principal:
                issue(ref+'-B',bd or dt,'Classifique primeiro o reconhecimento do título; baixa não incluída.');continue
            pair(ref+'-B',bd,t['documento'],'Baixa | '+hist,b if rec else principal[5],principal[4] if rec else b,t['valor_baixado'],'' if b else 'Informe a conta financeira da baixa.')
    posted={};revlinks={r['estorno_id']:r['original_id'] for r in c.execute('SELECT * FROM fiado_estornos_v047')};reversals=[]
    for f in c.execute('SELECT * FROM fiado ORDER BY id'):
        ref='FIADO '+str(f['id']);dt=f['data'];typ=f['tipo'];hist=clients.get(f['cliente_id'],'Cliente')+' | '+str(f['descricao'] or '');link=by_fiado.get(f['id'],{})
        if typ in ('Venda','Compra'):
            pid=link.get('plano_id');a=acct(pid,'Receita')
            if not pid:
                p=next((p for p in plans.values() if p['codigo']=='3.01.001'),None);a=acct(p['id'],'Receita') if p else None
            e=pair(ref,dt,'Venda',hist,ar,a,f['valor'],'' if a else 'Informe a conta de receita da venda.')
        elif typ=='Pagamento':
            b=bank(link.get('banco_id'));suggest=b or (cheque if 'CHEQUE' in _norm_ncm_desc(hist) else None)
            e=pair(ref,dt,typ,hist,suggest,ar,f['valor'],'' if b else 'Confirme a forma de recebimento: cheque em carteira, caixa ou banco.')
        elif typ=='Estorno de pagamento':reversals.append((f,ref,dt,typ,hist));continue
        elif typ=='Saldo anterior':e=pair(ref,dt,typ,hist,ar,None,f['valor'],'Informe a contrapartida do saldo inicial conforme a contabilidade anterior; não é receita nova.')
        else:
            e=pair(ref,dt,typ,hist,ar if _sign47(typ)>0 else None,None if _sign47(typ)>0 else ar,f['valor'],'Confirme a natureza e a contrapartida do ajuste/crédito.')
        if e:posted[f['id']]=e
    for f,ref,dt,typ,hist in reversals:
        e=posted.get(revlinks.get(f['id']))
        if not e or e[6]!=_cents47(f['valor']):issue(ref,dt,'Classifique primeiro o pagamento original vinculado; estorno não lançado.');continue
        pair(ref,dt,typ,hist,e[5],e[4],f['valor'],force=True)
    for l in integrated:
        if not l['contabil'] or l['origem'] in ('titulo','fiado'):continue
        ref='INT '+str(l['id']);dt=l['data'];nat=l['natureza'];hist=str(l['participante'] or '')+' | '+str(l['historico'] or '')
        if l['origem']=='boleto':issue(ref,dt,'Confira vínculo do boleto com venda/título; não contabilizado para evitar duplicidade.');continue
        if not l['realizado'] or not l['afeta_dre'] or nat not in ('Receita','Despesa'):issue(ref,dt,'Movimento não realizado ou não classificado como resultado. Confira na origem.');continue
        a=acct(l['plano_id'],nat);b=bank(l['banco_id']);rec=nat=='Receita'
        pair(ref,l['competencia'] or dt,l['documento'],hist,b if rec else a,a if rec else b,l['valor'],'' if a and b else 'Confirme a natureza e a contrapartida financeira.')
    for t in c.execute('SELECT * FROM transferencias'):
        pair('TRANSF '+str(t['id']),t['data'],'',t['descricao'],bank(t['banco_destino']),bank(t['banco_origem']),t['valor'])
    entries.sort(key=lambda r:(r[0],r[1].split(' ')[0],int(re.search(r'\d+',r[1]).group()) if re.search(r'\d+',r[1]) else 0,int(r[1].endswith('-B'))))
    return entries,pending,candidates,catalog

def _cont48_report(c,kind,ini,fim,selected=''):
    ini=date_to_db(ini);fim=date_to_db(fim)
    if not ini or not fim or ini>fim:raise ValueError('Informe período inicial e final válido.')
    entries,pending,_,catalog=_cont49_build(c);accounts=sorted({a for r in entries for a in r[4:6]});period=[r for r in entries if ini<=r[0]<=fim]
    def relevant(r):
        try:return not r[1] or date_to_db(r[1])<=fim
        except ValueError:return True
    pends=[r for r in pending if relevant(r)] # inclui pendências antigas para revisão
    total=sum(r[6] for r in period); summary=f'Débitos: {_money47(total)} | Créditos: {_money47(total)} | Pendências até o fim: {len(pends)}'
    if kind=='pendencias':return ['ORIGEM','DATA','PENDÊNCIA / AÇÃO'],pends,f'Pendências até a data final: {len(pends)} (não incluídas nos livros)',accounts,[2,2,9]
    if kind=='diario':
        rows=[]
        for dt,ref,doc,hist,d,k,v in period:
            rows.append([dt,ref+'\n'+doc,hist,d,_money47(v),k,_money47(v)])
        rows.append(['','TOTAL','','',_money47(total),'',_money47(total)])
        return ['DATA','LANÇ. / DOC.','HISTÓRICO','CONTA DEBITADA','DÉBITO','CONTA CREDITADA','CRÉDITO'],rows,summary,accounts,[1.25,1.55,3.2,3.0,1.4,3.0,1.4]
    def saldo(v):return _money47(abs(v))+(' D' if v>0 else ' C' if v<0 else '')
    rows=[];totals=[0,0,0,0];result=0;dre_deb=dre_cred=receitas=despesas=razao_deb=razao_cred=0
    for a in accounts:
        if kind=='razao' and selected and a!=selected:continue
        old=sum((v if a==d else -v if a==k else 0) for dt,ref,doc,hist,d,k,v in entries if dt<ini)
        moves=[r for r in period if a in r[4:6]];deb=sum(r[6] for r in moves if r[4]==a);cred=sum(r[6] for r in moves if r[5]==a)
        if not old and not moves:continue
        if kind=='razao':
            razao_deb+=deb;razao_cred+=cred;running=old;rows.append([a,ini,'','Saldo anterior','','',saldo(old)])
            for dt,ref,doc,hist,d,k,v in moves:
                isd=d==a;running+=v if isd else -v;rows.append([a,dt,ref,hist+' | '+doc,_money47(v) if isd else '',_money47(v) if not isd else '',saldo(running)])
            rows.append([a,fim,'','TOTAL / SALDO FINAL',_money47(deb),_money47(cred),saldo(running)])
        elif kind=='dre':
            if catalog.get(a) not in ('Receita','Despesa') or not (deb or cred):continue
            net=cred-deb;result+=net;dre_deb+=deb;dre_cred+=cred
            if catalog[a]=='Receita':receitas+=net
            else:despesas-=net
            rows.append([a,_money47(deb),_money47(cred),_money47(net)])
        else:
            end=old+deb-cred;rows.append([a,saldo(old),_money47(deb),_money47(cred),saldo(end)]);totals=[x+y for x,y in zip(totals,[old,deb,cred,end])]
    if kind=='razao':
        summary=f'Débitos do filtro: {_money47(razao_deb)} | Créditos do filtro: {_money47(razao_cred)} | Pendências gerais: {len(pends)}'
        return ['CONTA','DATA','LANÇAMENTO','HISTÓRICO / DOC.','DÉBITO','CRÉDITO','SALDO'],rows,summary,accounts,[3.5,1.4,1.6,3.5,1.4,1.4,1.7]
    if kind=='dre':
        summary=f'Receitas líquidas: {_money47(receitas)} | Despesas líquidas: {_money47(despesas)} | Resultado parcial: {_money47(result)} | Pendências gerais: {len(pends)}'
        rows.extend([['TOTAL CONTAS DE RESULTADO',_money47(dre_deb),_money47(dre_cred),_money47(result)],['RECEITAS LÍQUIDAS','','',_money47(receitas)],['DESPESAS LÍQUIDAS','','',_money47(despesas)],['RESULTADO PARCIAL','','',_money47(result)]])
        return ['CONTA','DÉBITOS','CRÉDITOS','RESULTADO'],rows,summary,accounts,[6,2,2,2]
    rows.append(['TOTAL',saldo(totals[0]),_money47(totals[1]),_money47(totals[2]),saldo(totals[3])]);return ['CONTA','SALDO ANTERIOR','DÉBITO','CRÉDITO','SALDO FINAL'],rows,summary,accounts,[6,2,2,2,2]

def ext52(n):
    if not 0<n<10**14:raise ValueError('Valor fora do intervalo de emissão.')
    def grupo(k):
        if k==100:return 'cem'
        h,r=divmod(k,100)
        a=['','cento','duzentos','trezentos','quatrocentos','quinhentos','seiscentos','setecentos','oitocentos','novecentos'][h]
        b=['','um','dois','três','quatro','cinco','seis','sete','oito','nove','dez','onze','doze','treze','quatorze','quinze','dezesseis','dezessete','dezoito','dezenove'][r] if r<20 else ['','','vinte','trinta','quarenta','cinquenta','sessenta','setenta','oitenta','noventa'][r//10]+(' e '+grupo(r%10) if r%10 else '')
        return ' e '.join(filter(None,(a,b)))
    reais,ct=divmod(n,100);s=''
    for power,unit,plural in [(10**9,' bilhão',' bilhões'),(10**6,' milhão',' milhões'),(1000,' mil',' mil'),(1,'','')]:
        k=reais//power%1000
        if k:
            if s:s+=' e ' if reais%power==0 and (k<100 or k%100==0) else ' '
            s+='mil' if k==1 and power==1000 else grupo(k)+(unit if k==1 else plural)
    if reais:s+=' real' if reais==1 else ' de reais' if reais%1000000==0 else ' reais'
    return s+(((' e ' if s else '')+grupo(ct)+(' centavo' if ct==1 else ' centavos')) if ct else '')

def saldo52(n):
    return ('Crédito do cliente  ' if n<0 else 'Saldo devedor  ')+_money47(abs(n))
