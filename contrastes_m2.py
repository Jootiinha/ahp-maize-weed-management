"""Sensibilidade de M2 à hierarquia, à escala do dano e à síntese."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from modelo import J, X, amostrar, run


def gravar(nome, rows):
    tabela=pd.DataFrame(rows)
    tabela.to_csv(out/('m2_'+nome+'.csv'),index=False)
    print(nome, tabela.round(5).to_string(index=False),sep='\n')

def pesos(j, trabalho):
    v=np.exp(np.log(j).mean(1))
    a=np.ones((len(v),4,4))
    r,c=np.triu_indices(4,1)
    a[:,r,c],a[:,c,r]=v[:,:6],1/v[:,:6]
    # Iteração de potência por comparação com o autovetor do artigo.
    w=np.ones((len(v),4))
    for _ in range(30):
        w=(a@w[:,:,None])[:,:,0]
        w/=w.sum(1)[:,None]
    q=v[:,7]/(1+v[:,7])
    tr=w[:,1]/(1+v[:,6]) if trabalho!='referencia' else np.zeros(len(v))
    g=np.column_stack([w[:,0],w[:,1]-tr,tr,w[:,2]*q,w[:,2]*(1-q),w[:,3]])
    if trabalho=='proporcional':
        g[:,2]=0
        g/=g.sum(1)[:,None]
    return g

def util(x, beta=1):
    z=x[:,[0,1,3]]
    return np.stack([1/z[:,:,0],z[:,:,1],1/z[:,:,2],z[:,:,3],z[:,:,4]**(-float(beta)),36/(36+z[:,:,5])],axis=2)

def notas(u,g,m,k):
    v=u[:,:k]
    den=v.sum(1) if m=='D' else v.max(1)
    p=((v/den[:,None,:])*g[:,None,:]).sum(2)
    return p/p.sum(1)[:,None]

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saida', type=Path, default=Path(__file__).resolve().parent / 'dados')
    out=parser.parse_args().saida
    out.mkdir(exist_ok=True, parents=True)
    rng=np.random.default_rng(42)
    lista=[]
    for _ in range(100000):
        x,j=amostrar(rng)
        if (x[[0,1,3],3]>=80).all() and (x[[0,1,3],4]<=10).all():
            lista.append((x,j))
    x,j=map(np.asarray,zip(*lista))
    # Entre os elegíveis em 80/10, só o robô sai ao elevar o controle mínimo.
    s=(x[:,0,3]>=85)&(x[:,1,3]>=85)&(x[:,3,3]<85)
    assert len(x)==19423 and s.sum()==10843
    X0=X[None,:,:]
    J0=J[None,:,:]
    nomes=np.array(['manual','trator','robo'])
    fixos=[]; taxas=[]; lideres=[]; pares={}

    def avaliar(nome,x,j,h='referencia',beta=1.,selecionado=True):
        g=pesos(j,h)
        u=util(x,beta)
        gf=pesos(J0,h)
        uf=util(X0,beta)
        linha={'teste':nome,'n':len(x)}
        for m in ('D','I'):
            p,q=notas(u,g,m,3),notas(u,g,m,2)
            f,b=notas(uf,gf,m,3)[0],notas(uf,gf,m,2)[0]
            if m == 'D' and nome in ('referencia', 'Q07'):
                for k,r in [(3,p),(2,q)]:
                    for t in range(0,len(x),500):
                        _,orig=run(x[t],'principal','continuo',j[t],dropwork=(h=='referencia'),filtering=True,threshold=80 if k==3 else 85)
                        np.testing.assert_allclose(r[t], orig, atol=1e-12, rtol=0)
            a,c=p.argmax(1),q.argmax(1)
            delta=(p[:,0]-p[:,1])*(q[:,0]-q[:,1])
            assert not (delta==0).any()
            linha[m+'_n']=(delta<0).sum()
            linha[m+'_pct']=100*(delta<0).mean()
            if selecionado:
                fixos.append(dict(teste=nome,modo=m,lider80=nomes[f.argmax()],lider85=nomes[b.argmax()],
                                  manual80=100*f[0],trator80=100*f[1],robo80=100*f[2],manual85=100*b[0],trator85=100*b[1]))
            if nome=='referencia':
                pares[m]=(a,c,delta<0)
                for i in range(3):
                    for ii in range(2):
                        mask=(a==i)&(c==ii)
                        lideres.append(dict(modo=m,antes=nomes[i],depois=nomes[ii],n=mask.sum(),inversoes=((delta<0)&mask).sum()))
        linha['contraste_pp']=linha['D_pct']-linha['I_pct']
        taxas.append(linha)

    avaliar('referencia',x[s],j[s])
    avaliar('Q07',x[s],j[s],'Q07')
    avaliar('proporcional',x[s],j[s],'proporcional')
    avaliar('julgamentos_fixos',x[s],np.broadcast_to(J0,j[s].shape),selecionado=False)
    for beta in [.5,.9,1.1,1.5,2]:
        avaliar('expoente_'+str(beta),x[s],j[s],beta=beta)
    avaliar('remocao_hipotetica_80',x,j,selecionado=False)
    assert (taxas[0]['D_n'],taxas[0]['I_n'])==(4603,1031)
    gravar('sensibilidade',taxas)
    gravar('fixos',fixos)
    gravar('liderancas',lideres)
    a,b,d=pares['D']; c,e,i=pares['I']
    print('Discordancia de lider D/I em 80 e 85',sum(a!=c),sum(b!=e))

    z=d.astype(int)-i.astype(int)
    print('Contraste e erro padrao',100*z.mean(),100*z.std(ddof=1)/len(z)**.5)
    # Inversões do par podem ocorrer quando o robô era líder. Evitar dupla contagem.
    filas=[]
    for m,(a,b,inv) in pares.items():
        for evento,indicador in [('inversao_par',inv),('lider_excluido',a==2),
                                 ('troca_entre_remanescentes',(a!=2)&(a!=b)),('troca_lider_total',a!=b)]:
            filas.append(dict(modo=m,evento=evento,n=indicador.sum(),pct=indicador.mean()*100))
        assert ((a!=b)==((a==2)|((a!=2)&inv))).all()
    gravar('eventos',filas)
    a,b,d=pares['D']; c,e,i=pares['I']
    comum=(a==c)&(a!=2)
    print('Lider inicial comum e elegivel',sum(comum),'inversoes D e I',sum(comum&d),sum(comum&i))
    for ev1,ev2 in [(a!=b,c!=e),((a!=2)&d,(c!=2)&i)]:
        z=ev1.astype(int)-ev2.astype(int)
        print('Contraste e erro padrao em p.p.',100*z.mean(),100*z.std(ddof=1)/len(z)**.5)
    print('Probabilidade teorica do recorte', (7/12)*(1-25/180)**2*(1/3-25/300))
    limiares=[]
    for m in ['D','I']:
        def p(v): return notas(util(X0,v),pesos(J0,'referencia'),m,3)[0]
        for l,r in [(0.5,1.),(1.,1.5)]:
            esquerda,direita=p(l).argmax(),p(r).argmax()
            if esquerda==direita: continue
            for _ in range(60):
                v=(l+r)/2
                if p(v).argmax()==esquerda: l=v
                else: r=v
            np.testing.assert_allclose(p(v)[esquerda],p(v)[direita],atol=1e-12,rtol=0)
            limiares.append(dict(modo=m,de=nomes[esquerda],para=nomes[direita],beta=v))
    gravar('limiares_dano',limiares)
    geo=[]
    # Síntese geométrica entre indicadores, com AIJ e razões de utilidade positivas.
    for z,js in [(X0,J0),(x[s],j[s])]:
        u=util(z);g=pesos(js,'referencia')
        razao=(np.log(u[:,0]/u[:,1])*g).sum(1)
        for k in [3,2]:
            for m in ['D','I']:
                v=u[:,:k]
                den=v.sum(1) if m=='D' else v.max(1)
                y=(np.log(v/den[:,None,:])*g[:,None,:]).sum(2)
                np.testing.assert_allclose(y[:,0]-y[:,1],razao,rtol=0,atol=1e-12)
                if len(z)==1 and m=='D':
                    f=np.exp(y[0])/np.exp(y[0]).sum()
                    geo.append(dict(corte=80 if k==3 else 85,manual=f[0],trator=f[1],robo=f[2] if k==3 else np.nan))
        print('Comparacoes geometricas verificadas',len(z),'manual a frente do trator',sum(razao>0))

    gravar('geometrica',geo)
