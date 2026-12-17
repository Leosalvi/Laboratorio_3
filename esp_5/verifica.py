"""Controlli indipendenti sui risultati. Eseguire dopo moises.py."""

import wave

import numpy as np
from scipy.io import wavfile

from fourier import analisi, inversa, seni_coseni
from picchi import larghezza, nota
from scarica_dati import BASE, DATI, FILE


def prova_teoria():
    # Segnali brevi con offset, seno, coseno e, per N pari, Nyquist.
    for N in (31, 32):
        n = np.arange(N)
        x = 1 + np.sin(2*np.pi*3*n/N) + 2*np.cos(2*np.pi*5*n/N)
        if N % 2 == 0:
            x += (-1)**n
        _, C, P = analisi(x, fs=N)
        np.testing.assert_allclose(P[[0, 3, 5]], [1, 0.5, 2])
        np.testing.assert_allclose(inversa(C, N), x, atol=1e-12)
        np.testing.assert_allclose(seni_coseni(C, N), x, atol=1e-12)
    assert nota(440) == "La4"
    assert larghezza([0, 1, 2, 1, 0], 2, 0.25) == 0.5


def prova_txt(file, cartella, rumore):
    x = np.loadtxt(file, usecols=1)
    t, originale, pulito, diretto = np.loadtxt(cartella / "sintesi.txt.gz", unpack=True)
    np.testing.assert_allclose(t, np.arange(len(x))/44100, atol=1e-10, rtol=0)
    np.testing.assert_allclose(x, originale, atol=1e-10, rtol=0)
    np.testing.assert_allclose(pulito, diretto, atol=1e-10, rtol=0)
    # La sola differenza spettrale deve essere la riga del disturbo.
    f, atteso, _ = analisi(x, 44100)
    atteso[np.argmin(abs(f - rumore))] = 0
    effettivo = np.fft.rfft(pulito, norm="forward")
    np.testing.assert_allclose(atteso, effettivo, atol=1e-10, rtol=0)


def prova_wav(file, cartella, parte):
    copia = cartella / "copia.wav"
    with wave.open(str(file)) as a, wave.open(str(copia)) as b:
        assert a.getparams() == b.getparams()
        assert a.readframes(a.getnframes()) == b.readframes(b.getnframes())
    fs, dati = wavfile.read(copia)

    def leggi(nome):
        frequenza, traccia = wavfile.read(cartella / nome)
        assert frequenza == fs and traccia.shape == (len(dati),)
        assert np.isfinite(traccia).all()
        return traccia.astype(float)

    if parte == "B3":
        sinistro = dati[:, 0] / 2**(8 * dati.itemsize - 1)
        for prefisso in ("", "maschera_"):
            somma = leggi(prefisso + "grave.wav") + leggi(prefisso + "acuto.wav")
            np.testing.assert_allclose(somma, sinistro, atol=1e-7, rtol=0)
    else:
        file_ifft = sorted(cartella.glob("*_ifft.wav"))
        assert len(file_ifft) == 5
        potenza = 0
        for percorso in file_ifft:
            y = leggi(percorso.name)
            z = leggi(percorso.name.replace("_ifft", "_seni_coseni"))
            np.testing.assert_allclose(y, z, atol=1e-7, rtol=0)
            # Aggiungere righe ortogonali non può ridurre la potenza.
            nuova = np.mean(y**2)
            assert nuova > 0 and nuova >= potenza
            potenza = nuova


if __name__ == "__main__":
    prova_teoria()
    for parte, elenco in FILE.items():
        for nome in elenco:
            file = DATI / nome
            cartella = BASE / "risultati" / file.stem
            if parte == "A":
                rumori = {"data1.txt": 50, "data2.txt": 1000, "data3.txt": 10}
                prova_txt(file, cartella, rumori[nome])
            else:
                prova_wav(file, cartella, parte)
            print("OK", nome)
