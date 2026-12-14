# -*- coding: utf-8 -*-
"""Carte du département de la Somme au 1er janvier 2019 :
communes (limites + noms), EPCI (couleurs), arrondissements (territoires)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from matplotlib_scalebar.scalebar import ScaleBar
import geopandas as gpd
import pandas as pd
import numpy as np

OUT_PNG = '/workspace/carte_somme_2019.png'
OUT_SVG = '/workspace/carte_somme_2019.svg'

com = gpd.read_file('/tmp/mapdata/somme_communes_2019.geojson')
com = com.to_crs(2154)

ARR_NAMES = {'801': 'Amiens', '802': 'Abbeville', '803': 'Montdidier', '804': 'Péronne'}
ARR_LABELS = {'801': "D'AMIENS", '802': "D'ABBEVILLE", '803': 'DE MONTDIDIER', '804': 'DE PÉRONNE'}
com['arr_nom'] = com['arr'].map(ARR_NAMES)

# --- EPCI : dissolution et palette de couleurs --------------------------------
epci = com.dissolve(by='CODE_EPCI').reset_index()
epci['NOM_EPCI'] = epci['NOM_EPCI'].str.replace(
    r'\s*\(Combles.*\)', '', regex=True).str.replace('Villes Soeurs', 'Villes Sœurs')
order = ['CA Amiens Métropole', 'CA de la Baie de Somme', 'CC Avre Luce Noye',
         "CC de l'Est de la Somme", 'CC de la Haute Somme', 'CC du Grand Roye',
         'CC interrégionale Aumale - Blangy-sur-Bresle', 'CC Nièvre et Somme',
         'CC Ponthieu-Marquenterre', 'CC du Pays du Coquelicot',
         'CC du Territoire Nord Picardie', 'CC Terre de Picardie',
         'CC du Ternois', 'CC des Villes Sœurs', 'CC du Vimeu',
         'CC du Val de Somme', 'CC Somme Sud-Ouest']
codes = {n: epci.loc[epci['NOM_EPCI'] == n, 'CODE_EPCI'].iloc[0] for n in order}
cmap = plt.get_cmap('tab20')
colors = {codes[n]: cmap(i % 20) for i, n in enumerate(order)}
natures = epci.set_index('CODE_EPCI')['TYPE_EPCI'].to_dict()

# --- limites départementales et arrondissements --------------------------------
dept = com.union_all()
arr = com.dissolve(by='arr').reset_index()
arr_b = arr.boundary

# --- taille des libellés -------------------------------------------------------
com['area_km2'] = com.to_crs(2154).area / 1e6
big_towns = {'Amiens': 8.5, 'Abbeville': 7.0, 'Albert': 6.2, 'Péronne': 6.2,
             'Ham': 6.0, 'Roye': 6.0, 'Doullens': 6.0, 'Corbie': 6.0,
             'Montdidier': 6.0, 'Gamaches': 5.0, 'Ault': 5.0,
             'Mers-les-Bains': 5.0, 'Poix-de-Picardie': 5.0, 'Nesle': 5.0,
             'Rosières-en-Santerre': 5.0, 'Flixecourt': 5.0,
             'Longpré-les-Corps-Saints': 4.6, 'Picquigny': 4.6,
             'Hornoy-le-Bourg': 4.4, 'Oisemont': 4.4, 'Conty': 4.4,
             'Domart-en-Ponthieu': 4.4, 'Bernaville': 4.4, 'Ailly-le-Haut-Clocher': 4.4,
             'Hallencourt': 4.4, 'Molliens-Dreuil': 4.2, 'Villers-Bocage': 4.2}

fig, ax = plt.subplots(figsize=(16.54, 11.69))  # A3 paysage
ax.set_facecolor('#eef3f8')

# 1) remplissage EPCI
for _, row in epci.iterrows():
    g = gpd.GeoSeries([row.geometry], crs=epci.crs)
    g.plot(ax=ax, color=colors[row['CODE_EPCI']], alpha=0.75, edgecolor='none', zorder=1)

# 2) limites de communes
com.boundary.plot(ax=ax, color='#4a4a4a', linewidth=0.22, zorder=2)

# 3) territoire des arrondissements : limites épaisses
arr_b.plot(ax=ax, color='#1a1a1a', linewidth=1.8, linestyle=(0, (6, 3)), zorder=4)

# 4) limite départementale
dept_b = gpd.GeoSeries([dept], crs=com.crs).boundary
dept_b.plot(ax=ax, color='black', linewidth=2.6, zorder=5)

# 5) libellés des communes (placement optimisé par adjustText)
bounds = com.total_bounds
pad = 1500
ax.set_xlim(bounds[0] - pad, bounds[2] + pad)
ax.set_ylim(bounds[1] - pad, bounds[3] + pad)
xspan = ax.get_xlim()[1] - ax.get_xlim()[0]

from adjustText import adjust_text

label_specs = []
for _, r in com.iterrows():
    p = r.geometry.representative_point()
    name = r['nom']
    fs = big_towns.get(name)
    if fs is None:
        fs = 3.1 if r['area_km2'] < 4 else (3.6 if r['area_km2'] < 9 else 4.1)
        weight = 'normal'
    else:
        weight = 'bold'
    label_specs.append((p.x, p.y, name, fs, weight))

rng = np.random.default_rng(42)
labels = []
for x, y, name, fs, weight in label_specs:
    t = ax.text(x, y, name, fontsize=fs, ha='center', va='center', zorder=6,
                color='#111111', weight=weight,
                path_effects=[pe.withStroke(linewidth=fs * 0.42, foreground='white', alpha=0.9)])
    labels.append(t)

xs = [s[0] for s in label_specs]
ys = [s[1] for s in label_specs]
adjust_text(labels, x=xs, y=ys, ax=ax,
            force_text=(0.15, 0.35), force_static=(0.1, 0.2),
            force_explode=(0.01, 0.02), force_pull=(0.0, 0.0),
            expand=(1.1, 1.25), explode_radius='auto',
            lim=80, ensure_inside_axes=True)

# 6) libellés des arrondissements (au-dessus des couleurs)
arr_off = {'801': (0, 9000), '802': (0, 20000), '803': (0, 9000), '804': (0, 12000)}
for _, r in arr.iterrows():
    p = r.geometry.representative_point()
    dx, dy = arr_off[r['arr']]
    label = f"ARRONDISSEMENT\n{ARR_LABELS[r['arr']]}"
    ax.text(p.x + dx, p.y + dy, label, fontsize=11, ha='center', va='center',
            zorder=7, color='#1a1a1a', weight='bold', linespacing=1.25,
            bbox=dict(boxstyle='round,pad=0.32', fc='white', ec='#1a1a1a', lw=1.1, alpha=0.85),
            path_effects=[pe.withStroke(linewidth=2.2, foreground='white')])

# --- titre, légende, habillage --------------------------------------------------
ax.set_title("Le département de la Somme au 1er janvier 2019", fontsize=24,
             weight='bold', pad=14)
ax.text(0.5, 1.008, 'Communes, intercommunalités (EPCI à fiscalité propre) et arrondissements',
        transform=ax.transAxes, ha='center', va='bottom', fontsize=13, color='#333333')

handles = []
for n in order:
    code = codes[n]
    nat = natures[code]
    nat_label = {'CC': 'Comm. de communes', 'CA': "Comm. d'agglomération",
                 'CU': 'Comm. urbaine', 'METRO': 'Métropole'}.get(nat, nat)
    handles.append(mpatches.Patch(facecolor=colors[code], alpha=0.85,
                                  edgecolor='#666666', linewidth=0.4,
                                  label=f'{n}  ({nat_label})'))
handles.append(Line2D([0], [0], color='black', lw=2.6, label='Limite départementale'))
handles.append(Line2D([0], [0], color='#1a1a1a', lw=1.8, ls=(0, (6, 3)),
                      label="Limite d'arrondissement"))
handles.append(Line2D([0], [0], color='#4a4a4a', lw=0.5, label='Limite de commune'))

leg = ax.legend(handles=handles, loc='upper left', bbox_to_anchor=(1.005, 1.0),
                fontsize=9.2, title=f'EPCI au 1er janvier 2019  ({len(order)} EPCI)',
                title_fontsize=10.5, frameon=True, framealpha=1.0,
                edgecolor='#999999', borderpad=0.9, labelspacing=0.75)
leg.get_title().set_weight('bold')

ax.annotate('N\n↑', xy=(0.012, 0.97), xycoords='axes fraction', fontsize=13,
            ha='center', va='top', weight='bold')

sb = ScaleBar(1, units='m', location='lower right', box_alpha=0.9,
              length_fraction=0.16, height_fraction=0.012, pad=0.5,
              font_properties={'size': 10}, frameon=True, color='#222222')
ax.add_artist(sb)

fig.text(0.008, 0.012,
         "Sources : limites communales — découpage administratif OSM au 01/01/2019 (openstreetmap.fr / É. Lemoine) · "
         "périmètres EPCI 2019 — data.gouv.fr · composition des EPCI et arrondissements — INSEE, code officiel géographique 2019.\n"
         "Fond : Lambert-93. Réalisation : Vibe Code.",
         fontsize=8.2, color='#444444', ha='left', va='bottom')

ax.set_axis_off()
plt.subplots_adjust(left=0.005, right=0.775, top=0.955, bottom=0.01)
fig.savefig(OUT_PNG, dpi=300, bbox_inches=None)
fig.savefig(OUT_SVG)
print('PNG écrit :', OUT_PNG)
print('SVG écrit :', OUT_SVG)
print('EPCI :', len(order), '| communes :', len(com),
      '| arrondissements :', len(arr))
