#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Feb 20 09:03:58 2024


@author: p2993
"""

import pandas as pd
import geopandas as gpd
import os
import matplotlib.pyplot as plt

year = 2021
pollutants = ('SO2','NOx','PM10','PM25','bap')

# Cesty
inpdir = f"/data/oko/krajc/New_method/inputs{year}"
outdir = f"/data/oko/krajc/New_method/outputs{year}"
sodbdir = '/data/oko/SOBD2021'
semistatic = "/data/oko/krajc/New_method/inputs_semistatic"

# Typy obydli, paliv a spalovacich zariadeni ##################################
byty = ['rodinne_domy','bytove_domy','nekonvencne_obydlia','ostatne']

# Vstupy ######################################################################

# Nacitanie gridu>
g = gpd.read_file(f'{outdir}/gridovane_emisie.gpkg')  # jednotky: g/grid (mg/grid)
# rozdelenie na jednotlive skupiny, kvoli porovnaniu s REM2:
grd = g[['ID_gridu_50_x_50_m', 'rd_plocha', 'rd_ID_zsj', 'rd_pocet_bytov',
     'rd_E_SO2', 'rd_E_NOx',  'rd_E_PM10','rd_E_PM25', 'rd_E_bap']]
gbd = g[['bd_plocha', 'bd_ID_zsj', 'bd_pocet_bytov',
     'bd_E_SO2', 'bd_E_NOx',  'bd_E_PM10','bd_E_PM25', 'bd_E_bap']]
gno = g[['no_plocha', 'no_ID_zsj', 'no_pocet_bytov',
     'no_E_SO2', 'no_E_NOx',  'no_E_PM10','no_E_PM25', 'no_E_bap']]
gos = g[['os_plocha', 'os_ID_zsj', 'os_pocet_bytov',
     'os_E_SO2', 'os_E_NOx',  'os_E_PM10','os_E_PM25', 'os_E_bap']]

maxx = g[g.bap > 200000].sort_values(by='bap', ascending=False)

cols = ['id_obec','id_zsj','id_grid','id_dom','plocha','typ_kur','zdroj_en','vek','o_okna','o_mury','o_strecha']
    
csvdir = f'{sodbdir}/SHMU_data'
for tab in byty:
    print(f'Working on {tab}...\n')
    t = pd.read_csv(f"{csvdir}/{tab}.csv", delimiter=';',header=None)
    t.drop_duplicates(inplace=True)
    t.columns = cols
    t['ID_obec'] = t.id_obec.apply(lambda x: int(x[6:])) 
    t['ID_zsj'] = t.id_zsj.apply(lambda x: int(x[6:]))
    t = t.drop(columns=['id_obec','id_zsj']) 
    print(f"Maximalna plocha: {t.plocha.max()}\n")
    
# Nacitanie REM_v2 vystupov:
eall = {}
for houses in ('fh', 'nfh'):
    pth2 = "/data/oko/krajc/dbase_calpuff/source_arb"
    kraje = {'bb':6, 'ba':1, 'tt':2, 'tn':3, 'nr':4, 'za':5, 'pe':7, 'ke':8}
    e = []
    for kraj in kraje.keys():
        e.append(gpd.read_file(f'{pth2}/{kraj}_{houses}_allspc.gpkg'))
    
    eall[houses] = pd.concat(e)

# Porovnanie:
for spc in pollutants:
    print(f"{spc} - sum:\n")   
    print(f"REM2 fh {eall['fh'][spc].sum()/1000}\nREM2 nfh {eall['nfh'][spc].sum()/1000}\n")
    grdsum = grd[f'rd_E_{spc}'].sum()/1000000
    gbdsum = gbd[f'bd_E_{spc}'].sum()/1000000
    gnosum = gno[f'no_E_{spc}'].sum()/1000000
    gossum = gos[f'os_E_{spc}'].sum()/1000000
    print(f"REM3 fh {grdsum}\nREM3 nfh {gbdsum}\nREM3 no {gnosum}\nREM3 os {gossum}\n\n")
    
for spc in pollutants:
    print(f"{spc} - max:\n")   
    print(f"REM2 fh {eall['fh'][spc].max()}\nREM2 nfh {eall['nfh'][spc].max()}\n")
    grdsum = grd[f'rd_E_{spc}'].max()/1000
    gbdsum = gbd[f'bd_E_{spc}'].max()/1000
    gnosum = gno[f'no_E_{spc}'].max()/1000
    gossum = gos[f'os_E_{spc}'].max()/1000
    print(f"REM3 fh {grdsum}\nREM3 nfh {gbdsum}\nREM3 no {gnosum}\nREM3 os {gossum}\n\n")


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

    
    
