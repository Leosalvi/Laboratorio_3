"""Grafici salvati in PNG, anche quando si esegue tutto da terminale."""

import os
from pathlib import Path

import numpy as np

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).parent / ".lavoro"))
os.environ.setdefault("XDG_CACHE_HOME", str(Path(__file__).parent / ".lavoro"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLU = "#16547a"
ROSSO = "#c74320"
VERDE = "#087f74"


def salva(fig, file):
    for ax in fig.axes:
        ax.grid(alpha=0.22)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(file, dpi=145)
    plt.close(fig)


def forma_onda(ax, x, fs, colore):
    # Per vedere anche i transitori brevi, disegno minimo e massimo di
    # ciascun intervallo di tempo invece di saltare campioni a passo fisso.
    i = np.arange(0, len(x), max(1, len(x) // 4000))
    ax.fill_between(i / fs, np.minimum.reduceat(x, i), np.maximum.reduceat(x, i),
                    color=colore, linewidth=0.6)
    ax.set(xlabel="Tempo [s]", ylabel="Ampiezza [u.a.]", xlim=(0, len(x) / fs))


def grafici_base(cartella, x, fs, f, C, P, picchi, etichetta="Picchi"):
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 6), layout="constrained")
    forma_onda(a, x, fs, BLU)
    a.set_title(f"{cartella.name}  |  Segnale completo")
    # Dettaglio di 40 ms attorno al campione di ampiezza massima.
    m = round(0.040 * fs)
    inizio = np.clip(np.argmax(abs(x)) - m // 2, 0, len(x) - m)
    i = np.arange(inizio, inizio + m)
    b.plot(1000 * i / fs, x[i], color=BLU, lw=1.1)
    b.set(xlabel="Tempo [ms]", ylabel="Ampiezza [u.a.]", title="Dettaglio temporale")
    salva(fig, cartella / "onda.png")

    fig, assi = plt.subplots(2, 2, figsize=(12, 7), layout="constrained")
    fig.suptitle(f"{cartella.name}  |  Spettro unilatero    •    Δf = {f[1]:.4g} Hz")
    a, b, c, d = assi.flat
    # I decibel confrontano le potenze con quella della riga più intensa.
    db = 10 * np.log10(np.maximum(P / P.max(), 1e-10))
    a.plot(f, db, color=BLU, lw=0.65)
    a.scatter(f[picchi], db[picchi], s=18, color=ROSSO, label=etichetta)
    a.set(ylabel="Potenza relativa [dB]", ylim=(-90, 6))
    a.legend(loc="lower left")
    # La fase di un coefficiente quasi nullo è poco significativa.
    forti = db >= -30
    b.scatter(f[forti], np.angle(C[forti]), s=8, color=BLU, alpha=0.7)
    b.set(ylabel="Fase [rad]  •  righe ≥ −30 dB", ylim=(-3.5, 3.5))
    for ax, valori, titolo in [(c, C.real, "Parte reale"), (d, C.imag, "Parte immaginaria")]:
        ax.axhline(0, lw=0.6, color="gray")
        ax.plot(f, valori, color=BLU, lw=0.7)
        # Stessa scala per evitare di ingigantire gli errori di arrotondamento.
        limite = 1.08 * abs(C).max()
        ax.set_ylim(-limite, limite)
        ax.set_ylabel(titolo + " di Cₖ [u.a.]")
    # Asse lineare fino a 300 Hz, poi logaritmico per mostrare anche le armoniche.
    ticks = [0, 100, 200, 300, 500, 1000, 2000, 5000, 10000, 20000]
    for ax in assi.flat:
        ax.set_xscale("symlog", linthresh=300)
        ax.set_xticks(ticks, labels=ticks)
        ax.set(xlim=(-5, fs/2), xlabel="Frequenza [Hz]")
    salva(fig, cartella / "spettro.png")


def confronto_a(cartella, t, x, pulito, diretto, forma, f0, rumore):
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 6), layout="constrained")
    fig.suptitle(f"{cartella.name}  |  Onda {forma} a {f0:g} Hz")
    i = t < max(3/f0, 1/rumore)
    a.plot(t[i]*1000, x[i], lw=0.9, color=BLU, label="Segnale misurato")
    a.plot(t[i]*1000, (x - pulito)[i], color=ROSSO, label=f"Componente rimossa a {rumore:g} Hz")
    j = t < 3/f0
    b.plot(t[j]*1000, pulito[j], lw=2, color=VERDE, label="IFFT del segnale filtrato")
    b.plot(t[j]*1000, diretto[j], "--", color="#20283b", label="Somma di seni e coseni")
    for ax in (a, b):
        ax.set(xlabel="Tempo [ms]", ylabel="Ampiezza [u.a.]")
        ax.legend(loc="upper right", ncol=2, fontsize=9)
        ax.margins(y=0.25)
    salva(fig, cartella / "filtro.png")


def confronto_b(cartella, df, k, P, fwhm, percentuali):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    fig.suptitle(f"{cartella.name}  |  Effetto delle maschere")

    # Ingrandimento della riga più intensa e dei coefficienti adiacenti.
    i = np.arange(k - 7, k + 8)
    a.plot(i*df, P[i]/P[k], ".-", color=BLU)
    a.scatter(i[5:10]*df, P[i[5:10]]/P[k], color=ROSSO, zorder=3, label="Centro e ±2 righe")
    a.axhline(0.5, color="gray", ls="--", label="Metà potenza")
    a.set(xlabel="Frequenza [Hz]", ylabel="Potenza / potenza del massimo",
          title=f"Massimo a {k*df:.2f} Hz   •   FWHM ≈ {fwhm:.3f} Hz")
    a.legend(fontsize=9)

    etichette = ["Massimo", "Primi due", "Centrali", "Centrali ±1", "Centrali ±2"]
    barre = b.barh(etichette, percentuali, color=VERDE)
    b.bar_label(barre, fmt="%.2f", padding=4)
    b.invert_yaxis()
    b.set(xlabel="Potenza conservata [%]", title="Confronto fra le cinque sintesi",
          xlim=(0, max(percentuali)*1.25))
    salva(fig, cartella / "maschere.png")


def strumenti(cartella, grave, acuto, fs):
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 6), layout="constrained")
    fig.suptitle(f"{cartella.name}  |  Separazione tramite i due canali stereo")
    forma_onda(a, grave, fs, BLU)
    forma_onda(b, acuto, fs, VERDE)
    a.set_title("Strumento grave")
    b.set_title("Strumento acuto")
    salva(fig, cartella / "strumenti.png")
