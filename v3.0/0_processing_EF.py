#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Mar  6 10:41:44 2024

Tento skript spracovava povodne emisne faktory do kombinovanych (vahovanych) EF po krajoch, 
pricom podiel sucheho a mokreho dreva je volitelny a tiez pomer nizkeho a nominalneho 
vykonu. 
Je to z toho dovodu, ze mame udaje zo scitania na byty, ale zlozenie paliv a zariadeni
je iba za kraje. Preto kazdy byt s tuhym palivom musi mat emisne faktory uz skombinovane
podla vyskytu zariadeni a paliv v prislusnom kraji

Aktualne je pomer sucheho a mokreho dreva na celu SR, ale kedze sa ukazali v prieskume
rozdiely medzi krajmi, je mozne uvazovat aj s rozdielnymi pomermi po krajoch.

@author: p2993
"""
import pandas as pd

semistatic = "/data/oko/krajc/New_method/inputs_semistatic"

# Emisne faktory, zariadenia a druhy paliv:
ef = {}
for outp in ('Lo', 'No'):
    ef[outp] = pd.read_excel(f'{semistatic}/Emisne_faktory_vahovane.xlsx', 
                sheet_name=f'emission_factors_{outp}', index_col='Pollutant')
    ef[outp].fillna(0.0, inplace=True)

# Podiely paliv po krajoch:
pp = pd.read_excel(f'{semistatic}/Emisne_faktory_vahovane.xlsx', 
                   sheet_name='paliva', index_col='region_ID')
# Podiely zariadeni po palivach v krajoch
pz = pd.read_excel(f'{semistatic}/Emisne_faktory_vahovane.xlsx', 
                   sheet_name='zariadenia', index_col='region_ID')

# Solid fuel split
fuelsp = ("hc","bc","br","wd","ww","wbrpe") 
# instalation types (overfire, underfire, gasification, automatic, fireplaces and modern fireplaces)
itypes = ("over","under","gas","auto", "fire", "mfire") 

#Kombinacia pp a pz, tak, aby dali 

# Podiely nizkeho a nominalneho vykonu  
c_Lo, c_No = 0.85, 0.15 
# Podiely sucheho a mokreho dreva
#c_wd, c_ww = 0.55, 0.45
# Podiel vlhkeho dreva podla krajov:
WW = {1:0.69, 2:0.63, 3:0.62, 4:0.67, 5:0.52, 6:0.68, 7:0.67, 8:0.77 }
#WW = {1:0.45, 2:0.45, 3:0.45, 4:0.45, 5:0.45, 6:0.45, 7:0.45, 8:0.45 }

# Zavedenie wd a ww do paliv a poctov zariadeni:
# Inicializacia stlcov:
pp['wd'] = 0
pp['ww'] = 0
for it in itypes:
    pz[f'wd_{it}'] = 0
    pz[f'ww_{it}'] = 0
    
for i in range(1,9):
    c_ww = WW[i]
    c_wd = 1 - c_ww
    pp['wd'][i] = pp['wood'][i] * c_wd
    pp['ww'][i] = pp['wood'][i] * c_ww
    for it in itypes:
        pz[f'wd_{it}'][i] = pz[f'w_{it}'][i] * c_wd
        pz[f'ww_{it}'][i] = pz[f'w_{it}'][i] * c_ww
    
        
# Vystupny xls subor:
writer = pd.ExcelWriter(f"{semistatic}/EF_po_krajoch_varWW.xlsx", engine='xlsxwriter')

for reg in range(1,9):
    
    eftab = pd.DataFrame(columns = ["gas","liq","sol"], index=ef['Lo'].index)
    
    for pol in eftab.index:
        eftab["gas"][pol] = c_Lo * ef['Lo']['gas_auto'][pol] + c_No * ef['No']['gas_auto'][pol]
        eftab["liq"][pol] = c_Lo * ef['Lo']['liq_auto'][pol] + c_No * ef['No']['liq_auto'][pol]
        
        efsol = 0
        for fu in fuelsp:
            for it in itypes:
                print(f'efsol = {efsol}\n')
                comb = f"{fu}_{it}"
                e_LoNo = c_Lo * ef['Lo'][comb][pol] + c_No * ef['No'][comb][pol]
                efsol = efsol + pp[fu][reg] * pz[comb][reg] * e_LoNo
                print(f"{comb}: \n\t{c_Lo} * {ef['Lo'][comb][pol]} + {c_No} * {ef['No'][comb][pol]}\n")
                print(f'\t{pp[fu][reg]} * {pz[comb][reg]} * {e_LoNo}\n')
        eftab['sol'][pol] = efsol
    eftab.to_excel(writer, sheet_name=f'kraj_{reg}')
 
writer.save()           
    
