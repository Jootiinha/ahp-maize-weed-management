"""Comparações pareadas da síntese do AHP em M2 no cenário principal."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from modelo import amostrar, J, X, run
from sintese_ahp import criterios, utilidades, calcular
from robustez import pesos_m2, elegibilidade

def exportar(out, titulo, tabela):
    tabela.to_csv(out / ('pares_' + titulo + '.csv'), index=False)
    print(titulo)
    print(tabela.round(6).to_string(index=False))

def normalizar(v):
    return v/v.sum(-1,keepdims=True)

# Distinguir pesos declarados, coeficientes equivalentes e prioridades resultantes.
def conferir(u, g):
    soma, maximo = u.sum(1), u.max(1)
    d = u/soma[:,None,:]
    i = u/maximo[:,None,:]
    efetivo = normalizar(g*soma/maximo)
    ideal = normalizar((i*g[:,None,:]).sum(2))
    equivalente = (d*efetivo[:,None,:]).sum(2)
    np.testing.assert_allclose(ideal, equivalente, rtol=0, atol=1e-12)
    return efetivo


def coeficientes_fixos(out):
    g0 = criterios(J)[1][None,:]
    u0 = utilidades(X[None,:,:])
    fixos = {'indicador':['Custo','Capacidade','Controle','Dano','Energia'],'g':g0[0]}
    for corte, k in [(80,3),(85,2)]:
        v = u0[:,:k]
        eq = conferir(v,g0)
        fixos['equivalente_'+str(corte)] = eq[0]
        for modo,den in [('D',v.sum(1)),('I',v.max(1))]:
            local = v/den[:,None,:]
            partes = local*g0[:,None,:]
            partes /= partes.sum(axis=(1,2),keepdims=True)
            fixos[modo+str(corte)+'_margem_pp'] = 100*(partes[0,0]-partes[0,1])
            print(modo,corte,partes.sum(2))
    exportar(out, 'coeficientes',pd.DataFrame(fixos))


def simular(out):
    rng=np.random.default_rng(42)
    x=np.empty((100000,4,7))
    j=np.empty((100000,3,9))
    for r in range(len(x)):
        x[r], j[r] = amostrar(rng)
    a = elegibilidade(x)
    b = a & (x[:,[0,1,3],3]>=85)
    s = a.all(1)&b[:,0]&b[:,1]&~b[:,2]
    n = s.sum()
    assert n==10843
    u = utilidades(x)
    g = pesos_m2(j)
    ind = [pesos_m2(j[:,k:k+1,:]) for k in range(3)]
    todos = {}
    for c,t in [(80,a),(85,b)]:
        us = u[s]*t[s,:,None]
        conferir(us,g[s])
        for m,modo in [('D','soma'),('I','maximo')]:
            def score(w):
                return calcular(us,t[s],w[s],modo)
            todos['AIJ_'+m,c]=normalizar(score(g))
            # AIP aritmética. Cada pessoa contribui com um vetor de soma um.
            todos['AIP_'+m,c]=np.mean([normalizar(score(gi)) for gi in ind],axis=0)
            if m=='I':
                todos['AIP_I_bruto',c]=normalizar(np.mean([score(gi) for gi in ind],axis=0))
            else:
                np.testing.assert_allclose(todos['AIP_D',c],score(np.mean(ind,axis=0)),atol=1e-12)
        # Conferência por autovetores das sínteses individuais em 109 casos por corte.
        for k,r in enumerate(np.flatnonzero(s)[::100]):
            individuais=[]
            for pessoa in range(3):
                parcelas={}
                _,p=run(x[r],'principal','continuo',j[r,[pessoa]],filtering=True,threshold=c,contributions=parcelas)
                individuais.append(normalizar(sum(v.sum()*v/v.max() for v in parcelas.values())))
            np.testing.assert_allclose(np.mean(individuais,0),todos['AIP_I',c][k*100,t[r]],rtol=0,atol=1e-12)

    mudancas={}
    linhas=[]
    for config in ['AIJ_D','AIJ_I','AIP_D','AIP_I','AIP_I_bruto']:
        p,q = todos[config,80],todos[config,85]
        antes, depois = p[:,0]-p[:,1],q[:,0]-q[:,1]
        assert min(abs(antes).min(),abs(depois).min())>1e-12
        ida, volta = (antes<0)&(depois>0),(antes>0)&(depois<0)
        mudancas[config] = ida|volta
        linhas.append([config,n,ida.sum(),volta.sum(),(ida|volta).sum(),100*(ida|volta).mean()])
    assert [r[4] for r in linhas[:3]]==[4603,1031,4168]
    exportar(out, 'cruzamento', pd.DataFrame(linhas,columns=['regra','n','A2_A1','A1_A2','total','pct']))
    d,i=mudancas['AIJ_D'],mudancas['AIJ_I']
    par = pd.DataFrame({'distributiva_inverte':d,'ideal_inverte':i})
    exportar(out, 'pareamento',par.value_counts().rename('n').reset_index())
    dif=100*(d.astype(float)-i.astype(float))
    interacao = 100*((d.astype(float)-i)-(mudancas['AIP_D'].astype(float)-mudancas['AIP_I'])).mean()
    exportar(out, 'contrastes', pd.DataFrame([{
        'n': n, 'diferenca_pp': dif.mean(), 'erro_padrao_pp': dif.std(ddof=1)/np.sqrt(n),
        'interacao_pp': interacao
    }]))
    maximos(out, u[s], g[s], todos, d, i)
    tolerancias(out, todos, mudancas)
    np.testing.assert_array_equal([d.sum(),i.sum(),(d&i).sum(),(i&~d).sum()],[4603,1031,1030,1])
    assert mudancas['AIP_I'].sum()==1200 and mudancas['AIP_I_bruto'].sum()==1030


def maximos(out, v, pesos, todos, d, i):
    # Quais máximos desaparecem e o que muda em cada parcela da síntese ideal?
    perde = v[:,2,:]>v[:,:2,:].max(1)
    assert not perde[:,[1,2,4]].any() and perde.any(1).sum()==7008
    tipo=np.array(['nenhum','custo','dano','custo e dano'])[perde[:,0].astype(int)+2*perde[:,3].astype(int)]
    antes=todos['AIJ_I',80]
    ida=i & (antes[:,1]>antes[:,0])
    volta=i & ~ida
    assert ida.sum()==1020 and volta.sum()==11
    df=pd.DataFrame({'maximo_perdido':tipo,'n':1,'inversoes_D':d,'ideal_A2_A1':ida,'ideal_A1_A2':volta})
    exportar(out, 'maximos',df.groupby('maximo_perdido').sum().reset_index())
    # Alterar só uma das referências ideais para explicar as inversões, sem mexer em g.
    delta=(v[:,0,:]-v[:,1,:])*pesos
    ant=delta/v.max(1)
    dep=delta/v[:,:2,:].max(1)
    np.testing.assert_allclose(ant[:,[1,2,4]],dep[:,[1,2,4]],rtol=0,atol=1e-12)
    assert np.array_equal((ant.sum(1)*dep.sum(1)<0),i)
    linhas=[]
    for nome,mask in [('A2_A1',ida),('A1_A2',volta)]:
        custo=(ant.sum(1)+(dep-ant)[:,0])*ant.sum(1)<0
        dano=(ant.sum(1)+(dep-ant)[:,3])*ant.sum(1)<0
        linhas.append([nome,mask.sum(),sum(mask&custo&~dano),sum(mask&~custo&dano),
                       sum(mask&custo&dano),sum(mask&~custo&~dano)])
    exportar(out, 'isolamento',pd.DataFrame(linhas,columns=['sentido','n','so_custo_basta','so_dano_basta','cada_um_basta','necessarios_juntos']))
    assert (perde[volta,0] & ~perde[volta,3]).all()
    assert (v[volta,1,0] > v[volta,0,0]).all()


def tolerancias(out, todos, mudancas):
    tabela={}
    teste=[]
    for label in ('AIJ_D','AIJ_I'):
        m80=100*(todos[label,80][:,0]-todos[label,80][:,1])
        m85=100*(todos[label,85][:,0]-todos[label,85][:,1])
        menor=np.minimum(abs(m80),abs(m85))
        tabela[label]=np.where(mudancas[label],np.where(m80>0,'A1_A2','A2_A1'),'estavel')
        for eps in [0,.1,.5,1]:
            robustas=mudancas[label] & (menor>eps)
            teste.append([label,eps,robustas.sum(),100*robustas.mean(),(menor<=eps).sum()])
    exportar(out, 'sentidos',pd.DataFrame(tabela).value_counts().rename('n').reset_index())
    exportar(out, 'margem_minima',pd.DataFrame(teste,columns=['sintese','eps_pp','inversoes','pct_total','margem_insuficiente_em_algum_corte']))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=Path(__file__).parent / "dados")
    destino = parser.parse_args().saida
    destino.mkdir(exist_ok=True, parents=True)
    coeficientes_fixos(destino)
    simular(destino)
