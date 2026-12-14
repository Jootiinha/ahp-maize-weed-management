import matplotlib.pyplot as plt,seaborn as sns,pandas as pd
from pathlib import Path
sns.set_theme(context='paper',style='whitegrid');p=Path(__file__).parent
fig,ax=plt.subplots(figsize=(10,3.4));ax.axis('off');ax.set(xlim=(0,1),ylim=(0,1));
for i,(title,alts,res) in enumerate([('Principal','Manual • Mecânico • Robô','Energia'),('Ampliado','Manual • Mecânico • Químico • Robô','Energia + herbicidas')]):
 x=.25+i*.5
 for y,t in [( .92,title),(.72,'Selecionar tecnologia'),(.49,'Custo | Capacidade | Controle e dano'),(.31,'Recursos: '+res),(.10,alts)]:
  ax.text(x,y,t,ha='center',va='center',bbox=dict(boxstyle='round,pad=.4',fc='white',ec='#64748b'),fontsize=10)
 for y,z in [(.85,.79),(.65,.56),(.42,.38),(.24,.17)]:ax.annotate('',(x,z),(x,y),arrowprops=dict(arrowstyle='->',color='#64748b'))
fig.savefig(p/'hierarquia.pdf',bbox_inches='tight');plt.close(fig)
d=pd.read_csv(p/'teste/ranking.csv');d=d[(d.perfil=='Grupo')&d.sem_trabalho&~d.sem_recursos];d=d.copy();d.prioridade*=100
for sc,g in d.groupby('cenario'):
 fig,ax=plt.subplots(figsize=(5,3));sns.barplot(data=g,x='alternativa',y='prioridade',hue='metodo',ax=ax,palette='colorblind');
 for c in ax.containers:ax.bar_label(c,fmt='%.1f',fontsize=7,padding=2)
 ax.set(xlabel='',ylabel='Prioridade (%)',ylim=(0,50));fig.tight_layout();fig.savefig(p/f'ranking_{sc}.pdf');plt.close(fig)
