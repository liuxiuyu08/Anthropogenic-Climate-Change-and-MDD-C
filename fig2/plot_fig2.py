"""Draw Fig. 2a-c from the archived, country-level source table."""
import argparse
import hashlib
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from PIL import Image

matplotlib.use('Agg')
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
FIGURES = ROOT / 'output'
CFG = dict(figure_width_mm=183, figure_height_mm=116.8, bar_height=.378,
           positive_colour='#E58A4B', negative_colour='#477DAF',
           AP_left_limit_percent=-30, png_dpi=600)
POS=CFG['positive_colour'];NEG=CFG['negative_colour']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_text(fig):
    fig.canvas.draw();renderer=fig.canvas.get_renderer()
    for text in fig.findobj(matplotlib.text.Text):
        if not text.get_visible() or not text.get_text().strip():continue
        box=text.get_window_extent(renderer)
        if box.x0<-1 or box.y0<-1 or box.x1>fig.bbox.width+1 or box.y1>fig.bbox.height+1:
            raise ValueError('Text outside canvas: '+text.get_text())
    for ax in fig.axes:
        for labels in (ax.get_xticklabels(),ax.get_yticklabels()):
            boxes=[t.get_window_extent(renderer) for t in labels if t.get_visible() and t.get_text()]
            for i,box in enumerate(boxes):
                for previous in boxes[:i]:
                    if box.overlaps(previous):raise ValueError('Overlapping axis labels')


def export(fig,name):
    check_text(fig)
    stem=FIGURES/name
    fig.savefig(stem.with_suffix('.pdf'),metadata={'Title':name,'Creator':'Python / Matplotlib'})
    fig.savefig(stem.with_suffix('.png'),dpi=CFG['png_dpi'])
    plt.close(fig)
    assert b'/FontFile2' in stem.with_suffix('.pdf').read_bytes()
    with Image.open(stem.with_suffix('.png')) as im:
        pixels=list(im.size);nonwhite=float(np.mean(np.min(np.asarray(im.convert('RGB')),axis=2)<245))
        assert nonwhite>.005
    return dict(name=name,text_and_axis_labels_checked=True,PDF_TrueType_embedded=True,
        PNG_pixels=pixels,PNG_nonwhite_fraction=nonwhite,PDF_sha256=sha(stem.with_suffix('.pdf')),
        PNG_sha256=sha(stem.with_suffix('.png')))


def forest(a):
    y=np.arange(len(a));observed=a.observed_attainment_percent.to_numpy()
    delta=a.delta_median_pp.to_numpy();low=a.delta_ci_low_pp.to_numpy();high=a.delta_ci_high_pp.to_numpy()
    ap=a.AP_median_percent.to_numpy();aplow=a.AP_ci_low_percent.to_numpy();aphigh=a.AP_ci_high_percent.to_numpy()
    fig,(ax,bx,cx)=plt.subplots(1,3,figsize=(CFG['figure_width_mm']/25.4,CFG['figure_height_mm']/25.4),
        sharey=True,gridspec_kw={'width_ratios':[1.9,2.75,3.05],'wspace':.10})
    fig.subplots_adjust(left=.185,right=.992,bottom=15.768/CFG['figure_height_mm'],top=1-5/CFG['figure_height_mm'])
    a_bars=ax.barh(y,observed,height=CFG['bar_height'],color='#9A9A9A',alpha=.82,linewidth=0)
    ax.set_xlabel('Observed MDD-C\nattainment (%)',labelpad=5)
    labels=ax.set_yticks(y,a.country_name.to_list())
    ax.get_yticklabels()[0].set_fontweight('bold')
    ax.set_ylim(len(a)-.4,-.65)
    upper=max(45,np.ceil(observed.max()/15)*15)
    ax.set_xlim(0,upper);ax.set_xticks(np.arange(0,upper+.1,15))
    bcolours=np.where(delta>=0,POS,NEG)
    bx.axvline(0,color='#555555',linestyle=(0,(3,2)),linewidth=.7,zorder=1)
    b_containers=[]
    for i in y:
        bx.plot([0,delta[i]],[i,i],color=bcolours[i],linewidth=1.15,zorder=2)
        artist=bx.errorbar(delta[i],i,xerr=[[delta[i]-low[i]],[high[i]-delta[i]]],fmt='o',markersize=3.4,
            markerfacecolor=bcolours[i],markeredgecolor=bcolours[i],ecolor=bcolours[i],
            elinewidth=.75,capsize=1.4,capthick=.75,zorder=3)
        b_containers.append(artist)
    span=high.max()-low.min()
    blo=1.5*np.floor((min(low.min(),0)-.05*span)/1.5)
    bhi=1.5*np.ceil((max(high.max(),0)+.05*span)/1.5)
    bx.set_xlim(blo,bhi);bx.set_xticks(np.arange(blo,bhi+.1,1.5))
    bx.set_xlabel('Attributable difference in MDD-C\nnon-attainment (percentage points)',labelpad=5)
    ccolours=np.where(ap>=0,POS,NEG);left=CFG['AP_left_limit_percent']
    cx.axvline(0,color='#555555',linestyle=(0,(3,2)),linewidth=.7,zorder=1)
    c_bars=cx.barh(y,np.maximum(ap,left),height=CFG['bar_height'],color=ccolours,alpha=.68,linewidth=0,zorder=2)
    for i in y:
        if aphigh[i]>=left:
            cx.plot([max(aplow[i],left),aphigh[i]],[i,i],color=ccolours[i],linewidth=.8,zorder=3)
            for endpoint in (aplow[i],aphigh[i]):
                if endpoint>=left:cx.plot(endpoint,i,marker='|',markersize=2.8,markeredgewidth=.8,color=ccolours[i],zorder=3)
        if aplow[i]<left:
            cx.annotate('',xy=(left,i),xytext=(left+2.1,i),arrowprops={'arrowstyle':'-|>',
                'color':ccolours[i],'lw':.8,'mutation_scale':7,'shrinkA':0,'shrinkB':0},zorder=4)
    cx.set_xlim(left,max(35,aphigh.max()+2));cx.set_xticks([-30,-15,0,15,30])
    cx.set_xlabel('Attributable proportion (%)',labelpad=5)
    for letter,panel in zip('abc',(ax,bx,cx)):
        panel.text(-.08,1.015,letter,transform=panel.transAxes,fontsize=8.5,fontweight='bold',va='bottom',ha='left')
        panel.spines[['top','right']].set_visible(False)
        panel.spines['bottom'].set_linewidth(.65)
        panel.axhline(.5,color='#D2D2D2',linewidth=.6,zorder=0)
    for panel in (bx,cx):panel.spines['left'].set_visible(False);panel.tick_params(axis='y',length=0)
    for i in y:
        np.testing.assert_allclose(a_bars[i].get_width(),observed[i],rtol=0,atol=1e-13)
        np.testing.assert_allclose(np.asarray(b_containers[i].lines[0].get_xdata(),float),[delta[i]],rtol=0,atol=1e-13)
        np.testing.assert_allclose(b_containers[i].lines[2][0].get_segments()[0][:,0],[low[i],high[i]],rtol=0,atol=1e-12)
        np.testing.assert_allclose(c_bars[i].get_width(),max(ap[i],left),rtol=0,atol=1e-13)
    result=export(fig,'Fig2_abc_survey_sample')
    result.update(countries=32,rows_including_total=33,b_centres='bootstrap/Monte Carlo medians',
        c_centres='bootstrap medians',a_baseline='record equal observed proportion',
        AP_display_min=left,AP_below_display=a.loc[a.AP_median_percent.lt(left),'country_name'].to_list(),
        AP_intervals_below_display=a.loc[a.AP_ci_low_percent.lt(left),'country_name'].to_list())
    return result


COLUMNS = ['plot_order', 'country_name', 'observed_attainment_percent',
           'delta_median_pp', 'delta_ci_low_pp', 'delta_ci_high_pp',
           'AP_median_percent', 'AP_ci_low_percent', 'AP_ci_high_percent']


def read_plot_table(path):
    a = pd.read_csv(path, usecols=COLUMNS, float_precision='round_trip',
                    dtype={'plot_order': int, 'country_name': str}).sort_values('plot_order')
    if (a.plot_order.tolist() != list(range(33)) or a.country_name.isna().any()
            or not a.country_name.is_unique or a.iloc[0].country_name != 'Total'):
        raise ValueError('Expected a Total row followed by 32 uniquely named countries.')
    if not np.isfinite(a[COLUMNS[2:]].to_numpy(float)).all():
        raise ValueError('All plotted values must be finite.')
    if not a.observed_attainment_percent.between(0, 100).all():
        raise ValueError('Observed attainment must be a percentage between 0 and 100.')
    for centre, low, high in (('delta_median_pp', 'delta_ci_low_pp', 'delta_ci_high_pp'),
                               ('AP_median_percent', 'AP_ci_low_percent', 'AP_ci_high_percent')):
        if not a[centre].between(a[low], a[high]).all():
            raise ValueError(f'Interval endpoints do not bracket {centre}.')
    return a


def main():
    global FIGURES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT / 'Fig2_abc_plot_data.csv')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'output')
    args = parser.parse_args()
    a = read_plot_table(args.input)
    FIGURES = args.output_dir
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Helvetica','DejaVu Sans'],
        'font.size':7,'axes.labelsize':7,'xtick.labelsize':6.5,'ytick.labelsize':6.5,
        'axes.linewidth':.65,'xtick.major.width':.6,'ytick.major.width':.6,
        'xtick.major.size':3,'ytick.major.size':3,'pdf.fonttype':42,'ps.fonttype':42,'hatch.linewidth':.18})
    result = forest(a)
    print(f"Rendered {result['rows_including_total']} rows in {FIGURES.resolve()}")


if __name__ == '__main__':
    main()
