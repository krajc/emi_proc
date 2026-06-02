#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Feb 20 09:03:58 2024
Vypocet emisii jednotlivych bytov. Vahovane emisne faktory pre jednotlive 
paliva (tuhe, kvapalne a plyn) pre jednotlive kraje sa pocitaju v predch. skripte,
pricom sa zadava aj pomer nominalneho a nizkeho vykonu a pomer sucheho a mokreho dreva. 

10.3.2025: Skript bol modifikovany pre rodinne domy a nekonvencne obydlia s plochou 
nizsou ako parameter small. 

@author: p2993
"""

import pandas as pd
import geopandas as gpd
import os
import numpy as np

year = 2024
pollutants = ('SO2','NOx','PM10','PM25','bap')

# Cesty
inpdir = f"/data/oko/krajc/New_method/inputs{year}"
outdir = f"/data/oko/krajc/New_method/outputs{year}"
sodbdir = '/data/oko/SOBD2021'
semistatic = "/data/oko/krajc/New_method/inputs_semistatic"
efactors = f'{semistatic}/EF_po_krajoch_varWW.xlsx'

if not os.path.exists(outdir):
    os.makedirs(outdir)

# Typy obydli, paliv a spalovacich zariadeni ##################################
byty = ['rodinne_domy','bytove_domy','nekonvencne_obydlia','ostatne']

# Prevodniky (vid na konci skriptu):
fuel = { 0:'zero',2:'zero',5:'zero',6:'zero',7:'zero',1:'gas',3:'liq',4:'sol' }

# Max. plocha bytu v pripade ze su v datach hovadiny
amax = 300

# Vstupy ######################################################################

# administrativne jednotky 
alevels = gpd.read_file("/data/oko/krajc/GIS/zsj_master_2022.gpkg")
#alevels.index = alevels.ID_ZSJ
adm = alevels[['ID_ZSJ','ID_OBEC', 'NAZ_OBEC','ID_OKR', 'ID_KRJ']]
adm = adm.drop_duplicates(subset=['ID_ZSJ'])
# pocty obyv pre jednotlive skupiny bytov
population = f'{sodbdir}/pocet_obyvatelov_ZSJ_typy_domu.xlsx'

# Tabulka qm pre jednotlive skupiny bytov
qmfile = f'{sodbdir}/qm_rozne_obydlia.xlsx'
qms = pd.read_excel(qmfile, sheet_name='qm', index_col='kod')

# Dennostupne
#clim = pd.read_csv(f'{inpdir}/climatological_data_{year}.csv', index_col='ID', sep=',')
#clim = clim.drop(['Obec', 'Vyska'], axis=1)
#clim = pd.read_excel(f'{inpdir}/Obce_dennostupne_2006-{year}.xlsx', index_col='ID')
clim = pd.read_csv(f'{inpdir}/Obce_dennostupne_2006-{year}.csv', index_col='ID', sep=';')
clim = clim[['Dennostupne_2024']]
clim.columns = ['D']
D_mean = clim.D.mean().round(1)

# Emisne faktory - po krajoch
ef = {}
for regID in range(1,9):
    ef[regID] = pd.read_excel(efactors, sheet_name=f'kraj_{regID}', index_col='Pollutant')

# Emisne faktory povodne
ef0 = pd.read_excel(f'{semistatic}/emission_factors.xls', sheet_name='emission_factors_v2')

# pocty obyvatelov ZSJ - po typoch obydli
pop = {}
for typ in byty:
    p = pd.read_excel(population, sheet_name=typ)
    p.index = list(map(lambda x:x[-7:], p['ZSJ_kod']))
    p.index = p.index.astype(int)
    p = p.drop(columns=['ZSJ_kod', 'ZSJ_nazov', 'OBEC_kod'])
    p.columns = [typ]
    p.replace('D', np.nan, inplace=True)
    p[typ] = p[typ].astype(float)
    pop[typ] = p   
        
        
        
# Rozne parametre #############################################################
# Default hodnoty (v pripade nezisteneho stavu)
qm_default_fh  = 180          # Default specific heat used when no ages are available (kWh/m2.year)
# Energia potrebna na ohrev teplej vody na osobu a rok v GJ/osoba.rok:
# (Predpoklad: plynovi ohrievaju plynom cely rok, tuhi iba vyk. sezonu, tekuti elektrinou cely rok,
# Nekonvencne obydlia a ostatneodhadom polovicna spotreba vody)
qw = {'rodinne_domy': {'gas':3.1, 'liq':0, 'sol':1.81},
      'bytove_domy':{'gas':3.1, 'liq':0, 'sol':1.81},
      'nekonvencne_obydlia':{'gas':1.55, 'liq':0, 'sol':0},
      'ostatne':{'gas':3.1, 'liq':0, 'sol':1.81}
      }

# Nacitanie dat zo scitania ###################################################
tb = list()
cols = ['id_obec','id_zsj','id_grid','id_dom','plocha','typ_kur','zdroj_en','vek','o_okna','o_mury','o_strecha']
# Folder pre csv subory jednotlive skupiny bytov
csvdir = f'{sodbdir}/SHMU_data'

writer = pd.ExcelWriter(f"{outdir}/byty_s_chybnou_rozlohou.xlsx")

# Emisny faktor pre male domy
def EF(spc):
    wd, ww = 0.55, 0.45
    Lo, No = 0.85, 0.15
    qlo = ef0.loc[(ef0['Pollutant']==spc) & (ef0['Operation']=='Lo'),['wd_over','ww_over']]
    qno = ef0.loc[(ef0['Pollutant']==spc) & (ef0['Operation']=='No'),['wd_over','ww_over']]
    ef = Lo * (wd * qlo.iloc[0,0] + ww * qlo.iloc[0,1]) + \
         No * (wd * qno.iloc[0,0] + ww * qno.iloc[0,1])
    return ef

for tab in byty:
    print(f'Working on {tab}...\n')
    t = pd.read_csv(f"{csvdir}/{tab}.csv", delimiter=';',header=None)
    t.columns = cols
    t['ID_obec'] = t.id_obec.apply(lambda x: int(x[6:])) 
    t['ID_zsj'] = t.id_zsj.apply(lambda x: int(x[6:]))
    t = t.drop(columns=['id_obec','id_zsj'])
    t = t[t.typ_kur != 1 ]  # Nedialkove
    t = t[t.typ_kur != 6 ]  # bez kurenia
    # Priradenie admin. struktury:
    t = pd.merge(t, adm, left_on='ID_zsj', right_on='ID_ZSJ', how='left', validate='many_to_one')
    
    # Priradenie dennostupnov:
    t = pd.merge(t, clim, left_on='ID_obec', right_index=True, how='left',validate='many_to_one')
    t.D = t.D.fillna(D_mean)
    
    # Nahrada ploch ktore su abnormalne velke defaultnou hodnotou
    # Pre zaujimavost vypisem aj tabulku s tymito vysokymi hodnotami:
    maxa = t[t.plocha > amax].sort_values(by='plocha', ascending=False)
    maxa.to_excel(writer, sheet_name=tab)
    print(f"Pocet bytov s chybnou rozlohou - {tab}: {maxa.shape[0]}\n")
    t.loc[t.plocha > amax, 'plocha'] = amax
    
    # Priemerna plocha bytu, ak nie je udaj vyplneny:
    mean_area = t.plocha.mean().round(1)
    t.plocha = t.plocha.fillna(mean_area)
    # Plocha domu pod ktorou uvazujeme najhorsie emisne faktory a zariadenia:
    small = 50
    
    # Zistenie poctu bytov v ZSJ, a vypocet poctu osob na byt, kvoli teplej vode
    pp = t.groupby('ID_zsj')['id_dom'].count().to_frame()
    pp = pd.merge(pp, pop[tab], left_index=True, right_index=True, how='left' )
    pp.columns = ['pocet_bytov', 'pocet_obyv']
    pp['osoby'] = pp['pocet_obyv'] / pp['pocet_bytov']
    # Tam, kde bol pocet obyv. ZSJ "D", a pri predch. kroku vzniklo NaN, doplnim predbezne 4 osoby/byt
    pp['osoby'] = pp['osoby'].fillna(4)
    # Pri BD, kde je velky podiel dialkoveho vykurovania, vychadzaju velmi vysoke pocty osob:
    pp['osoby'] = np.where(pp['osoby'] > 6, 6, pp['osoby'])
    t = pd.merge(t, pp, left_on='ID_zsj',right_index=True, how='left',validate='many_to_one')
    
    # Vypocet rocneho tepla na vykurovanie pre jednotlive byty (v GJ)
    # (zatial nie je zohladnena zateplenost)
    t['qm'] = t['vek'].apply(lambda x: qms[tab][x])
    t['Q'] = 3.6 * 0.001 * t['plocha'] * t['qm'] * t['D'] / 3422
    # Stlpce s qw a emisnymi faktormi:
   
    t['fuel'] = t.apply(lambda row: fuel[row['zdroj_en']], axis=1)
    # Inicializujem stlpec s qw (ohrev vody) a stlpce s e.faktormi:
    t['qw'] = t['fuel'].apply(lambda x: qw[tab][x] if x != 'zero' else 0.0)
    
    for spc in pollutants:
        t[f'ef_{spc}'] = t.apply(lambda row: ef[row['ID_KRJ']][row['fuel']][spc] if row['fuel'] != 'zero' else 0.0, axis=1)
        
        
    '''
    Toto som nahradila predchadzajucim efektivnejsim vyrazom:
    print('Starting loop through apartments ...\n')
        for i in t.index:
        idkrj = t['ID_KRJ'][i]
        fuelt = fuel[t['zdroj_en'][i]]
        if fuelt != 'zero':
            t.loc[i, 'qw'] = qw[tab][fuelt]
            for spc in pollutants:
                
                t.loc[i, f'ef_{spc}'] = ef[idkrj][fuelt][spc]
    '''
    # pre nizkometrazne RD a nekonvencne obydlia dame najhorsi EF:
    if tab in ['rodinne_domy', 'nekonvencne_obydlia']:
        for spc in pollutants:
            t[f'ef_{spc}'] = np.where((t['zdroj_en']==4) & (t['plocha'] < small),EF(spc), t[f'ef_{spc}'])
             
    # Emisie z vykurovania a ohrevu TV (zatial konz. predpoklad ze kazdy ohrieva pocas vykurovacej sezony 
    # tym cim kuri, mimo nej tuhopalivovi ohrievaju elektrinou)
    # Emisie su v g/byt, resp. v mg/byt pre BaP. (EF su v g/GJ, resp. mg/GJ)
    for spc in pollutants:
        t[f'Eheat_{spc}'] = t['Q'] * t[f'ef_{spc}']
        t[f'Ew_{spc}'] = t['qw'] * t['osoby'] * t[f'ef_{spc}']
        t[f'E_{spc}'] = t[f'Eheat_{spc}'] + t[f'Ew_{spc}']
   # zapis:     
    print(f'Writing to file:{outdir}/emisie_v_{tab}.csv\n\n')
    t.to_csv(f'{outdir}/emisie_v_{tab}.csv')
    
writer.close()
    
    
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

    
    
