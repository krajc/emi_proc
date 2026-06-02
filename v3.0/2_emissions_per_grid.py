#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Feb 20 09:03:58 2024

Emisie za byty priradi ku geometrii gridov a ich zagregovanie za gridove stvorce. 
Vysledny .gpkg subor su polygony gridov s priradenymi emisiami a priemernymi plochami za
jednotlive skupiny obydli, aj celkove. Emisie su v g/rok/grid (!!! NA ROZDIEL OD REM2 ktore su v kg/rok/grid)

@author: p2993
"""

import pandas as pd
import geopandas as gpd
import os

year = 2024
pollutants = ('SO2','NOx','PM10','PM25','bap')

# Cesty
inpdir = f"/data/oko/krajc/New_method/inputs{year}"
outdir = f"/data/oko/krajc/New_method/outputs{year}"
sodbdir = '/data/oko/SOBD2021'
semistatic = "/data/oko/krajc/New_method/inputs_semistatic"

if not os.path.exists(outdir):
    os.makedirs(outdir)

# Typy obydli, paliv a spalovacich zariadeni ##################################
byty = {'rodinne_domy':'rd','bytove_domy':'bd','nekonvencne_obydlia':'no','ostatne':'os'}

# Prevodniky (vid na konci skriptu):
fuel = { 0:'zero',2:'zero',5:'zero',6:'zero',7:'zero',1:'gas',3:'liq',4:'sol' }

# Vstupy ######################################################################



# administrativne jednotky 
alevels = gpd.read_file("/data/oko/krajc/GIS/zsj_master_2022.gpkg")
#alevels.index = alevels.ID_ZSJ
adm = alevels[['ID_ZSJ','ID_OBEC', 'NAZ_OBEC','ID_OKR', 'ID_KRJ']]
adm = adm.drop_duplicates(subset=['ID_ZSJ'])

##### Vyprodukovanie sumarnych tabuliek pre kontrolu #################

#writer = pd.ExcelWriter(f"{outdir}/Emisie_sumar.xlsx", engine='xlsxwriter')
writer = pd.ExcelWriter(f"{outdir}/Emisie_sumar_varWW.xlsx")

e = {}
for tab in byty.keys():
   # e[tab] =pd.read_csv(f'{outdir}/emisie_povodne_ef/emisie_v_{tab}.csv')
    e[tab] =pd.read_csv(f'{outdir}/emisie_v_{tab}.csv')

for spc in pollutants:
    out = pd.DataFrame(columns=['vykurovanie','tepla_voda','spolu'], index=byty )
    for tab in byty:
        out['vykurovanie'][tab] = e[tab][f'Eheat_{spc}'].sum()/1000000 # tony (BaP kg)
        out['tepla_voda'][tab] = e[tab][f'Ew_{spc}'].sum()/1000000 # tony (BaP kg)
        out['spolu'][tab] = e[tab][f'E_{spc}'].sum()/1000000 # tony (BaP kg)
    out.loc['SPOLU']  = list(out.sum())     
    out.to_excel(writer, sheet_name=spc)

writer.close()

######### Priradenie emisii ku gridu:   ####################################
# Nacitanie gridu>
g = gpd.read_file("/data/oko/SOBD2021/grid_vyber_50x50.gpkg")
g.index = g.ID_gridu_50_x_50_m.astype(int)
g.drop(columns = ['ID_gridu_50_x_50_m','OIDN', 'Shape_Length', 'Shape_Area'], inplace=True)
gg = g.copy()

agdict = {
        **dict.fromkeys(['plocha'],'mean'),
        **dict.fromkeys(['ID_zsj'],'first'),
        **dict.fromkeys(['pocet_bytov'],'count'),
        **dict.fromkeys(['Q', 'Eheat_SO2', 'Ew_SO2', 'E_SO2', 'Eheat_NOx',
       'Ew_NOx', 'E_NOx', 'Eheat_PM10', 'Ew_PM10', 'E_PM10', 'Eheat_PM25',
       'Ew_PM25', 'E_PM25', 'Eheat_bap', 'Ew_bap', 'E_bap'],'sum')
        }

for tab in byty.keys():
    ge = e[tab].groupby('id_grid').agg(agdict)
            # Premenovat stlpce aby sa odlisili obydlia
    newcols = list()
    for cname in list(ge.columns):
        newcols.append(f"{byty[tab]}_{cname}")
    ge.columns = newcols
    gg = gg.merge(ge, left_index=True, right_index=True, how='left')
gg.fillna(0.0, inplace=True)

for spc in pollutants:
    gg[f'{spc}'] = gg[f'rd_E_{spc}'] + gg[f'bd_E_{spc}'] \
                + gg[f'no_E_{spc}'] + gg[f'os_E_{spc}'] 

# Podrobne gridovane data shape (g/grid, BaP mg/grid):    
gg.to_file(f'{outdir}/gridovane_emisie.gpkg', driver='GPKG')

# Vystup v centroidoch (iba sumy emisii)
    
out = gg[['rd_E_SO2','rd_E_NOx', 'rd_E_PM10', 'rd_E_PM25', 'rd_E_bap',
          'bd_E_SO2', 'bd_E_NOx','bd_E_PM10', 'bd_E_PM25', 'bd_E_bap',
          'no_E_SO2', 'no_E_NOx','no_E_PM10', 'no_E_PM25', 'no_E_bap',
          'os_E_SO2', 'os_E_NOx','os_E_PM10', 'os_E_PM25', 'os_E_bap',
          'SO2', 'NOx', 'PM10', 'PM25', 'bap', 'geometry']].copy()
out['geometry'] = out['geometry'].centroid

out.to_file(f'{outdir}/gridovane_emisie_points.gpkg', driver='GPKG')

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

    
    
