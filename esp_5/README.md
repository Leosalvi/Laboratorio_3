# Esercitazione 5 · Moises

Il programma svolge le parti A, B1, B2 e B3 di `Esp5_Moises.pdf`. Le formule seguono
`Analisi_Segnali.pdf`, in particolare le pagine 24, 39–42, 63–66, 83–84 e 89.

## Avvio

I 12 file del corso sono già in `dati/` e gli elaborati in `risultati/`.
Dalla radice della repository, con l'installazione di Anaconda usata per la verifica, esegui

```bash
cd esp_5
/opt/anaconda3/bin/python3 moises.py
/opt/anaconda3/bin/python3 verifica.py
```

Per ripetere una sola parte puoi usare `/opt/anaconda3/bin/python3 moises.py B1`.
Sono validi anche `A`, `B2`, `B3` e combinazioni come `A B1`.
Il programma aggiorna solo i risultati delle parti richieste. Puoi aprire i PNG a calcolo finito.

Su un altro computer, dalla cartella `esp_5`, puoi usare un ambiente locale dedicato.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scarica_dati.py
.venv/bin/python moises.py
.venv/bin/python verifica.py
```

I link UniPG del PDF hanno restituito errori HTTP 403 e 404. `scarica_dati.py` recupera
solo i file mancanti dalla [pagina INFN del docente](https://www.pg.infn.it/duranti/laboratoriodue/laboratorio_25-26.html)
per il 2025–2026. Le analisi funzionano anche senza rete una volta scaricati i dati.
Il file `.gitignore` locale esclude dati, risultati riproducibili, ambiente virtuale e file di lavoro.

## Come leggere i risultati

Per ogni ingresso trovi una cartella omonima, per esempio `risultati/data2/` o
`risultati/diapason/`. Parti da `misure.txt`, poi apri `onda.png` e `spettro.png`.
Nei WAV il programma analizza il canale sinistro e ricrea in `copia.wav` entrambi i canali
con gli stessi campioni PCM, frequenza e profondità in bit. Gli eventuali metadati
del registratore possono differire.

| Parte | File da aprire | Cosa osservare |
|---|---|---|
| A | `filtro.png`, `sintesi.txt.gz` | Disturbo rimosso e confronto fra le due sintesi |
| B1 e B2 | `picchi.csv`, `maschere.png`, WAV numerati | Nota vicina a ciascuna riga, larghezza e potenza conservata dai filtri |
| B3 | `strumenti.png`, `grave.wav`, `acuto.wav` | Contributo temporale di ciascuno strumento |
| B3 | `maschera_grave.wav`, `maschera_acuto.wav` | Confronto con il filtraggio che assegna ogni frequenza a un solo strumento |

I file di sintesi sono WAV mono a 32 bit in virgola mobile. I volumi relativi sono
conservati, quindi le versioni con pochi coefficienti possono essere deboli.

## Dalla forma d'onda ai coefficienti

Con $N$ campioni, frequenza di campionamento $f_s$ e intervallo $T=N/f_s$,
la griglia delle frequenze ha passo $\Delta f=1/T$. La riga $k$ corrisponde a
$f_k=k\Delta f$. In `fourier.py` uso la convenzione

$$
C_k=\frac{1}{N}\sum_{n=0}^{N-1}x_n e^{-2\pi i kn/N}.
$$

Per un segnale reale $C_{N-k}=C_k^*$. Basta conservare le frequenze da zero a
$f_s/2$ con `rfft`. Le due righe coniugate contribuiscono insieme alla sintesi.
Ponendo $\theta_{kn}=2\pi kn/N$ si ottiene

$$
x_n=\sum_{k=0}^{\lfloor N/2\rfloor} w_k
\left[\operatorname{Re}(C_k)\cos\theta_{kn}
-\operatorname{Im}(C_k)\sin\theta_{kn}\right].
$$

Il peso $w_k$ è 2, salvo la continua e, per $N$ pari, la frequenza di Nyquist,
dove vale 1. La fase è $\arg C_k$ rispetto al coseno.
La potenza unilatera per riga è $P_k=w_k|C_k|^2$. Per Parseval,
$\sum_k P_k=\sum_n x_n^2/N$. Le unità sono quelle dell'ampiezza al quadrato.
Il grafico riporta $10\log_{10}(P_k/P_{\max})$ in dB. Per rendere leggibile la
fase mostra solo righe entro 30 dB dal massimo. Questa scelta riguarda il grafico.

## A · Riconoscimento e rimozione del disturbo

Tutti i TXT hanno 441 000 campioni in 10 s. Uso $f_s=44\,100$ Hz perché i tempi
nel file sono arrotondati. La risoluzione è **0,1 Hz** e Nyquist vale **22 050 Hz**.
La fondamentale utile $f_0=1/T_0$ dipende invece dalla forma d'onda.

| File | Onda utile | $f_0$ | $T_0$ | Disturbo | Fondamentale della somma ideale |
|---|---|---:|---:|---:|---:|
| data1 | Sinusoide | 440 Hz | 2,273 ms | 50 Hz | 10 Hz |
| data2 | Quadra | 20 Hz | 50 ms | 1 000 Hz | 20 Hz |
| data3 | Triangolare | 2 000 Hz | 0,5 ms | 10 Hz | 10 Hz |

In `parte_a.py` la riga dominante è candidata a fondamentale. Per la quadra le
ampiezze delle armoniche dispari calano come $1/h$, per la triangolare come $1/h^2$.
Il rapporto fra terza armonica e fondamentale vale rispettivamente circa $1/3$
e $1/9$. In `data1` c'è una seconda sinusoide a 50 Hz di ampiezza 0,2 contro
0,8 a 440 Hz. La interpreto come disturbo compatibile con la rete elettrica.
Per la somma ideale il periodo deve contenere un numero intero di cicli di entrambe
le onde. La fondamentale comune si ricava dal massimo comun divisore delle frequenze.

Azzero la sola riga del disturbo, insieme alla coniugata implicita. La IFFT
usa l'intero spettro filtrato. Per la sintesi con seni e coseni divido il segnale
in blocchi da 0,1 s. Il disturbo compie esattamente 5, 100 o 1 cicli per blocco,
quindi ha sempre la stessa fase iniziale. Sottraggo da ogni spettro locale il
coefficiente del disturbo misurato sui 10 s e calcolo la somma con prodotti
matriciali. Questo evita circa $10^{11}$ termini senza tralasciare campioni.
La stessa scorciatoia richiederebbe una correzione di fase con altre frequenze.

`sintesi.txt.gz` è testo compresso. Puoi leggerlo con
`np.loadtxt("risultati/data2/sintesi.txt.gz", unpack=True)`. Le colonne sono
tempo in secondi, IFFT originale, IFFT filtrata e somma trigonometrica filtrata.

## B1 · Note, accordi e larghezza

`picchi.py` cerca massimi locali distanti almeno 10 Hz, con potenza almeno pari
all'1% del massimo oscillante. La componente continua rappresenta l'offset.
La larghezza a metà altezza (FWHM) è la distanza in Hz tra gli attraversamenti
di $P_{\rm picco}/2$ sui due lati, interpolati linearmente. Una misura vicina
a $\Delta f$ risente fortemente della durata finita della registrazione.

| File | Massimo oscillante | FWHM del massimo | Interpretazione plausibile |
|---|---:|---:|---|
| diapason | 110,25 Hz | 1,07 Hz | La2 |
| pulita_semplice | 661,90 Hz | 0,89 Hz | La2, massimo vicino alla sesta armonica |
| pulita_media | 499,48 Hz | 0,47 Hz | Quinta La2–Mi3, terza incerta |
| pulita_difficile | 330,45 Hz | 0,35 Hz | La maggiore con Mi al basso, da Mi2, La2 e Do♯4 |
| distorta | 329,47 Hz | 0,22 Hz | La2, massimo vicino alla terza armonica |

Con La4 a 440 Hz, ogni semitono moltiplica la frequenza per $2^{1/12}$.
La nota più vicina si ottiene arrotondando $69+12\log_2(f/440)$. Il CSV riporta
anche lo scarto in cent, centesimi di semitono. Una stessa corda può produrre
molte righe. Per formulare un'ipotesi sull'accordo cerco le fondamentali fra
70 e 350 Hz ed escludo multipli interi entro il 2%. Una seconda nota può
coincidere con un'armonica della prima, quindi l'interpretazione non è univoca.

## B1 e B2 · Cinque maschere

`parte_b.py` conserva nell'ordine il solo massimo, i due massimi, tutti i centri
selezionati, poi i centri con una e con due righe per lato. I coefficienti scelti
mantengono modulo e fase. Per ogni maschera trovi una versione `_ifft.wav` e una
`_seni_coseni.wav`. La stessa maschera deve produrre lo stesso segnale con entrambi i metodi.

In `diapason` i soli centri conservano circa il 47% della potenza, che sale al 92%
con due righe per lato. Con quest'ultima maschera si conserva il 9,36% in
`pulita_pezzo` e l'8,79% in `distorta_pezzo`. Nei brani B2 le note cambiano nel
tempo e l'energia si distribuisce su molte più righe. Conservare pochi coefficienti
della FFT globale riproduce male attacchi, pause e variazioni di volume.

## B3 · Due strumenti sovrapposti

Nei due brani la parte grave è quasi uguale nei canali sinistro e destro.
In `primo.wav` i canali coincidono persino per i primi 31 s. Se $G$ e $A$
sono gli spettri dei due contributi a sinistra, il modello stereo è
$L=G+A$ e $R=G+rA$. Sottraendo i canali si ottiene $D=R-L=(r-1)A$.

Fra 1 200 e 4 000 Hz prevale lo strumento acuto. Su questa banda stimo il
fattore reale $a$ minimizzando $\sum_k |L_k-aD_k|^2$, da cui

$$
a=\frac{\operatorname{Re}\sum_k D_k^*L_k}{\sum_k |D_k|^2}
\simeq 0{,}823.
$$

Applico $A=aD$ e $G=L-A$ a tutte le frequenze, poi uso la IFFT. In questo modo
i due strumenti possono contribuire alla stessa frequenza. Per confronto,
le maschere binarie conservano ciascuna riga solo nello strumento dominante.
In `primo/acuto.wav` ascolta soprattutto **da 31,1 a 40,5 s**. I silenzi
conservano l'allineamento temporale con `grave.wav`.

La somma delle due tracce deve restituire il canale sinistro. Questo controllo
verifica la ricostruzione complessiva. L'isolamento dipende dal modello stereo
e può lasciare residui dell'altro strumento.

## Controlli

Il programma confronta la potenza nel tempo e in frequenza e le due sintesi
prima del salvataggio. `verifica.py` rilegge i risultati, controlla il filtro
dei TXT, confronta i campioni PCM delle nove copie, verifica le 35 coppie di
sintesi e ricompone le tracce B3. Include una prova con segnali noti di
lunghezza pari e dispari. Stampa una riga `OK` per ogni ingresso verificato.

Sui file del corso lo scarto massimo fra le due sintesi prima della scrittura
è stato di circa $1{,}0\times 10^{-13}$ per i TXT e $2{,}2\times 10^{-12}$ per
i WAV. Dopo la conversione delle tracce in formato a 32 bit, lo scarto massimo
fra la somma di `grave.wav` e `acuto.wav` e il canale sinistro è inferiore a
$3\times 10^{-8}$ in entrambi i brani.
