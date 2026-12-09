"""Etapa 4 - Figuras do artigo (300 dpi), em resultados/figuras/.

    fig_evolucao.png        IDEB médio e gasto médio por aluno, por edição
    fig_dispersao.png       IDEB contra ln(gasto por aluno), com reta de MQO
    fig_boxplot_gasto.png   distribuição do gasto por aluno em cada edição
"""
import pandas as pd, numpy as np, matplotlib
from config import PROCESSADOS, FIGURAS
matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=pd.read_csv(PROCESSADOS / 'amostra_final.csv')
INK='#1F2937'; HUE='#1F5A96'; GRID='#E5E7EB'
plt.rcParams.update({'font.family':'DejaVu Serif','font.size':10,'axes.edgecolor':'#9CA3AF','axes.linewidth':0.8,'axes.spines.top':False,'axes.spines.right':False,'xtick.color':INK,'ytick.color':INK,'axes.labelcolor':INK})
fmt=lambda x: f'{x:,.0f}'.replace(',', '.')
anos=sorted(d.ano.unique())
# Figura 1: evolução (pequenos múltiplos)
g=d.groupby('ano').agg(ideb=('ideb','mean'),gasto=('gasto_aluno_r2023','mean'))
fig,ax=plt.subplots(1,2,figsize=(9,3.4))
for a,col,tit,f in [(ax[0],'ideb','IDEB médio (anos iniciais, rede municipal)',lambda v:f'{v:.2f}'.replace('.',',')),(ax[1],'gasto','Gasto médio por aluno (R$ de 2023)',lambda v:'R$ '+fmt(v))]:
    a.plot(g.index,g[col],color=HUE,lw=2,marker='o',ms=6,markeredgecolor='white',markeredgewidth=1.2)
    for x,y in [(g.index[0],g[col].iloc[0]),(g.index[-1],g[col].iloc[-1])]:
        a.annotate(f(y),(x,y),textcoords='offset points',xytext=(0,8),ha='center',fontsize=9,color=INK)
    a.set_title(tit,fontsize=10,loc='left',color=INK); a.set_xticks(anos); a.grid(axis='y',color=GRID,lw=0.8); a.set_axisbelow(True)
    lo,hi=g[col].min(),g[col].max(); pad=(hi-lo)*0.25; a.set_ylim(lo-pad,hi+pad*1.4)
ax[1].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v,p: fmt(v)))
ax[0].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v,p: f'{v:.1f}'.replace('.',',')))
fig.tight_layout(); fig.savefig(FIGURAS / 'fig_evolucao.png',dpi=300); plt.close(fig)
# Figura 2: dispersão
fig,a=plt.subplots(figsize=(6.5,4.2))
a.scatter(d.lngasto,d.ideb,s=12,color=HUE,alpha=0.45,edgecolor='none')
b1,b0=np.polyfit(d.lngasto,d.ideb,1); xs=np.linspace(d.lngasto.min(),d.lngasto.max(),50)
a.plot(xs,b0+b1*xs,color=INK,lw=2)
r=np.corrcoef(d.lngasto,d.ideb)[0,1]
a.text(0.02,0.96,f'Reta de MQO: IDEB = {b0:.2f} + {b1:.2f}·ln(gasto)\nr = {r:.3f}; n = {len(d)}'.replace('.',','),transform=a.transAxes,va='top',fontsize=9,color=INK)
a.set_xlabel('ln(gasto por aluno, R$ de 2023)'); a.set_ylabel('IDEB'); a.grid(color=GRID,lw=0.8); a.set_axisbelow(True)
a.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v,p: f'{v:.1f}'.replace('.',',')))
fig.tight_layout(); fig.savefig(FIGURAS / 'fig_dispersao.png',dpi=300); plt.close(fig)
print(f'Reta de MQO: IDEB = {b0:.3f} + {b1:.3f} ln(gasto); r = {r:.3f}')
# Figura 3: boxplot gasto por ano
fig,a=plt.subplots(figsize=(6.5,3.8))
data=[d[d.ano==y].gasto_aluno_r2023/1000 for y in anos]
bp=a.boxplot(data,tick_labels=[str(y) for y in anos],widths=0.5,patch_artist=True,medianprops=dict(color=INK,lw=2),boxprops=dict(facecolor='#C9DDF0',edgecolor=HUE,lw=1.2),whiskerprops=dict(color=HUE),capprops=dict(color=HUE),flierprops=dict(marker='o',markersize=3.5,markerfacecolor=HUE,markeredgecolor='none',alpha=0.6))
a.set_ylabel('Gasto por aluno (mil R$ de 2023)'); a.grid(axis='y',color=GRID,lw=0.8); a.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIGURAS / 'fig_boxplot_gasto.png',dpi=300); plt.close(fig)
print('Figuras salvas em', FIGURAS)
