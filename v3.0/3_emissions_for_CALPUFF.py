#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Feb 20 09:03:58 2024

Vytvori subor pre CALPUFF s centroidmi gridov pre jednotlive skupiny obydli, s priradenou 
nadmorskou vyskou a suradnicami v LCC. (Vyska budov sa bude priradovat plosne pri produkcii volemarb.dat)
Emisie su prevedene na kg/rok (g/rok pre BaP), tak ako v pripade REM2
@author: p2993
"""

import pandas as pd
import geopandas as gpd
import os
#import rioxarray
import rasterio


year = 2024
pollutants = ('SO2','NOx','PM10','PM25','bap')
# Typy obydli ##################################
byty = {'rodinne_domy':'rd','bytove_domy':'bd','nekonvencne_obydlia':'no','ostatne':'os'}
crsLCC = {
 'proj': 'lcc',
 'lat_1': 48.75,
 'lat_2': 49,
 'lat_0': 47.7,
 'lon_0': 19.5,
 'x_0': 200000,
 'y_0': 0,
 'ellps': 'WGS84',
 'units': 'm',
 'no_defs': True
 }
# Cesty
inpdir = f"/data/oko/krajc/New_method/outputs{year}"
outdir = "/data/oko/krajc/dbase_calpuff/source_arb"

# Subor s modelovym terenom:
terfile = "/data/oko/krajc/dbase_calpuff/geodat/elevationSK_250.tif"
#ter = rioxarray.open_rasterio(terfile)
ter = rasterio.open(terfile)

# Nacitanie gridu>
g = gpd.read_file(f'{inpdir}/gridovane_emisie_points.gpkg')  # jednotky: g/grid (mg/grid)
g.index = g.ID_gridu_50_x_50_m
del g['ID_gridu_50_x_50_m']
# Transform. do LCC
gc = g.to_crs(crsLCC)

# Nasamplovanie nadm. vysky:
gc['x'] = gc.geometry.x
gc['y'] = gc.geometry.y
coord_list = [(x, y) for x, y in zip(gc.x, gc.y)]
gc['elev'] = [x[0] for x in ter.sample(coord_list)]
#gc['elev'] = list(map(lambda px,py:float(ter.interp(x=px, y=py, method='nearest')), gc.x, gc.y))
# Premena na kg/g
for spc in pollutants:
    for h in byty.values():
        gc[f'{h}_E_{spc}'] = gc[f'{h}_E_{spc}']/1000
        
# rozdelenie na jednotlive skupiny:
for h in byty.values():
    print(f'Working on {h} ...\n')
    gh = gc[['geometry','x','y','elev', f'{h}_E_SO2', f'{h}_E_NOx',  f'{h}_E_PM10',f'{h}_E_PM25', f'{h}_E_bap']]
    gh = gh[gh[f'{h}_E_PM10'] > 0]
    gh.to_file(f'{outdir}/rem3_{year}_{h}.gpkg', driver='GPKG')




'''
kód	typ kúrenia
0	nezistený
1	ústredné kúrenie diaľkové
2	ústredné kúrenie lokálne
3	etážové kúrenie
4	samostatné vykurovacie teleso
5	iný
6	bez kúrenia
----------------------------------
kód	zdroj energie používaný na vykurovanie
0	nezistený
1	plyn
2	elektrina
3	kvapalné palivo
4	pevné palivo
5	solárna energia
6	iný
7	žiadny
----------------------------------
kód	odnova domu - okná/obvodový plášť/strecha
0	nezistený
1	áno
2	nie
-----------------------------------
kód	Obdobie výstavby
0	nezistené
1	pred rokom 1919
2	1919 - 1945
3	1946 - 1960
4	1961 - 1980
6	1981 - 2000
8	2001 - 2010
10	2011 - 2015
11	2016 a neskôr
'''

    
    
