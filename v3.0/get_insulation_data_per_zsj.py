#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Feb 20 09:03:58 2024

Skript agreguje data o zateplenosti pre ZSJ (tieto data mame len z gridovej verzie SODB2021)
(dovod: chcela sm zateplenost zahrnut do REM2, ked z dovodu chyby vychadzali velmi 
 vysoke hodnoty. Po odstraneni chyby su hodnoty emisii nizke, tak som od toho upustila)
@author: p2993
"""

import pandas as pd
import geopandas as gpd
import os
import matplotlib.pyplot as plt

year = 2021

sodbdir = '/data/oko/SOBD2021'
semistatic = "/data/oko/krajc/New_method/inputs_semistatic"

# Typy obydli, paliv a spalovacich zariadeni ##################################
byty = ['rodinne_domy','nekonvencne_obydlia']

# Vstupy ######################################################################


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
    t.index = t.id_dom
    tsub = t[['id_dom','ID_obec', 'ID_zsj']]
    for i in ['o_okna','o_mury', 'o_strecha']:
        tc = pd.crosstab(t['id_dom'], t[i])
        tc = tc[[1]]
        tc.columns = [i]
        tsub = pd.merge(tsub, tc, left_index=True, right_index=True, how='left')

fin = tsub.groupby('ID_zsj').agg({'id_dom':'count','ID_obec':'first', 'o_okna':'sum',
                                  'o_mury':'sum','o_strecha':'sum'})    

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

    
    
