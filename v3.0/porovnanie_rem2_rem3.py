#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jan 20 13:15:11 2025

@author: p2993
"""
import pandas as pd
import geopandas as gpd
import numpy as np

byty = {'rd':'rodinne_domy','bd':'bytove_domy','no':'nekonvencne_obydlia','os':'ostatne'}
pollutants = ('SO2','NOx','PM10','PM25','bap')

tabs = list(byty.values())

# administrativne jednotky 
alevels = gpd.read_file("/data/oko/krajc/GIS/zsj_master_2022.gpkg")
#alevels.index = alevels.ID_ZSJ
adm = alevels[['ID_ZSJ','ID_OBEC', 'NAZ_OBEC','ID_OKR', 'ID_KRJ', 'geometry']]
adm = adm.drop_duplicates(subset=['ID_ZSJ'])

# -------------------------------------------------------------------------------------------
# NAJPRV POROVNAM EMISIE ZA ZSJ, vypocitane verziou v2 a v3:
# -------------------------------------------------------------------------------------------
# Nacitanie vypocitanych emisii za ZSJ (REM v2):
shapeoutdir = "/data/oko/krajc/New_method/noutputs2021/Shapes"
ez = gpd.read_file(f"{shapeoutdir}/residential_emission_totals_sorted.gpkg")
#ez = gpd.read_file(f"{shapeoutdir}/residential_emission_allpol_sorted.shp")
ez = ez.drop(columns=['e_SO2', 'e_NH3', 'e_CO', 'e_NMVOC','e_TSP','e_EC', 'e_OC', 'e_BC','e_CO2',
       'e_CH4', 'e_N2O'], axis=1)
for spc in ['e_NOx', 'e_PM10', 'e_PM25', 'e_bap']:
    ez[spc] = ez[spc].astype(float)    

# Nacitanie emisii za jednotlive domy a grupovanie cez ZSJ (REM v3)
e = {}
for tab in byty.keys():
    et = pd.read_csv(f'/data/oko/krajc/New_method/outputs2021/emisie_v_{byty[tab]}.csv')
    et = et.drop(columns=['ID_obec', 'ID_zsj', 'ID_OBEC', 'NAZ_OBEC', 'ID_OKR', 'ID_KRJ'])
    e[tab] = et.groupby('ID_ZSJ').agg({'plocha':'mean','pocet_bytov':'count', 'pocet_obyv':'first',
            'Q':'sum','E_SO2':'sum','E_NOx':'sum', 'E_PM10':'sum', 'E_PM25':'sum','E_bap':'sum'})
    # Premenovat stlpce aby sa odlisili obydlia
    newcols = [f'plocha_{tab}', f'pocet_bytov_{tab}',f'pocet_obyv_{tab}',f'Q_{tab}']
    for spc in pollutants:
        newcols.append(f"{spc}_{tab}")
    e[tab].columns = newcols
    # Priradim emisie k ZSJ shapu:
E = adm.copy()
for tab in byty.keys():    
    E = E.merge(e[tab], left_on='ID_ZSJ', right_index=True, how='left' )
E.fillna(0, inplace=True)

# Premena z g na kg (REM2 su uz  v kg v nacitavanom shapefile)
for tab in byty.keys():
    for spc in pollutants:
        E[f"{spc}_{tab}"] = E[f"{spc}_{tab}"]/1000
# Vypocitanie celkovych emisii (vsetky byty) a zapis do gpkg:
for spc in pollutants:
    E[f"{spc}"] = E[f"{spc}_rd"] + E[f"{spc}_bd"] + E[f"{spc}_no"] + E[f"{spc}_os"]

E.to_file('/data/oko/krajc/New_method/outputs2021/gridovane_emisie_ZSJ.gpkg', driver='GPKG')

# Porovnanie:
compout = ez.merge(E[['ID_ZSJ','SO2', 'NOx', 'PM10', 'PM25', 'bap','NAZ_OBEC']], left_on='ID_ZSJ', 
                right_on='ID_ZSJ', how='outer')
compinn = ez.merge(E[['ID_ZSJ','SO2', 'NOx', 'PM10', 'PM25', 'bap','NAZ_OBEC']], left_on='ID_ZSJ', 
                right_on='ID_ZSJ', how='inner')
lout = list(compout.ID_ZSJ)
linn = list(compinn.ID_ZSJ)
ldif = list(set(lout) - set(linn))
zsjdif = compout[compout['ID_ZSJ'].isin(ldif)]
zsjdif.to_file('/data/oko/krajc/New_method/REM2_REM3/REM3_specific_ZSJs.gpkg', driver='GPKG')

for spc in ('NOx', 'PM10', 'PM25', 'bap'):
    compinn[f'd_{spc}'] = compinn[f'e_{spc}'] - compinn[f'{spc}'] 
    compinn[f'p_{spc}'] = compinn[f'{spc}'] / compinn[f'e_{spc}'] 
compinn.to_file('/data/oko/krajc/New_method/REM2_REM3/porovnanie_REM2_REM3.gpkg', driver='GPKG')
# ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++



# ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Nacitanie zakladnych dat (vstupy pre emisne modely)    

# Nacitanie cez gridove data: 
sodbdir = '/data/oko/SOBD2021'
csvdir = f'{sodbdir}/SHMU_data'
cols = ['id_obec','id_zsj','id_grid','id_dom','plocha','typ_kur','zdroj_en','vek','o_okna','o_mury','o_strecha']

tt = {}
for tab in byty.keys():
    
    t = pd.read_csv(f"{csvdir}/{byty[tab]}.csv", delimiter=';',header=None)
    t.drop_duplicates(inplace=True)
    t.columns = cols
    t['ID_obec'] = t.id_obec.apply(lambda x: int(x[6:])) 
    t['ID_zsj'] = t.id_zsj.apply(lambda x: int(x[6:]))
    t = t.drop(columns=['id_obec','id_zsj'])
    tt[tab] = t.copy()



# Nacitanie FH a NFH cez ZSJ (REM v2)
semistatic = "/data/oko/krajc/New_method/inputs_semistatic"
census = f"{semistatic}/census_data_2021_v1.xlsx"
gen_nfh = pd.read_excel(census, sheet_name='zsj_bd_nedialkove', header=1)
gen_nfh.index = gen_nfh.ZSJ_ID.apply(lambda x: int(x[6:]))
gen_nfh['OBEC_ID'] = gen_nfh.OBEC_ID.apply(lambda x: int(x[6:]))

gen_fh = pd.read_excel(census, sheet_name='zsj_gen_rd_noNA', header=1 )
gen_fh.index = gen_fh.ZSJ_ID.apply(lambda x: int(x[6:]))
gen_fh['OBEC_ID'] = gen_fh.OBEC_ID.apply(lambda x: int(x[6:]))
gen_fh.fillna(0, inplace=True)

# Porovnanie poctov domov s tuhym palivom:
rd_z4 = tt['rd'][tt['rd']['zdroj_en'] == 4].count()

# #######################################################################################

# Vyberieme konkretnu obec:
obec = 502642   # Plastovce
obec = 508217   #Senec
### Vstupne data modelov
# agregacia za adresne body
num = pd.DataFrame(columns=[1,2,3,4],index=list(byty.keys())+['fh', 'nfh'])
for tab in byty.keys():
    tto = tt[tab][tt[tab]['ID_obec'] == obec]
    for f in (1, 2, 3, 4):
        num[f][tab] = tto[tto['zdroj_en'] == f].shape[0]
  
# za ZSJ
gen_fho = gen_fh[gen_fh['OBEC_ID'] == obec].fillna(0)
gen_nfho = gen_nfh[gen_nfh['OBEC_ID'] == obec].fillna(0)
num.loc['fh'] = [int(gen_fho['Z1'][:]), int(gen_fho['Z2'][:]),int(gen_fho['Z3'][:]),int(gen_fho['Z4'][:])]    
num.loc['nfh'] = [int(gen_nfho['z1'][:]), int(gen_nfho['z2'][:]),int(gen_nfho['z3'][:]),int(gen_nfho['z4'][:])]

### Emisie
for spc in pollutants[1:]:
    num[spc] = 0
for tab in byty.keys():
    Eo = E[E['ID_OBEC'] == obec]
    for spc in pollutants[1:]:
        num[spc][tab] = Eo[f"{spc}_{tab}"]

ez2 = gpd.read_file(f"{shapeoutdir}/residential_emission_allpol_sorted.shp")
ez2o = ez2[ez2['ID_OBEC'] == obec]

for h in ('fh','nfh'):
    for spc in pollutants[1:]:
        num[spc][h] = ez2o[f'e_{spc}_{h}'].astype(float)
        
num.to_csv(f'/data/oko/krajc/New_method/REM2_REM3/porovnanie_obec_{obec}.csv')

