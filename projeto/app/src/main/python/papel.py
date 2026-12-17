import textwrap

def render(d):
    rc=d['bal'] is not None
    lines=['0.05 0.16 0.26 rg 32 725 531 80 re f','0.82 0.64 0.26 rg 32 721 531 4 re f']
    def text(x,y,t,size=11,bold=False,color='0.05 0.16 0.26'):
        v=str(t).encode('cp1252').hex()
        lines.append(f'{color} rg BT /F{2 if bold else 1} {size} Tf {x} {y} Td <{v}> Tj ET')
    text(52,765,'RECIBO DE PAGAMENTO' if rc else 'NOTA PROMISSÓRIA',21,True,'1 1 1')
    text(52,741,'Nº '+d['ref'],11,False,'1 1 1')
    text(48,695,'VALOR',9,True);text(48,670,d['value'],17,True)
    text(396,695,'PAGAMENTO' if rc else 'VENCIMENTO',9,True);text(396,670,d['due'],17,True)
    msg=("Recebi de {name} a quantia de {value} ({words}), em {due}, em {place}, referente à conta de fiado. Dou quitação apenas do valor recebido." if rc else "Em {due}, pagarei por esta nota promissória a {company}, ou à sua ordem, a quantia de {value} ({words}), em {place}.").format(**d)
    y=627
    for line in textwrap.wrap(msg,69):
        text(48,y,line);y-=16
    y-=18
    for k,v in [('Cliente' if rc else 'Emitente',d['name']),('CPF / CNPJ',d['cpf']),('Endereço',d['address']),('Telefone',d['phone']),('Credor',d['company']),('CPF / CNPJ',d['tax']),('Referência',d['detail']),('Emissão',d['city']+'  •  '+d['date']),('Após a baixa',d['bal'])]:
        if not v:continue
        text(48,y,k.upper(),9,True)
        for line in textwrap.wrap(str(v),53):
            text(155,y,line);y-=15
        y-=10
    if y<160:raise ValueError('Abrevie o endereço ou a referência.')
    lines.append('90 136 m 505 136 l S')
    text(128,120,'Assinatura do '+('credor' if rc else 'emitente')+' ou de seu representante autorizado',10,True)
    text(48,83,'Nome e CPF do representante   __________________________________________________',10)
    text(48,43,'CONTA CERTA    /    V053                                           Documento particular para assinatura',9)
    stream='\n'.join(lines).encode()
    objs=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>']+[b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica'+s+b' /Encoding /WinAnsiEncoding >>' for s in [b'',b'-Bold']]+[b'<< /Length %d >>\nstream\n'%len(stream)+stream+b'\nendstream']
    out=b'%PDF-1.4\n';offsets=[]
    for i,o in enumerate(objs,1):
        offsets.append(len(out));out+=b'%d 0 obj\n'%i+o+b'\nendobj\n'
    x=len(out);out+=b'xref\n0 7\n0000000000 65535 f \n'+b''.join(b'%010d 00000 n \n'%n for n in offsets)
    return out+b'trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n%d\n'%x+b'%%EOF\n'
