"""Draw Fig. 2d from the prepared 2011 attribution GeoTIFF and map boundaries."""
import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import rasterio
from rasterio.warp import transform

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PathCollection
from matplotlib.colors import AsinhNorm, LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.path import Path as MplPath
from matplotlib.ticker import FuncFormatter, NullLocator


MM = 25.4
DEG = '\N{DEGREE SIGN}'
MINUS = '\N{MINUS SIGN}'
LAND = '#E8E8E8'
CMAP = LinearSegmentedColormap.from_list('blue_warm_signed', [
    (0., '#2E648A'), (.19, '#639EC0'), (.38, '#CCDDE5'), (.5, '#FBFBF9'),
    (.62, '#F0DCC8'), (.81, '#D78D61'), (1., '#B7474D')], N=2048)
CMAP.set_bad((0, 0, 0, 0))


def degree_label(value, position=None, longitude=True):
    if value == 0:
        return '0' + DEG
    return f'{abs(value):g}{DEG}' + (('E' if value > 0 else 'W') if longitude else ('N' if value > 0 else 'S'))


def count_label(value, position=None):
    text = f'{abs(value):,.0f}'
    return MINUS + text if value < 0 else text


def geometry_paths(geometry):
    if geometry['type'] not in ('Polygon', 'MultiPolygon'):
        raise ValueError('Expected polygon geometry')
    polygons = [geometry['coordinates']] if geometry['type'] == 'Polygon' else geometry['coordinates']
    for polygon in polygons:
        vertices = []
        codes = []
        for ring in polygon:
            a = np.asarray(ring, float)
            assert a.ndim == 2 and a.shape[1] == 2 and len(a) >= 4 and np.array_equal(a[0], a[-1])
            vertices.extend(a)
            codes.extend([MplPath.MOVETO] + [MplPath.LINETO] * (len(a) - 2) + [MplPath.CLOSEPOLY])
        yield MplPath(np.asarray(vertices), np.asarray(codes, dtype=np.uint8))


def distance_from_start(lon, lat, lon0):
    # AEQD radial distances use the WGS84 geodesic through GDAL/PROJ.
    target = rasterio.crs.CRS.from_string(f'+proj=aeqd +lat_0={lat} +lon_0={lon0} +datum=WGS84 +units=m +no_defs')
    x, y = transform('EPSG:4326', target, [lon], [lat])
    return float(np.hypot(x[0], y[0]))


def scale_endpoint(distance_m, lat, lon0):
    low, high = lon0, lon0 + 25
    for _ in range(60):
        middle = (low + high) / 2
        if distance_from_start(middle, lat, lon0) < distance_m:
            low = middle
        else:
            high = middle
    result = (low + high) / 2
    assert abs(distance_from_start(result, lat, lon0) - distance_m) < .01
    return result


def draw_scale(ax):
    lat, start, distance = -33.5, -19.5, 1000000
    middle = scale_endpoint(distance / 2, lat, start)
    end = scale_endpoint(distance, lat, start)
    height = .65
    for left, right, colour in [(start, middle, '#2A2E31'), (middle, end, 'white')]:
        ax.add_patch(Rectangle((left, lat-height/2), right-left, height, facecolor=colour,
            edgecolor='#2A2E31', linewidth=.35, zorder=8))
    for x, label in [(start, '0'), (middle, '500'), (end, '1,000 km')]:
        ax.text(x, lat-1.1, label, ha='center', va='top', fontsize=5.6, color='#24292D', zorder=9)


def setup_map(ax):
    ax.set_xlim(-25, 110);ax.set_ylim(-40, 40);ax.set_aspect('equal', adjustable='box')
    ax.set_facecolor('white')
    ax.set_xticks([-25, 0, 25, 50, 75, 100]);ax.set_yticks([-40, -20, 0, 20, 40])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:degree_label(x,p,True)))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y,p:degree_label(y,p,False)))
    ax.tick_params(axis='both', labelsize=6.2, width=.35, length=2, pad=1.8, colors='#32383D')
    for spine in ax.spines.values():
        spine.set_visible(True);spine.set_linewidth(.4);spine.set_edgecolor('#6D7377')
    ax.grid(False)


def shapes(ax,features,outline=False,zorder=1):
    paths=[p for f in features for p in geometry_paths(f['geometry'])]
    ax.add_collection(PathCollection(paths,facecolors='none' if outline else LAND,
        edgecolors='white',linewidths=.27 if outline else .2,zorder=zorder))


def check_layout(fig, ax, cax):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in fig.findobj(matplotlib.text.Text):
        if not text.get_visible() or not text.get_text().strip():
            continue
        box = text.get_window_extent(renderer)
        assert box.x0 >= -1 and box.y0 >= -1 and box.x1 <= fig.bbox.x1+1 and box.y1 <= fig.bbox.y1+1, text.get_text()
        assert text.get_fontsize() >= 5
    for panel in (ax, cax):
        for labels in (panel.get_xticklabels(), panel.get_yticklabels()):
            boxes = [t.get_window_extent(renderer) for t in labels if t.get_visible() and t.get_text()]
            assert not any(b.overlaps(prev) for i, b in enumerate(boxes) for prev in boxes[:i])


def read_inputs(root):
    rate_path = root / '01_data' / 'pixel_additional_nonattainment_per100000.tif'
    with rasterio.open(rate_path) as ds:
        tags = ds.tags()
        if tags.get('year') != '2011' or tags.get('coefficient_model') != 'M0_original_full' or ds.descriptions[0] != 'point':
            raise ValueError(f'Expected the 2011 M0 point-estimate rate raster: {rate_path}')
        if ds.crs is None or ds.crs.to_epsg() != 4326 or (ds.transform.a, ds.transform.b, ds.transform.d, ds.transform.e) != (.5, 0., 0., -.5):
            raise ValueError(f'Expected north-up WGS84 pixels on the 0.5-degree grid: {rate_path}')
        rate = ds.read(1, masked=True)
        bounds = ds.bounds
    if not rate.count() or not np.isfinite(rate.compressed()).all():
        raise ValueError(f'Expected finite rate values outside the raster NoData mask: {rate_path}')
    context = json.loads((root / '01_input' / 'map_context.geojson').read_text(encoding='utf-8'))['features']
    study = json.loads((root / '01_input' / 'map_study32.geojson').read_text(encoding='utf-8'))['features']
    names = {f['properties']['country'] for f in study}
    if len(names) != 32 or 'Chad' not in names or 'Comoros' in names:
        raise ValueError('The study boundaries do not match the final 32-country domain.')
    return rate, bounds, context, study


def plot(rate, bounds, context, study, out):
    limit=float(np.ceil(max(abs(float(rate.min())),abs(float(rate.max())))/1000)*1000)
    norm=AsinhNorm(linear_width=100,vmin=-limit,vmax=limit)
    plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Helvetica','DejaVu Sans'],
        'font.size':7,'pdf.fonttype':42,'pdf.use14corefonts':False,'axes.linewidth':.5,
        'figure.facecolor':'white','savefig.facecolor':'white','axes.unicode_minus':True})
    width,height=183.,113.
    fig=plt.figure(figsize=(width/MM,height/MM),dpi=150)
    ax=fig.add_axes([11/width,8/height,169/width,(169*80/135)/height]);setup_map(ax)
    shapes(ax,context);shapes(ax,study,zorder=2)
    artist=ax.imshow(rate,extent=[bounds.left,bounds.right,bounds.bottom,bounds.top],origin='upper',
        interpolation='nearest',resample=False,rasterized=True,cmap=CMAP,norm=norm,zorder=3)
    shapes(ax,study,outline=True,zorder=4)
    ax.text(.012,.976,'d',transform=ax.transAxes,fontsize=9,fontweight='bold',va='top')
    cax=ax.inset_axes([.555,.082,.400,.030])
    ticks=[-limit,-1000,0,1000,limit]
    bar=fig.colorbar(artist,cax=cax,orientation='horizontal',ticks=ticks)
    bar.ax.xaxis.set_major_formatter(FuncFormatter(count_label));bar.ax.xaxis.set_minor_locator(NullLocator())
    bar.ax.tick_params(labelsize=5.7,length=1.5,width=.35,pad=1.5);bar.outline.set_linewidth(.35)
    cax.set_title('Additional MDD-C non-attainment in 2011\n(per 100,000 children)',loc='left',fontsize=6.5,pad=4)
    ax.text(.555,.018,'Asinh colour scale',transform=ax.transAxes,fontsize=5.4,va='center')
    draw_scale(ax)
    check_layout(fig, ax, cax)
    assert sum('2011' in text.get_text() for text in fig.findobj(matplotlib.text.Text)) == 1
    out.mkdir(parents=True, exist_ok=True)
    stem = out / 'Fig2d_2011_year_in_legend'
    fig.savefig(stem.with_suffix('.pdf'),dpi=600,metadata={'Title':'Fig. 2d | 2011 population-based non-attainment rate using M0'})
    fig.savefig(stem.with_suffix('.png'),dpi=600)
    plt.close(fig)
    return stem


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path,
                        help='Data directory containing 01_data/ and 01_input/.')
    parser.add_argument('--output-dir', type=Path, default=Path(__file__).resolve().parent / 'output',
                        help='Directory for the PDF and 600-dpi PNG.')
    args = parser.parse_args()
    rate, bounds, context, study = read_inputs(args.root)
    stem = plot(rate, bounds, context, study, args.output_dir)
    print(f'Rendered Fig. 2d from {rate.count():,} valid pixels: {stem.resolve()}')


if __name__ == '__main__':
    main()
