'use strict';
const $=id=>document.getElementById(id),page=$('page'),busy=$('busy'),pending=new Map();
let seq=0,key='',base='',screen='',back=null,actions=[],draft=null;
const e=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;");
const cash=x=>Number(x||0).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});
const date=x=>String(x||'').replace(/^(\d{4})-(\d\d)-(\d\d)/,'$3/$2/$1');
const today=(extra=0)=>{let d=new Date();d.setDate(d.getDate()+extra);return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')};
const token=()=>Date.now()+'-'+Math.random().toString(36).slice(2);
const val=k=>$(k).value.trim(),num=x=>Number(x.includes(',')?x.replaceAll('.','').replace(',','.'):x);
function receive(id,obj){const cb=pending.get(id);if(cb){pending.delete(id);busy.hidden=!pending.size;obj.error?cb.reject(Error(obj.error)):cb.resolve(obj.data)}}
function api(op,p={}){busy.hidden=false;return new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});ERP.send(id,JSON.stringify({...p,op,key}))})}
async function go(fn){if(!busy.hidden)return;try{await fn()}catch(err){busy.hidden=true;alert(err.message)}}
function btn(text,fn,cls='full'){return '<button class="'+cls+'" data-action="'+(actions.push(fn)-1)+'">'+text+'</button>'}
function input(id,title,value='',type='text'){return '<label>'+e(title)+'<input id="'+id+'" type="'+type+'" value="'+e(value)+'"></label>'}
function select(id,title,list,selected){return '<label>'+e(title)+'<select id="'+id+'">'+list.map(x=>'<option value="'+e(x.id)+'" '+(x.id==selected?'selected':'')+'>'+e(x.nome)+'</option>').join('')+'</select></label>'}
function start(title,tab='more',previous=null){actions=[];back=previous;screen=tab;page.innerHTML='<h1>'+e(title)+'</h1>';document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab));scrollTo(0,0)}
function show(html){page.insertAdjacentHTML('beforeend',html)}
function leave(){if(draft&&!confirm('Descartar a venda em andamento?'))return false;draft=null;return true}
function voltar(){go(()=>{if(back)return back();if(!leave())return;if(screen==='home'||!key){ERP.minimize();return}return home()})}
page.onclick=ev=>{const b=ev.target.closest('[data-action]');if(b)go(actions[+b.dataset.action])};
$('base').onclick=()=>go(()=>leave()&&bases());
document.querySelector('nav').onclick=ev=>{let tab=ev.target.dataset.tab;if(tab)go(()=>{if(!leave())return;if(!key)return bases();return ({home,more,sale:()=>sale(),clientes:()=>list('clientes'),produtos:()=>list('produtos')})[tab]()})};
async function bases(initial=false){
 const x=await api('bases');key=x.key;base=x.bases.find(b=>b.id===key)?.label||'Minhas bases';$('base').textContent=base;
 if(initial&&key)return home();
 start('Minhas bases','bases');
 show('<div class="hero"><small>TRANSFERÊNCIA LOCAL</small><h2>Traga os dados do computador</h2><p>Selecione o ZIP de dados da V051 ou V052. Cada importação cria uma cópia independente.</p>'+btn('Importar ZIP ou banco .db',async()=>{let label=prompt('Nome para identificar esta cópia','Desktop '+date(today()));if(label===null)return;await api('import',{label});return bases(true)})+'</div>');
 show('<p class="notice">Não há sincronização automática. Exporte suas alterações antes de remover o aplicativo.</p>');
 x.bases.forEach(b=>show(btn('<strong>'+e(b.label)+'</strong>'+(key===b.id?' • Atual':'')+'<small>'+e(b.empresa)+' · '+date(b.data).replace('T',' ')+'</small>',async()=>{await api('use',{id:b.id});return bases(true)},'line')));
 if(key)show(btn('Exportar backup da base atual',backup,'full green'));
 show(btn('Criar base vazia separada',async()=>{const label=prompt('Razão social da nova empresa');if(label){await api('blank',{label});return bases(true)}}));
}
async function backup(){await api('backup');alert('Backup ZIP salvo. Guarde uma cópia em local seguro.')}
async function home(){
 const h=await api('home');start('Visão geral','home');
 show('<div class="hero"><small>FIADO A RECEBER</small><b>'+cash(h.fiado)+'</b><small>'+h.devedores+(h.devedores===1?' cliente':' clientes')+' com saldo devedor</small><div class="row">'+btn('Nova venda',()=>sale())+btn('Ver fiado',()=>list('clientes'))+'</div></div>');
 show('<div class="grid">'+[['Receber','Contas a receber',cash(h.titulos.Receber)],['Pagar','Contas a pagar',cash(h.titulos.Pagar)],['clientes','Clientes',h.clientes],['produtos','Produtos',h.produtos]].map(([k,t,v])=>btn('<small>'+t+'</small><b>'+v+'</b>',()=>list(k),'card')).join('')+'</div>');
 show('<h2>Últimas vendas</h2>'+h.recent.map(r=>'<div class="line"><strong>'+e(r.cliente_nome)+'</strong><small>'+e(date(r.data))+' • '+cash(r.total)+'</small></div>').join('')+(h.recent.length?'':'<p class="muted">Nenhuma venda registrada nesta base.</p>')+btn('Consultar vendas',()=>list('vendas'))+btn('Exportar backup',backup,'full green'));
}
const names={clientes:'Clientes e fiado',produtos:'Estoque',vendas:'Vendas',Pagar:'Contas a pagar',Receber:'Contas a receber',bancos:'Contas financeiras',fornecedores:'Fornecedores',boletos:'Boletos',plano:'Plano de contas',centros:'Centros de custo',cheques:'Cheques',pdf:'Promissórias e recibos'};
function more(){start('Mais opções');show('<div class="grid">'+Object.keys(names).map(k=>btn(names[k],()=>list(k),'card')).join('')+'</div>'+btn('Contabilidade e DRE',report,'full green')+btn('Minhas bases',bases)+btn('Exportar backup ZIP',backup))}
function field(k,v){if(['total','saldo','valor','valor_baixado','preco','custo','juros','desconto'].includes(k))return cash(v);return e(date(v))}
function details(r){return Object.entries(r).filter(([k,v])=>v!==null&&v!=='').map(([k,v])=>'<small>'+e(k.replaceAll('_',' '))+' • '+field(k,v)+'</small>').join('')}
async function list(k,pick,prev){
 let rows=await api('list',{type:k});start(pick?'Selecionar • '+names[k]:names[k],pick?'sale':k,prev||home);
 show('<input id="search" placeholder="Buscar por nome, código ou documento">');
 if(!pick&&['clientes','produtos'].includes(k))show(btn(k==='clientes'?'+ Novo cliente':'+ Novo produto',()=>create(k),'full green'));
 if(k==='clientes'&&!pick)show('<label><input type="checkbox" id="debt"> Somente devedores</label>');
 show('<div id="results"></div>');const first=actions.length;
 function render(limit=50){
  actions.length=first;
  const norm=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
  const filtered=rows.filter(r=>(!$('debt')?.checked||r.saldo>0)&&norm(Object.values(r).join(' ')).includes(norm(val('search'))));
  $('results').innerHTML='<p class="muted">'+filtered.length+' registros</p>'+filtered.slice(0,limit).map(r=>{
   let title=e(r.nome||r.descricao||r.cliente_nome||r.pessoa||r.cliente||r.ref);
   let content='<strong>'+title+'</strong>'+details(r);
   if(k==='clientes')content='<strong>'+title+'</strong><small>#'+r.id+' · '+e(r.documento||r.telefone)+'</small><b class="'+(r.saldo>0?'red':'ok')+'">'+(r.saldo<0?'Crédito ':'Saldo ')+cash(Math.abs(r.saldo))+'</b>';
   if(k==='produtos')content='<strong>'+title+'</strong><small>#'+e(r.codigo||r.id)+' • '+e(r.estoque)+' '+e(r.unidade)+' • '+cash(r.preco)+'</small><small>NCM '+e(r.ncm)+' • Custo '+cash(r.custo)+'</small>';
   let fn=pick?()=>pick(r):k==='clientes'?()=>ledger(r.id):k==='vendas'?()=>saleDetail(r):k==='pdf'?()=>openDoc(r):null;
   return fn?btn(content,fn,'line'):'<div class="line">'+content+'</div>';
  }).join('')+(filtered.length>limit?btn('Mostrar mais',()=>render(limit+50)):'');
 }
 $('search').oninput=()=>render();if($('debt'))$('debt').onchange=()=>render();render()
}
async function saleDetail(r){const items=await api('sale',{id:r.id});start('Venda '+(r.numero||r.id),'more',()=>list('vendas'));show('<div class="card">'+details(r)+'</div>'+items.map(i=>'<div class="line">'+details(i)+'</div>').join('')+btn('Voltar',back))}
function create(k){
 const isClient=k==='clientes',fields=isClient?{nome:'Nome ou razão social',documento:'CPF / CNPJ',telefone:'Telefone',endereco:'Endereço'}:{descricao:'Descrição',codigo:'Código',preco:'Preço de venda',estoque:'Quantidade inicial'};
 start(isClient?'Novo cliente':'Novo produto',k,()=>list(k));const t=token();
 show(Object.entries(fields).map(([i,l])=>input(i,l)).join('')+btn('Salvar',async()=>{const id=await api(isClient?'client':'product',{token:t,...Object.fromEntries(Object.keys(fields).map(i=>[i,val(i)]))});return isClient?ledger(id):list(k)},'full green')+btn('Cancelar',back))
}
async function ledger(cid){
 const {client:r,rows}=await api('ledger',{cid});start(r.nome,'clientes',()=>list('clientes'));const b=rows[0]?.saldo||0;
 show('<div class="hero"><small>Cliente #'+cid+' • '+e(r.documento)+'</small><b>'+cash(Math.abs(b))+'</b><small>'+(b<0?'Crédito do cliente':'Saldo devedor')+'</small><div class="row">'+btn('Venda +',()=>simple(r,false))+btn('Pagamento',()=>simple(r,true))+'</div></div>'+btn('Pedido com produtos',()=>sale(r))+'<h2>Extrato do fiado</h2>'+rows.map(i=>'<div class="line"><small>'+e(date(i.data))+' • '+e(i.tipo)+'</small><strong>'+e(i.descricao)+'</strong><p class="'+(i.valor>0?'red':'ok')+'">'+cash(i.valor)+'</p><small>Saldo '+cash(i.saldo)+'</small></div>').join(''))
}
function simple(r,pay){
 const kind=pay?'Pagamento':'Fiado',t=token();start(pay?'Pagamento / baixa':'Venda fiada','clientes',()=>ledger(r.id));
 show('<p>'+e(r.nome)+' • #'+r.id+'</p>'+input('value','Valor em reais')+input('detail','Descrição ou referência')+(pay?'':input('due','Vencimento',today(30),'date'))+btn('Confirmar '+kind,async()=>{if(!confirm(kind+' · '+r.nome+' · '+cash(num(val('value')))+'?'))return;const d=await api('move',{kind,cid:r.id,token:t,value:val('value'),detail:val('detail'),due:pay?'':val('due')});return documentPage(d)},'full green')+btn('Cancelar',back))
}
async function sale(r){
 const opt=await api('options');draft={opt,client:r,kind:r?'Fiado':'Prazo',items:[],due:today(30),token:token()};cart()
}
function cart(){
 const d=draft;start('Nova venda','sale');
 show(btn(d.client?e(d.client.nome)+' • #'+d.client.id:'Escolher cliente',()=>list('clientes',r=>{d.client=r;cart()},cart)));
 show(select('kind','Condição',['Prazo','Recebido','Fiado'].map(id=>({id,nome:id==='Prazo'?'A prazo • Contas a receber':id})),d.kind));
 if(d.kind!=='Recebido')show(input('due','Vencimento',d.due,'date'));
 if(d.kind!=='Fiado')for(const [k,t] of [['account','Receita'],['center','Centro de custo'],['bank','Banco / caixa']])if(k!=='bank'||d.kind==='Recebido')show(select(k,t,[{id:'',nome:'Selecione'},...d.opt[k]],d[k]));
 for(let k of ['kind','due','account','center','bank'])if($(k))$(k).onchange=()=>{d[k]=val(k);if(k==='kind')cart()};
 show(btn('+ Adicionar produto',()=>list('produtos',addItem,cart),'full green'));
 let total=0;
 for(const [i,a] of d.items.entries()){
  const v=Math.round(num(a.q)*Math.round(num(a.price)*100))/100;total+=v;
  show(btn(e(a.descricao)+' • '+e(a.q)+' × '+cash(num(a.price))+'<small>'+cash(v)+' · Remover</small>',()=>{d.items.splice(i,1);cart()},'line'))
 }
 show('<h2>Total '+cash(total)+'</h2>'+btn('Finalizar venda',async()=>{
  if(!d.client||!d.items.length)throw Error('Selecione cliente e produtos.');
  if(d.kind!=='Fiado'&&(!d.account||!d.center||(d.kind==='Recebido'&&!d.bank)))throw Error('Confira conta, centro de custo e banco.');
  if(!confirm(d.client.nome+' • '+d.kind+' • '+cash(total)+'?'))return;
  const {opt,client,...data}=d;const res=await api('move',{...data,cid:client.id});draft=null;return documentPage(res)
 },'full gold')+btn('Cancelar',()=>leave()&&home()))
}
function addItem(p){
 start('Adicionar produto','sale',cart);show('<strong>'+e(p.descricao)+'</strong><p>Estoque '+e(p.estoque)+'</p>'+input('q','Quantidade','1')+input('price','Preço unitário',String(p.preco||0).replace('.',','))+btn('Adicionar',()=>{let q=val('q'),price=val('price');if(!(num(q)>0&&num(price)>0))throw Error('Revise quantidade e preço.');draft.items.push({id:p.id,descricao:p.descricao,q,price});cart()},'full green')+btn('Voltar',cart))
}
async function openDoc(r){if(r.estado==='PDF'){if(confirm('Salvar cópia histórica? Confira eventuais baixas e estornos antes de usar.'))await api('pdf',{ref:r.ref});return}documentPage(await api('doc',{ref:r.ref}))}
function documentPage(d){
 if(d.notice){alert(d.notice);return home()}
 const rc=d.bal!=null;start(rc?'Recibo de pagamento':'Nota promissória','more',home);
 show('<div class="hero"><small>Movimento gravado • '+e(d.ref)+'</small><b>'+e(d.value)+'</b><small>'+e(d.bal||'Vencimento '+d.due)+'</small></div>');
 const fields={name:'Cliente',cpf:'CPF / CNPJ',address:'Endereço',phone:'Telefone',company:'Credor',tax:'CPF / CNPJ do credor',city:'Local de emissão',place:'Local de pagamento'};
 show(Object.entries(fields).map(([k,t])=>input(k,t,d[k])).join('')+btn('Salvar PDF',async()=>{
  if(!rc&&!confirm('Confira a dívida e cancele qualquer título anterior sobre o mesmo valor antes da substituição. Emitir?'))return;
  await api('pdf',{ref:d.ref,...Object.fromEntries(Object.keys(fields).map(k=>[k,val(k)]))});alert('PDF salvo. Imprima e colha a assinatura.');if(!d.remaining)return home()
 },'full green')+btn('Concluir sem nova emissão',home));
 if(d.remaining)show(input('due','Vencimento do saldo',today(30),'date')+btn('Promissória do saldo • '+e(d.remaining),async()=>documentPage(await api('rest',{mid:d.ref.slice(3),due:val('due')}))));
}
function report(){
 start('Contabilidade','more',more);
 show(select('kind','Relatório',Object.entries({dre:'DRE gerencial',diario:'Livro Diário',razao:'Livro Razão',balancete:'Balancete',pendencias:'Pendências'}).map(([id,nome])=>({id,nome})))+'<div class="row">'+input('start','De',today().slice(0,4)+'-01-01','date')+input('end','Até',today(),'date')+'</div>'+btn('Consultar',async()=>{
 const [cols,rows,summary]=await api('report',{kind:val('kind'),start:val('start'),end:val('end')});
 $('table').innerHTML='<p>'+e(summary)+'</p><div class="scroll"><table><tr>'+cols.map(x=>'<th>'+e(x)+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+e(date(v))+'</td>').join('')+'</tr>').join('')+'</table></div>'
 })+'<p class="muted">Relatórios gerenciais. Pendências sem contrapartida confirmada ficam fora dos totais.</p><div id="table"></div>')
}
go(()=>bases(true));
