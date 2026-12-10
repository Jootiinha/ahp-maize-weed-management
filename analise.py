from pathlib import Path
import csv, math
import numpy as np
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
ENTRADA=P/'dados'/'criterios.csv'
SAIDAS=P/'saidas'
D=np.array([[450,450,376.43,153.93],[.125,.3333,1,.1667],[24,8,2,8],[90,85,90,95],[4,10,3,3],[0,720,216,5.4],[0,0,1.1,0]])
labels=['Custo','Capacidade','Trabalho','Controle','Danos','Energia','Herbicidas']; alts=['Manual','Mecânica','Química','Robô']
def matrix(n, ratios):
 a=np.ones((n,n))
 for (i,j),z in zip(((i,j) for i in range(n) for j in range(i+1,n)),ratios):a[i,j]=z;a[j,i]=1/z
 return a
def convert(v,k):
 if k in [5,6]:
  unique=sorted(set(v)); u=np.array([9**((len(unique)-1-unique.index(x))/max(1,len(unique)-1)) for x in v])
 else:
  u=v if k in [1,3] else 1/v
  span=max(u)/min(u)
  if span>9:u=u**(math.log(9)/math.log(span))
 ratios=[]
 for i in range(4):
  for j in range(i+1,4):
   q=max(u[i],u[j])/min(u[i],u[j]); z=1 if v[i]==v[j] else max(2,min(9,int(q+.5)));ratios.append(z if u[i]>=u[j] else 1/z)
 return matrix(4,ratios)
def eig(a):
 e,v=np.linalg.eig(a);i=e.real.argmax();p=abs(v[:,i].real);return p/p.sum(),max(0,(e[i].real-4)/2.7) if len(a)==4 else 0
with ENTRADA.open(newline='') as f:
 rows=list(csv.DictReader(f))
M=[]
for n in ['P1','P2','P3']:
 q=[float(r['razao_A_B']) for r in rows if r['perfil']==n];assert len(q)==9
 M.append([matrix(4,q[:6])]+[matrix(2,[x]) for x in q[6:]]+[convert(v,k) for k,v in enumerate(D)])
G=[np.exp(np.mean(np.log([m[i] for m in M]),axis=0)) for i in range(11)]
def calc(ms):
 e=[eig(a) for a in ms];c=e[0][0];g=np.r_[c[0],c[1]*e[1][0],c[2]*e[2][0],c[3]*e[3][0]];l=np.array([x[0] for x in e[4:]]);return c,g,l,g@l,[x[1] for x in e]
R=[calc(m) for m in M+[G]];c,g,l,r,cr=R[-1]
SAIDAS.mkdir(exist_ok=True)
with open(SAIDAS/'resultados.csv','w') as f:
 o=csv.writer(f);o.writerow(['perfil',*alts]);o.writerows([[n,*x[3]] for n,x in zip(['P1','P2','P3','Grupo'],R)])
with open(SAIDAS/'matrizes.csv','w') as f:
 o=csv.writer(f);o.writerow(['perfil','matriz','linha','coluna','valor']);
 for n,ms in zip(['P1','P2','P3','Grupo'],M+[G]):
  for label,a in zip(['Critérios','Operacional','Agronômico','Ambiental']+labels,ms):
   for i,j in np.ndindex(a.shape):o.writerow([n,label,i+1,j+1,a[i,j]])
print('Ranking:',dict(zip(alts,r)));print('RC máxima:',max(max(x[4]) for x in R))
for name,lab,val in [('ranking',alts,r),('pesos',['Custo','Operacional','Agronômico','Ambiental'],c)]:
 plt.figure(figsize=(7,3.3));plt.bar(lab,val*100);plt.ylabel('Prioridade (%)');plt.tight_layout();plt.savefig(SAIDAS/f'{name}.png',dpi=200);plt.close()
local=np.array([l[0],g[1:3]@l[1:3]/c[1],g[3:5]@l[3:5]/c[2],g[5:7]@l[5:7]/c[3]])
xs=np.linspace(0,1,1001)
for k in range(4):
 base=(r-c[k]*local[k])/(1-c[k]);ys=xs[:,None]*local[k]+(1-xs[:,None])*base
 plt.figure(figsize=(7,3.3))
 for j in range(4):plt.plot(xs*100,ys[:,j]*100,label=alts[j])
 plt.axvline(c[k]*100,linestyle='--');plt.xlabel('Peso do critério (%)');plt.ylabel('Prioridade (%)');plt.legend();plt.tight_layout();plt.savefig(SAIDAS/f'sens{k}.png',dpi=200);plt.close()
for k,vals in [(0,[153.93,176.93,450,600]),(1,[.125,.1667,.3333,1]),(3,[80,85,90,95])]:
 for val in vals:
  v=D[k].copy();v[3]=val;ll=l.copy();ll[k]=eig(convert(v,k))[0];print('Sensibilidade',labels[k],val,g@ll)
