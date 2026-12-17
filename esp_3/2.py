import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

dati = pd.read_csv('NewFile1.csv')
dati.columns = dati.columns.str.strip()

# Cerca Increment e Start anche se la prima riga ha celle vuote.
incrementi = pd.to_numeric(
    dati.get("Increment", pd.Series(dtype=float)), errors="coerce"
).dropna()

inizi = pd.to_numeric(
    dati.get("Start", pd.Series(dtype=float)), errors="coerce"
).dropna()

# Conserva le righe che contengono davvero un campione.
unita_x = str(dati["X"].iloc[0]).strip().lower()
dati["X"] = pd.to_numeric(dati["X"], errors="coerce")
dati["CH1"] = pd.to_numeric(dati["CH1"], errors="coerce")
dati = dati.dropna(subset=["X", "CH1"]).reset_index(drop=True)

if len(dati) < 2:
    raise ValueError("Il CSV contiene meno di due campioni validi.")

if unita_x in {"second", "seconds", "s"}:
    # X contiene già i tempi in secondi.
    dati["tempo"] = dati["X"]
    passo = dati["tempo"].diff().median()
elif not incrementi.empty:
    # X è il numero del campione.
    passo = incrementi.iloc[0]
    inizio = inizi.iloc[0] if not inizi.empty else 0.0
    dati["tempo"] = inizio + dati["X"] * passo
else:
    raise ValueError("Increment è vuoto e il CSV non indica che X è in secondi.")

if not np.isfinite(passo) or passo <= 0:
    raise ValueError(f"Intervallo tra campioni non valido: {passo}")

print(f"Intervallo tra campioni: {passo:g} s")
# Media mobile di circa 20 ms per attenuare il rumore.
finestra = max(1, round(0.020 / passo))
segnale = dati["CH1"].rolling(finestra, center=True, min_periods=1).mean()

# Ogni gruppo consecutivo sotto soglia corrisponde a un possibile passaggio.
sotto_soglia = segnale < soglia
gruppi = sotto_soglia.ne(sotto_soglia.shift()).cumsum()

passaggi = []
for _, impulso in dati.loc[sotto_soglia].groupby(gruppi):
    ai_bordi = impulso.index[0] == dati.index[0] or impulso.index[-1] == dati.index[-1]
    if not ai_bordi and len(impulso) * passo >= durata_minima:
        passaggi.append(impulso["tempo"].mean())

passaggi = np.array(passaggi)
print("Tempi dei passaggi (s):", passaggi.round(3))

if len(passaggi) < 3:
    print("Servono almeno tre passaggi completi per calcolare il periodo.")
else:
    periodi = passaggi[2:] - passaggi[:-2]
    print("Periodi misurati (s):", periodi.round(3))

    periodo_mediano = np.median(periodi)
    if np.any(np.abs(periodi - periodo_mediano) > 0.15 * periodo_mediano):
        print("I periodi differiscono troppo: controlla i passaggi nel grafico.")
    else:
        periodo_medio = periodi.mean()
        g = 4 * np.pi**2 * lunghezza / periodo_medio**2
        print(f"T medio = {periodo_medio:.3f} s")
        print(f"g = {g:.3f} m/s²")

plt.plot(dati["tempo"], dati["CH1"], alpha=0.4, label="CH1")
plt.plot(dati["tempo"], segnale, label="Media mobile")
plt.axhline(soglia, color="red", linestyle="--", label="Soglia")
for tempo in passaggi:
    plt.axvline(tempo, color="green", alpha=0.5)
plt.xlabel("Tempo (s)")
plt.ylabel("Tensione (V)")
plt.legend()
plt.show()