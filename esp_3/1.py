import pandas as pd
import matplotlib.pyplot as plt
import numpy as np


pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)


dati = pd.read_csv('NewFile2.csv')

x = dati['CH1']
dati2 = dati.loc[x < 0]

print(dati2)

