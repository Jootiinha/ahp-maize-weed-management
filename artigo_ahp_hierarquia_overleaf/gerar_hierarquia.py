from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import seaborn as sns
p=Path(__file__).parent
sns.set_theme(context='paper',style='white',font='DejaVu Sans')
fig,ax=plt.subplots(figsize=(10,4.5)); ax.set(xlim=(0,10),ylim=(0,4.5));ax.axis('off')
colors=sns.color_palette('colorblind',4)
def box(x,y,w,h,label,color='#344054',fs=10):
 ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=0.025,rounding_size=0.08',facecolor=(*color,.10) if not isinstance(color,str) else '#f4f6f8',edgecolor=color,linewidth=1.1,zorder=2));ax.text(x,y,label,ha='center',va='center',fontsize=fs,zorder=3)
def line(x,y,X,Y):ax.plot([x,X],[y,Y],color='#667085',lw=.9,zorder=1)
xs=[1.25,3.75,6.25,8.75]
box(5,4.05,6.5,.65,'Objetivo: selecionar a tecnologia de manejo\nde plantas daninhas no milho',fs=11)
line(5,3.725,5,3.48);line(xs[0],3.48,xs[-1],3.48)
for i,(x,c,subs) in enumerate(zip(xs,['C1 — Econômico','C2 — Operacional','C3 — Agronômico','C4 — Ambiental'],[['S11 Custo total'],['S21 Capacidade','S22 Trabalho humano'],['S31 Eficácia de controle','S32 Danos ao milho'],['S41 Energia final','S42 Herbicidas']])):
 line(x,3.48,x,3.2);box(x,2.95,2.3,.5,c,colors[i]);line(x,2.7,x,2.4)
 box(x,2.0,2.3,.8,'\n'.join(subs),colors[i],9.5);line(x,1.6,x,1.35)
line(xs[0],1.35,xs[-1],1.35);line(5,1.35,5,1.1)
ax.text(5,.98,'Cada subcritério avalia todas as quatro alternativas',ha='center',va='center',fontsize=10)
line(5,.85,5,.74);line(xs[0],.74,xs[-1],.74)
for x,t in zip(xs,['A1 — Manual','A2 — Mecânico','A3 — Químico','A4 — Robô']):
 line(x,.74,x,.60);box(x,.34,2.3,.52,t,fs=10)
fig.subplots_adjust(left=.015,right=.985,top=.98,bottom=.02)
for ext in ['pdf','svg','png']:fig.savefig(p/f'hierarquia_ahp.{ext}',dpi=600,bbox_inches='tight',pad_inches=.05)
