# -*- coding: utf-8 -*-
"""Carte du département de la Somme au 1er janvier 2019 — format A4 paysage :
communes (limites + noms), EPCI (couleurs), arrondissements (territoires)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from matplotlib_scalebar.scalebar import ScaleBar
import geopandas as gpd
import numpy as np
from adjustText import adjust_text

OUT_PNG = '/workspace/carte_somme_2019_a4.png'
OUT_SVG = '/workspace/carte_somme_2019_a4.svg'

com = gpd.read_file('/tmp/mapdata/somme_communes_2019.geojson')
com = com.to_crs(2154)

ARR_NAMES = {'801': 'Amiens', '802': 'Abbeville', '803': 'Montdidier', '804': 'Péronne'}
ARR_LABELS = {'801': "D'AMIENS", '802': "D'ABBEVILLE", '803': 'DE MONTDIDIER', '804': 'DE PÉRONNE'}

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
com['area_km2'] = com.area / 1e6
big_towns = {'Amiens': 6.0, 'Abbeville': 4.9, 'Albert': 4.3, 'Péronne': 4.3,
             'Ham': 4.2, 'Roye': 4.2, 'Doullens': 4.2, 'Corbie': 4.2,
             'Montdidier': 4.2, 'Gamaches': 3.5, 'Ault': 3.5,
             'Mers-les-Bains': 3.5, 'Poix-de-Picardie': 3.5, 'Nesle': 3.5,
             'Rosières-en-Santerre': 3.5, 'Flixecourt': 3.5,
             'Longpré-les-Corps-Saints': 3.2, 'Picquigny': 3.2,
             'Hornoy-le-Bourg': 3.1, 'Oisemont': 3.1, 'Conty': 3.1,
             'Domart-en-Ponthieu': 3.1, 'Bernaville': 3.1, 'Ailly-le-Haut-Clocher': 3.1,
             'Hallencourt': 3.1, 'Molliens-Dreuil': 2.9, 'Villers-Bocage': 2.9}

fig, ax = plt.subplots(figsize=(11.69, 8.27))  # A4 paysage
ax.set_facecolor('#eef3f8')

for _, row in epci.iterrows():
    gpd.GeoSeries([row.geometry], crs=epci.crs).plot(
        ax=ax, color=colors[row['CODE_EPCI']], alpha=0.75, edgecolor='none', zorder=1)

com.boundary.plot(ax=ax, color='#4a4a4a', linewidth=0.16, zorder=2)
arr_b.plot(ax=ax, color='#1a1a1a', linewidth=1.3, linestyle=(0, (5, 2.5)), zorder=4)
gpd.GeoSeries([dept], crs=com.crs).boundary.plot(ax=ax, color='black', linewidth=1.9, zorder=5)

# 5) libellés des communes (placement optimisé par adjustText)
bounds = com.total_bounds
pad = 1500
ax.set_xlim(bounds[0] - pad, bounds[2] + pad)
ax.set_ylim(bounds[1] - pad, bounds[3] + pad)

label_specs = []
for _, r in com.iterrows():
    p = r.geometry.representative_point()
    name = r['nom']
    fs = big_towns.get(name)
    if fs is None:
        fs = 2.3 if r['area_km2'] < 4 else (2.6 if r['area_km2'] < 9 else 2.9)
        weight = 'normal'
    else:
        weight = 'bold'
    label_specs.append((p.x, p.y, name, fs, weight))

labels = []
for x, y, name, fs, weight in label_specs:
    t = ax.text(x, y, name, fontsize=fs, ha='center', va='center', zorder=6,
                color='#111111', weight=weight,
                path_effects=[pe.withStroke(linewidth=fs * 0.42, foreground='white', alpha=0.9)])
    labels.append(t)

adjust_text(labels, x=[s[0] for s in label_specs], y=[s[1] for s in label_specs], ax=ax,
            force_text=(0.15, 0.35), force_static=(0.1, 0.2),
            force_explode=(0.01, 0.02), force_pull=(0.0, 0.0),
            expand=(1.1, 1.25), explode_radius='auto',
            lim=80, ensure_inside_axes=True)

# 6) libellés des arrondissements
arr_off = {'801': (0, 7000), '802': (0, 15000), '803': (0, 7000), '804': (0, 9000)}
for _, r in arr.iterrows():
    p = r.geometry.representative_point()
    dx, dy = arr_off[r['arr']]
    ax.text(p.x + dx, p.y + dy, f"ARRONDISSEMENT\n{ARR_LABELS[r['arr']]}",
            fontsize=7.5, ha='center', va='center', zorder=7, color='#1a1a1a',
            weight='bold', linespacing=1.2,
            bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#1a1a1a', lw=0.8, alpha=0.85),
            path_effects=[pe.withStroke(linewidth=1.6, foreground='white')])

# --- titre, légende, habillage --------------------------------------------------
ax.set_title("Le département de la Somme au 1er janvier 2019", fontsize=16.5,
             weight='bold', pad=10)
ax.text(0.5, 1.012, 'Communes, intercommunalités (EPCI à fiscalité propre) et arrondissements',
        transform=ax.transAxes, ha='center', va='bottom', fontsize=9, color='#333333')

handles = []
for n in order:
    code = codes[n]
    nat = natures[code]
    nat_label = {'CC': 'Comm. de communes', 'CA': "Comm. d'agglomération",
                 'CU': 'Comm. urbaine', 'METRO': 'Métropole'}.get(nat, nat)
    handles.append(mpatches.Patch(facecolor=colors[code], alpha=0.85,
                                  edgecolor='#666666', linewidth=0.4,
                                  label=f'{n}  ({nat_label})'))
handles.append(Line2D([0], [0], color='black', lw=1.9, label='Limite départementale'))
handles.append(Line2D([0], [0], color='#1a1a1a', lw=1.3, ls=(0, (5, 2.5)),
                      label="Limite d'arrondissement"))
handles.append(Line2D([0], [0], color='#4a4a4a', lw=0.5, label='Limite de commune'))

leg = ax.legend(handles=handles, loc='upper left', bbox_to_anchor=(1.005, 1.0),
                fontsize=6.6, title=f'EPCI au 1er janvier 2019  ({len(order)} EPCI)',
                title_fontsize=7.6, frameon=True, framealpha=1.0,
                edgecolor='#999999', borderpad=0.7, labelspacing=0.6,
                handlelength=1.6, handleheight=1.0)
leg.get_title().set_weight('bold')

ax.annotate('N\n↑', xy=(0.012, 0.97), xycoords='axes fraction', fontsize=9,
            ha='center', va='top', weight='bold')

sb = ScaleBar(1, units='m', location='lower right', box_alpha=0.9,
              length_fraction=0.16, height_fraction=0.012, pad=0.4,
              font_properties={'size': 7}, frameon=True, color='#222222')
ax.add_artist(sb)

fig.text(0.008, 0.010,
         "Sources : limites communales — découpage administratif OSM au 01/01/2019 (openstreetmap.fr / É. Lemoine) · "
         "périmètres EPCI 2019 — data.gouv.fr · composition des EPCI et arrondissements — INSEE, code officiel géographique 2019.\n"
         "Fond : Lambert-93. Réalisation : Vibe Code.",
         fontsize=5.8, color='#444444', ha='left', va='bottom')

ax.set_axis_off()
plt.subplots_adjust(left=0.005, right=0.76, top=0.945, bottom=0.01)
fig.savefig(OUT_PNG, dpi=300, bbox_inches=None)
fig.savefig(OUT_SVG)
print('PNG écrit :', OUT_PNG)
print('SVG écrit :', OUT_SVG)
print('EPCI :', len(order), '| communes :', len(com), '| arrondissements :', len(arr))
