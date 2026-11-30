# Asset policy e piano di alleggerimento

Questo branch non rimuove alcun file: registra come ridurre il peso della libreria senza perdere le formule Grasshopper.

## Audit iniziale

- 10.341 file nel repository;
- 366 file `panel_content.txt`;
- 67 GIF animate;
- 97 cartelle con una pagina `Animazione.html` e circa 100 fotogrammi JPG ciascuna;
- gli asset GIF più grandi sono compresi approssimativamente fra 17 MB e 31 MB.

## Struttura da mantenere

- pannelli master e definizioni Grasshopper per categoria;
- `panel_content.txt` delle forme realmente disponibili;
- README e indici della libreria.

## Riduzione proposta

1. Conservare una sola anteprima pubblicabile per forma: PNG/WebP leggero oppure GIF ottimizzata.
2. Spostare i fotogrammi intermedi `Animazione_*.jpg` fuori dal repository principale: archivio esterno, Git LFS o release scaricabile.
3. Conservare un solo script comune di conversione in GIF, invece delle 67 copie locali di `html_frames_to_gif.py`.
4. Aggiungere in ogni scheda un riferimento facoltativo a GLB/STL soltanto quando il modello è verificato.

## Principio

Il repository deve contenere formule e anteprime leggere; i file pesanti di produzione rimangono disponibili separatamente.
