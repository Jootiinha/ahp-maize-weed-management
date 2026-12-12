from pathlib import Path
import numpy as np, openpyxl, csv, matplotlib.pyplot as plt
p=Path(__file__).parent
w=openpyxl.load_workbook(p/'Coleta_AHP_ajustada.xlsx',data_only=True)
blocks=[(1,6,4),(7,7,2),(8,8,2),(9,9,2)]+[(10+6*i,15+6*i,4) for i in range(7)]
names=['Critérios','Operacional','Agronômico','Ambiental','Custo','Capacidade','Trabalho','Controle','Danos','Energia','Herbicidas']; alts=['Manual','Mecânica','Química','Robô']
M=[]
for sheet in ['Joao','Henrique','Luiz']:
 rows={int(r[0][1:]):r for r in w[sheet].values if isinstance(r[0],str) and r[0].startswith('Q') and r[0][1:].isdigit()}; assert len(rows)==51
 ms=[]
 for lo,hi,n in blocks:
  a=np.ones((n,n)); pairs=[(i,j) for i in range(n) for j in range(i+1,n)]
  for k,(i,j) in zip(range(lo,hi+1),pairs):
   _,x,y,c,f,*_=rows[k]; assert c in [x,y,'Igual'] and 1<=f<=9
   z=1 if c=='Igual' else f if c==x else 1/f; a[i,j]=z;a[j,i]=1/z
  ms.append(a)
 M.append(ms)
def eig(a):
 v,u=np.linalg.eig(a); i=np.argmax(v.real); x=np.abs(u[:,i].real); return x/x.sum(),max(0,(v[i].real-len(a))/(len(a)-1)/.9) if len(a)==4 else 0
G=[np.exp(np.mean(np.log([m[i] for m in M]),axis=0)) for i in range(11)]
def calc(ms):
 e=[eig(a) for a in ms]; c=e[0][0]; s=np.r_[c[0],c[1]*e[1][0],c[2]*e[2][0],c[3]*e[3][0]]; l=np.array([x[0] for x in e[4:]]); return c,s,l,s@l,[x[1] for x in e]
R=[calc(m) for m in M+[G]]; c,s,l,r,cr=R[-1]
print('criteria',c,'sub',s,'rank',r,'CR',np.array([x[4] for x in R]).T);print('individual', [x[3] for x in R]);print('local',l)
with open(p/'matrizes.csv','w') as f:
 out=csv.writer(f);out.writerow(['perfil','matriz','linha','coluna','valor']);
 for name,ms in zip(['P1','P2','P3','Grupo'],M+[G]):
  for label,a in zip(names,ms):
   for i,j in np.ndindex(a.shape):out.writerow([name,label,i+1,j+1,a[i,j]])
with open(p/'resultados.csv','w') as f:
 out=csv.writer(f);out.writerow(['perfil',*alts]);out.writerows([[n,*x[3]] for n,x in zip(['P1','P2','P3','Grupo'],R)])
import seaborn as sns
from matplotlib.ticker import FuncFormatter
sns.set_theme(style='whitegrid', context='paper', font='serif', font_scale=1.15)
colors=sns.color_palette('colorblind',4)
criteria=['Econômico','Operacional','Agronômico','Ambiental']
def save(fig,name):
 fig.tight_layout()
 for ext in ['pdf','png','svg']: fig.savefig(p/f'{name}.{ext}',dpi=600,bbox_inches='tight')
 plt.close(fig)
def bars(labels,values,name,ylabel,palette):
 fig,ax=plt.subplots(figsize=(5.1,3.0)); sns.barplot(x=labels,y=values*100,hue=labels,palette=palette,legend=False,ax=ax)
 for cont in ax.containers: ax.bar_label(cont,labels=[f'{v:.2f}%'.replace('.',',') for v in cont.datavalues],padding=3,fontsize=10)
 ax.set(xlabel='',ylabel=ylabel,ylim=(0,max(values)*125));sns.despine(ax=ax);save(fig,name)
bars(alts,r,'ranking','Prioridade global (%)',colors)
bars(criteria,c,'pesos','Peso do critério (%)',sns.color_palette('muted',4))
# variar peso principal e redistribuir proporcionalmente os demais
local=np.array([l[0],R[-1][1][1:3]@l[1:3]/c[1],s[3:5]@l[3:5]/c[2],s[5:7]@l[5:7]/c[3]])
xs=np.linspace(0,1,1001)
for k in range(4):
 base=(r-c[k]*local[k])/(1-c[k]); ys=xs[:,None]*local[k]+(1-xs[:,None])*base
 changes=np.where(np.diff(np.argmax(ys,axis=1))!=0)[0]; print('sens',k,[(xs[i],alts[np.argmax(ys[i])],alts[np.argmax(ys[i+1])]) for i in changes]);
 fig,ax=plt.subplots(figsize=(5.1,3.0))
 for j in range(4): sns.lineplot(x=xs*100,y=ys[:,j]*100,ax=ax,label=alts[j],color=colors[j],linestyle=['-','--','-.',':'][j],linewidth=1.8)
 ax.axvline(c[k]*100,linestyle='--',color='0.35',linewidth=1,label=f'Base: {c[k]*100:.2f}%'.replace('.',','))
 for i in changes:
  j1,j2=np.argmax(ys[i]),np.argmax(ys[i+1]); x=xs[i]*100; y=ys[i,j1]*100
  ax.scatter(x,y,color='black',s=15,zorder=5);ax.annotate(f'{x:.1f}%'.replace('.',','),(x,y),xytext=(5,8),textcoords='offset points',fontsize=9)
 ax.set(xlabel=f'Peso do critério {criteria[k].lower()} (%)',ylabel='Prioridade global (%)',xlim=(0,100));ax.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,-.23),frameon=False,fontsize=9);sns.despine(ax=ax);save(fig,f'sens{k}')
# sensitivity to uncertain robot cost, efficacy and capacity using same rule
D=np.array([[450,450,376.43,153.93],[.125,.3333,1,.1667],[24,8,2,8],[90,85,90,95],[4,10,3,3],[0,720,216,5.4],[0,0,1.1,0]])
def convert(v,benefit):
 u=v if benefit else 1/v; exponent=min(1,np.log(9)/np.log(max(u)/min(u))) if max(u)>min(u) else 1; a=np.ones((4,4))
 for i,j in np.ndindex((4,4)):
  if i<j:
   q=(u[i]/u[j])**exponent; z=1 if q==1 else max(2,min(9,int(np.floor(max(q,1/q)+.5)))); a[i,j]=z if q>=1 else 1/z;a[j,i]=1/a[i,j]
 return a
for k,vals in [(0,[153.93,176.93,450,600]),(1,[.125,.1667,.3333,1]),(3,[80,85,90,95])]:
 print('input sensitivity',k)
 for val in vals:
  v=D[k].copy();v[3]=val; a=convert(v,k in [1,3]); ll=l.copy();ll[k]=eig(a)[0];print(val,s@ll,eig(a)[1])
