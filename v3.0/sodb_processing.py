#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Feb 20 09:03:58 2024

@author: p2993
"""
import geopandas as gpd
import pandas as pd

susr = "/data/oko/SOBD2021/grid_vyber_50x50.gdb"
csvdir = '/data/oko/SOBD2021/SHMU_data'
csvs = ['bytove_domy','nekonvencne_obydlia','rodinne_domy','ostatne']


grd = gpd.read_file(susr)
grd.to_file("/data/oko/SOBD2021/grid_vyber_50x50.gpkg",driver='GPKG')

tb = list()
cols = ['id_obec','id_zsj','id_grid','id_dom','plocha','typ_kur','zdroj_en','vek','o_okna','o_mury','o_strecha']
for i in range(len(csvs)):
    t = pd.read_csv(f"/data/oko/SOBD2021/SHMU_data/{csvs[i]}.csv", delimiter=';',header=None)
    t.columns = cols
    tb.append(t)
    
