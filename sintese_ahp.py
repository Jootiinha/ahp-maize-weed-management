"""Sensibilidade à síntese, à decisão em grupo e à hierarquia do AHP."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from modelo import J, X, N, amostrar, mat, eig, run
from robustez import pesos_m2, elegibilidade, parcelas

ids = [0, 1, 3]
nomes = N[ids]
perfis = {'Grupo':J, 'João':J[[0]], 'Luiz':J[[2]], 'Henrique':J[[1]]}
metodos = ('discreto','continuo','hibrido')

def criterios(j):
    v = np.exp(np.log(j).mean(0))
    a = mat(v[:6],4)
    w, rc = eig(a)
    assert np.max(abs(a@w - w*(4+2.7*rc))) < 1e-11
    g = np.array([w[0], w[1], w[2]*v[7]/(1+v[7]), w[2]/(1+v[7]), w[3]])
    assert abs(sum(g)-1)<1e-12
    return w, g, rc

def salvar(out, arquivo, linhas, colunas):
    df = pd.DataFrame(linhas, columns=colunas)
    df.to_csv(out / ('ahp_' + arquivo + '.csv'), index=False)
    print(arquivo)
    print(df.round(6).to_string(index=False))

def utilidades(x):
    z=x[:,ids,:]
    return np.stack([1/z[:,:,0],z[:,:,1],z[:,:,3],1/z[:,:,4],
                     1/(1+z[:,:,5]/36)],axis=2)

def calcular(u, mascara, g, modo):
    v = u*mascara[:,:,None]
    assert modo in ('soma', 'maximo')
    den = v.sum(1) if modo == 'soma' else v.max(1)
    return (v/den[:,None,:]*g[:,None,:]).sum(2)


def referencia(out):
    linhas=[]
    for nome, j in perfis.items():
        w,g,rc = criterios(j)
        linhas.append([nome, *w, g[2], g[3], rc])
    salvar(out, 'pesos',linhas,['perfil','C1','C2','C3','C4','controle_global','dano_global','RC'])
    w0,g0,_=criterios(J)
    u0=utilidades(X[None,:,:])
    linhas=[]
    for k, met in enumerate(metodos,1):
        for c in (80,85):
            pp = np.array([run(X,'principal',met,j,filtering=True,threshold=c)[1]
                           for j in perfis.values()])
            for regra,p in [('AIJ',pp[0]),('AIP_aritmetica',pp[1:].mean(0))]:
                linhas.append([k,c,regra,*np.pad(p,(0,3-len(p)),constant_values=np.nan),nomes[p.argmax()]])
            if k==2:
                mask=(X[ids,3]>=c)[None,:]
                np.testing.assert_allclose(calcular(u0,mask,g0[None,:],'soma')[0,:len(pp[0])],pp[0])
                p=calcular(u0,mask,g0[None,:],'maximo')[0,:len(pp[0])]
                linhas.append([k,c,'ideal_relativo',*np.pad(p/p.sum(),(0,3-len(p)),constant_values=np.nan),nomes[p.argmax()]])
    salvar(out, 'fixos',linhas,['regra','corte','variante',*nomes,'lider'])

    # Estrutura da hierarquia e Q07. Capacidade e trabalho na escala M2.
    r7=np.exp(np.log(J[:,6]).mean())
    t7=r7/(1+r7)
    c={}
    _,pc=run(X,'principal','continuo',dropwork=False,contributions=c)
    _,pb=run(X,'principal','continuo')
    part_trab=c['Trabalho']
    # Cenário exploratório adicional. Eliminar trabalho mantendo proporções dos demais.
    pp=(pc-part_trab)/(1-part_trab.sum())
    trechos=[]
    for nome,p in [('Q07_aplicada',pc),('redistribuicao_proporcional',pp),('referencia',pb)]:
        assert abs(sum(p)-1)<1e-12
        trechos.append((nome,*p,nomes[p.argmax()]))
    salvar(out, 'trabalho',trechos,['variante',*nomes,'lider'])
    print('Q07 peso local capacidade, trabalho global',t7,part_trab.sum())


def limites_q08(out):
    w0, g0, _ = criterios(J)
    # Variar apenas a importância local do controle em C3. Os escores são afins no peso.
    linhas=[]
    for corte in [80,85]:
        for k,met in enumerate(metodos,1):
            contrib={}
            ii,original=run(X,'principal',met,filtering=True,threshold=corte,contributions=contrib)
            controle=contrib['Eficácia']/g0[2]
            dano=contrib['Dano']/g0[3]
            intercepto=original-contrib['Eficácia']-contrib['Dano']+w0[2]*dano
            inclinacao=w0[2]*(controle-dano)
            np.testing.assert_allclose(intercepto+inclinacao*g0[2]/w0[2],original)
            cortes=[0.1,0.9]
            for a in range(len(ii)):
                for b in range(a):
                    if abs(inclinacao[a]-inclinacao[b])>1e-14:
                        t=(intercepto[b]-intercepto[a])/(inclinacao[a]-inclinacao[b])
                        if 0.1<t<0.9: cortes.append(t)
            cortes=sorted(cortes)
            trechos=[]
            for a,b in zip(cortes,cortes[1:]):
                meio=(a+b)/2
                lider=N[ii[np.argmax(intercepto+inclinacao*meio)]]
                if trechos and trechos[-1][-1]==lider:
                    trechos[-1][-2]=b
                else: trechos.append([k,corte,a,b,lider])
            for a,b in zip(trechos,trechos[1:]):
                p=intercepto+inclinacao*a[3]
                assert abs(np.sort(p)[-1]-np.sort(p)[-2])<1e-12
            linhas.extend(trechos)
    salvar(out, 'limites_Q08',linhas,['regra','corte','controle_de','controle_ate','lider_interior'])


def simular(out):
    # Mesmo fluxo de sorteios do manuscrito.
    rng=np.random.default_rng(42)
    n=100_000
    x=np.empty((n,4,7))
    j=np.empty((n,3,9))
    for i in range(n):
        x[i],j[i]=amostrar(rng)
    g=pesos_m2(j)
    a=elegibilidade(x)
    b=a & (x[:,ids,3]>=85)
    sel=a.all(1)&b[:,0]&b[:,1]&~b[:,2]
    assert sel.sum()==10843
    u=utilidades(x)
    assert np.all(a[:,0])
    g_aip=sum(pesos_m2(j[:,r:r+1,:]) for r in range(3))/3
    # Na AIP aritmética, os escores locais são comuns. Verificar média dos escores finais.
    linhas=[]
    base=calcular(u,a,g,'soma')
    np.testing.assert_allclose(base,parcelas(x,a,g).sum(2),rtol=0,atol=1e-12)
    for i in np.flatnonzero(sel)[::100]:
        for c,mask in [(80,a),(85,b)]:
            p=np.mean([run(x[i],'principal','continuo',j[i,[r]],filtering=True,threshold=c)[1]
                       for r in range(3)],0)
            q=calcular(u[[i]],mask[[i]],g_aip[[i]],'soma')[0,mask[i]]
            np.testing.assert_allclose(p,q,rtol=0,atol=1e-12)
    for titulo,pesos,modo in [('AIJ_distributivo',g,'soma'),('AIJ_ideal_relativo',g,'maximo'),
                              ('AIP_distributivo',g_aip,'soma')]:
        p=calcular(u,a,pesos,modo)
        q=calcular(u[sel],b[sel],pesos[sel],modo)
        antes=p[sel,0]-p[sel,1]
        depois=q[:,0]-q[:,1]
        assert min(abs(antes).min(),abs(depois).min())>1e-12
        ida=(antes<0)&(depois>0)
        volta=(antes>0)&(depois<0)
        muda=ida|volta
        maximo_muda=(u[sel,2,:]>u[sel,:2,:].max(1)).any(1)
        if modo=='maximo':
            assert not muda[~maximo_muda].any()
            np.testing.assert_allclose(antes[~maximo_muda],depois[~maximo_muda])
        linhas.append([titulo,*np.bincount(p.argmax(1),minlength=3),sum(p.argmax(1)!=base.argmax(1)),
                       ida.sum(),volta.sum(),muda.sum(),muda.mean()*100])
    assert linhas[0][1:4]==[69062,27531,3407] and linhas[0][-2]==4603
    assert maximo_muda.sum() == 7008
    print("Recorte com mudança de pelo menos um máximo",maximo_muda.sum())
    salvar(out, 'sintese',linhas,['variante',*nomes,'trocas_vs_base80','A2_A1','A1_A2','inversoes','pct_inversoes'])
    # Verificações por cálculo direto das prioridades idealizadas, inclusive no exemplo fixo.
    for i in np.flatnonzero(sel)[::100]:
        for c,mask in [(80,a),(85,b)]:
            contrib={}
            _,p=run(x[i],'principal','continuo',j[i],filtering=True, threshold=c,contributions=contrib)
            q=sum(val.sum()*val/val.max() for val in contrib.values())
            direto=calcular(u[[i]],mask[[i]],g[[i]],'maximo')[0,mask[i]]
            np.testing.assert_allclose(q,direto,rtol=0,atol=1e-12)
    consistencia(out, x, j, u)


def consistencia(out, x, j, u):
    n = len(j)
    # RC do grupo com perturbação em cada sorteio. Local M1 de ordem 3 no cenário principal.
    v=np.exp(np.log(j[:,:,:6]).mean(axis=1))
    A=np.ones((n,4,4))
    ii,kk=np.triu_indices(4,1)
    A[:,ii,kk]=v
    A[:,kk,ii]=1/v
    rc=np.maximum(0,np.linalg.eigvals(A).real.max(axis=1)-4)/2.7
    # M1 por lotes. Para recursos, consumo crescente, sempre A1, A4, A2.
    assert np.all((x[:,3,5]>0)&(x[:,3,5]<720))
    u1=u.copy()
    u1[:,:,4]=np.array([1,1/9,1/3])
    r=u1.max(axis=1)/u1.min(axis=1)
    alpha=np.log(9)/np.log(np.maximum(9,r))
    ii,kk=np.triu_indices(3,1)
    razao=u1[:,ii,:]/u1[:,kk,:]
    intens=np.clip(np.floor(np.maximum(razao,1/razao)**alpha[:,None,:]+.5),2,9)
    par=np.where(razao==1,1,np.where(razao>1,intens,1/intens))
    # Autovalor de matriz 3x3 recíproca em função da razão de transitividade.
    triade=(par[:,0]*par[:,2]/par[:,1])**(1/3)
    rc1=np.maximum(0,triade+1/triade-2)/(2*.58)
    for i in range(0,n,500):
        rel=[]
        run(x[i],'principal','discreto',j[i],report=rel)
        np.testing.assert_allclose([t[2] for t in rel if t[1]>2], np.r_[rc[i],rc1[i]],atol=1e-12)
    linhas=[]
    for nome,valor in [('criterios',rc),('maximo_local_M1_sem_filtro',rc1.max(axis=1))]:
        linhas.append([nome,valor.mean(),np.quantile(valor,.95),valor.max(),(valor>.10).sum()])
    salvar(out, 'consistencia_simulada',linhas,['matriz','media','p95','max','acima_010'])


def coeficientes(out):
    w0, g0, _ = criterios(J)
    u0 = utilidades(X[None, :, :])
    # Coeficientes para o painel, com a regra M2 e peso local q do controle.
    painel={}
    for modo in ['soma','maximo']:
        for corte in [80,85]:
            ativo=(X[ids,3]>=corte)[None,:]
            v=u0*ativo[:,:,None]
            den=v.sum(1) if modo=='soma' else v.max(1)
            local=(v/den[:,None,:])[0]
            base=local@np.array([w0[0],w0[1],0,w0[2],w0[3]])
            slope=w0[2]*(local[:,2]-local[:,3])
            q=g0[2]/w0[2]
            np.testing.assert_allclose(base+slope*q,calcular(u0,ativo,g0[None,:],modo)[0])
            painel[modo+str(corte)]=[base.tolist(),slope.tolist()]
    painel['q']=q
    (out/'ahp_painel.json').write_text(json.dumps(painel),encoding='utf8')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=Path(__file__).parent / "dados")
    destino = parser.parse_args().saida
    destino.mkdir(exist_ok=True, parents=True)
    referencia(destino)
    limites_q08(destino)
    simular(destino)
    coeficientes(destino)
