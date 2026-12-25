# Cabină foto pentru evenimente

Cabină foto pentru nunți, botezuri și alte evenimente, pe Windows, cu un aparat Nikon legat prin USB și o imprimantă foto. Invitatul face poza, alege șablonul văzându-se în fiecare model, apoi tipărește 10×15.

E construită peste [photobooth-app](https://github.com/photobooth-app/photobooth-app) și [digiCamControl](https://github.com/dukus/digiCamControl). Fișierele lor nu sunt modificate: tot ce e nou se adaugă la pornire.

![Modelele incluse](docs/modele.jpg)

**Stare:** prototip funcțional, testat pe un calculator cu Canon G600 și instalat pe un laptop cu Canon SELPHY CP1300, ambele cu Nikon Z5.

## Cuprins
- [Ce face](#ce-face)
- [Ce îți trebuie](#ce-îți-trebuie)
- [Instalare](#instalare)
- [Folosire](#folosire)
- [Pregătirea unui eveniment](#pregătirea-unui-eveniment)
- [Rame proprii](#rame-proprii)
- [Print](#print)
- [Setările aparatului](#setările-aparatului)
- [Unde se salvează](#unde-se-salvează)
- [Cum funcționează](#cum-funcționează)
- [Fișierele](#fișierele)
- [Probleme cunoscute](#probleme-cunoscute)
- [Securitate și date personale](#securitate-și-date-personale)
- [Înainte de eveniment](#înainte-de-eveniment)
- [Raspberry Pi](#raspberry-pi)

## Ce face
- **Poză**, **Colaj** (3 poze) și **Bumerang**, cu imagine live și numărătoare inversă de 3 secunde.
- **Șablonul se alege după poză**, cu previzualizare pe poza invitatului. „Alt model” redeschide alegerea.
- **10 șabloane incluse:** 4 de nuntă, 4 de botez și 2 simple.
- **Pagina „Pregătește evenimentul”:** schimbi numele, data, orice alt text și modelele, fără comenzi și fără repornire.
- **Print 10×15 fără chenar** din butonul „Tipărește”, cu pauză între foi ca să nu iasă dubluri.
- **Mod pentru invitați:** ecran complet, în română, cu Admin ascuns.

## Ce îți trebuie
| | Testat cu |
|---|---|
| Sistem | Windows 11, PowerShell 5.1, Microsoft Edge |
| Aparat | Nikon Z5, prin USB |
| Imprimantă | Canon G600 series sau Canon SELPHY CP1300, cu driverul Canon |
| Python | 3.13 |
| photobooth-app | 9.2.2 |
| digiCamControl | 2.1.7 |

Alte aparate suportate de digiCamControl ar trebui să meargă, dar nu au fost testate. Pentru alte imprimante, vezi [Print](#print).

Șabloanele folosesc fonturile Gabriola, Palatino Linotype și Georgia, incluse în Windows.

## Instalare
Pe un laptop cu Windows 11 și internet:

1. **Imprimanta:** instaleaz-o cu driverul complet de pe site-ul producătorului. Driverul generic din Windows poate să nu ofere 10×15 fără chenar.
2. **Folderul:** pune-l într-un loc obișnuit, de exemplu `C:\Cabina`, nu în OneDrive. Vine din pachetul făcut pe calculatorul vechi (vezi mai jos) sau de aici, din *Code > Download ZIP*, dezarhivat.
3. **Dublu clic pe `Instaleaza.cmd`.** Dacă Windows avertizează, *More info > Run anyway*.
4. Conectează aparatul pe USB, pornește-l și deschide **`Verifica.cmd`**.
5. **Schimbă parola de Admin.** Cea implicită a aplicației este `0000`.

`Instaleaza.cmd` pune doar ce lipsește și întreabă înainte de fiecare program: Microsoft Edge, Python 3.13 și, dacă e prea vechi, Microsoft Visual C++ (toate prin WinGet), photobooth-app 9.2.2 (în folderul `venv`) și digiCamControl 2.1.7 (de pe SourceForge, pornit numai dacă fișierul e identic cu cel testat). Apoi activează serverul web din digiCamControl, te lasă să alegi imprimanta și face setările cabinei. Se poate rula din nou oricând; păstrează evenimentul și setările, iar o instalare întreruptă se reia. Ce s-a afișat rămâne în `date\instalare.log`.

`Verifica.cmd` nu schimbă nimic și nu tipărește. Arată ce e în regulă și ce lipsește: programe, fonturi, aparat, imprimantă, setările 10×15, loc pe disc, alimentare și firewall.

### Mutarea pe alt calculator
Pe calculatorul vechi, rulează:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\fa_pachet.ps1
```

Rezultă `Cabina foto - pachet.zip`, cu programul, ramele proprii și evenimentul curent, **fără** poze, parole sau jurnale. Copiază-l pe un stick, dezarhivează-l pe laptop și rulează `Instaleaza.cmd`. Nu copia folderul `venv`: nu merge pe alt calculator.

**Dacă schimbi locul sau numele folderului**, rulează din nou `Instaleaza.cmd`, fiindcă butonul de print ține minte calea.

## Folosire
| Dublu clic pe | Ce face |
|---|---|
| `Pregateste evenimentul.cmd` | deschide pagina cu textele și modelele |
| `Cabina pentru invitati.cmd` | pornește cabina pe tot ecranul; ieșire cu **Alt+F4** |
| `Porneste cabina.cmd` | pornește cabina într-o fereastră obișnuită de browser |

Fiecare pornește și digiCamControl, dacă e nevoie. **Fereastra neagră trebuie să rămână deschisă**, fiindcă ea ține cabina pornită. Dacă deschizi al doilea fișier cât cabina merge, se deschide doar pagina.

**Ce face invitatul:** apasă Poză sau Colaj, așteaptă numărătoarea, atinge modelul dorit, apoi Tipărește. Dacă nu alege nimic, rămâne primul model.

**Înapoi la configurare**, din ecranul de start:
- în fereastra obișnuită, butonul **⚙ Pregătește evenimentul**, jos în stânga;
- pe tot ecranul (invitați), **5 atingeri rapide în colțul din stânga jos**. Nu cere parolă, deci nu le arăta invitaților.

**Admin:** 5 clicuri rapide în colțul din dreapta sus al ecranului de start, apoi parola.

## Pregătirea unui eveniment
1. Deschide `Pregateste evenimentul.cmd`.
2. Alege **Nuntă**, **Botez** sau **Alt eveniment**. La primele două se bifează singure trei modele potrivite.
3. Scrie rândul mare și al doilea rând. Al doilea poate rămâne gol.
4. Bifează modelele. Cu cel mult patru, toate încap pe un singur rând la invitați.
5. Apasă **Salvează**. Jos apare „✓ Salvat”, cu ora. Butonul **Deschide cabina** e separat și te duce la ecranul de start. Ecranul de start își ia singur textul nou, în câteva secunde.

„Alt text doar pentru modelul acesta” pune alt text pe o singură ramă. Textele au cel mult 60 de caractere, iar cele lungi se micșorează ca să încapă. Pozele deja făcute păstrează textul vechi.

Același lucru din linia de comandă, cu cabina oprită, din `date`:

```powershell
..\venv\Scripts\python.exe ..\alegere.py --nume "Maria" --data "Botezul meu · 24.10.2026" --stiluri botez_roz botez_ursulet
```

| Nuntă | Botez | Simple |
|---|---|---|
| `nunta_eucalipt` | `botez_bleu` | `auriu` |
| `nunta_trandafiri` | `botez_roz` | `album` |
| `nunta_deco` | `botez_ursulet` | |
| `nunta_monogram` | `botez_porumbel` | |

## Rame proprii
1. Fă un folder în `date\userdata\rame`, de exemplu `rama_mea`, fără spații sau diacritice.
2. Pune în el două imagini PNG:

| Fișier | Dimensiune | Zona transparentă |
|---|---|---|
| `rama_poza.png` | 1800×1200 sau, pe verticală, 1200×1800 | o singură fereastră |
| `rama_colaj.png` | 1800×1200 | trei ferestre de 795×530 |

Colțul din stânga sus al ferestrelor de colaj: `(70, 50)`, `(935, 50)` și `(70, 620)`.

3. Deschide „Pregătește evenimentul”: rama apare în listă. Bifeaz-o și salvează.

**Atenție:** la `rama_poza.png`, doar fereastra pozei are voie să fie transparentă, chiar și parțial. Aplicația întinde poza peste tot dreptunghiul care cuprinde zonele transparente.

Pe ramele proprii pagina nu scrie text; textul trebuie să facă parte din imagine. Lista de modele e în `date\userdata\rame\modele.json` și poate fi editată și de mână.

### Rama de Crăciun
`rama_craciun.py` pune poza într-un glob de sticlă și scrie textul pe cer. Desenul original **nu e inclus**, fiindcă licența lui nu e cunoscută. Dacă îl ai, pune-l în `surse\craciun.webp` (720×1080, cu transparență). Fără el, modelul nu apare în listă.

## Print
`tipareste.ps1` trimite o pagină 10×15 (4×6 inch), fără chenar, cu extindere minimă și calitate înaltă. Nu schimbă setările implicite ale imprimantei. Acceptă imagini 3:2 pe orizontală sau verticală.

Probă fără hârtie, care verifică doar dacă driverul acceptă setările:

```powershell
powershell -NoProfile -STA -ExecutionPolicy Bypass -File .\tipareste.ps1 -Fisier "poza.jpg" -Simulare
```

Pentru alt tip de hârtie sau altă pauză între foi, cu cabina oprită, din `date`:

```powershell
..\venv\Scripts\python.exe ..\leaga_printul.py --hartie PhotoPaperPlusGlossy2 --pauza 20
```

Tipuri de hârtie: `OtherPhotoPaper3` (implicit), `GlossyPaperStandard`, `PhotoPaperPlusGlossy2`, `SuperPhotoSilky`, `PhotoPaperProLuster`, `MattePhoto`.

**Toată cabina în simulare:** setează variabila `CABINA_SIMULARE=1` înainte de pornire. Butonul „Tipărește” merge, dar nu iese nicio foaie.

**Altă imprimantă:** se alege în `Instaleaza.cmd`. Pentru driverul Canon G600 se folosesc setările lui, iar pentru restul cele standard din Windows, cu mărimea cea mai apropiată de 10×15 oferită de driver. Dacă nu există una, nu se tipărește nimic, iar `Verifica.cmd` arată eroarea. Dacă driverul nu confirmă printul fără chenar, apare doar un avertisment: fă o foaie de probă. Tipul de hârtie de mai sus contează numai la G600.

**Canon SELPHY CP1300:** folosește hârtia ei de 100×148 mm; poza umple foaia și pierde cam 1 mm la capete. Pauza implicită între foi este de 60 de secunde. **Are nevoie de driverul Canon**: cu driverul generic Microsoft IPP, simularea trecea, dar printurile rămâneau în coadă cu eroare. Oprește din meniul imprimantei funcția *Auto Power Down*, ca să nu se închidă în timpul evenimentului. Cu driverul Canon, printul din cabină a ieșit; dacă ajunge până la margine e încă de confirmat.

## Setările aparatului
Pentru Nikon Z5:

| Setare | Valoare | De ce |
|---|---|---|
| Selector | foto, mod P | în modul film, pozele ies la 1920×1080 |
| Calitate | JPEG Fine, L | cu RAW + JPEG se umple discul degeaba |
| Focus | AF-S | |
| AF-area mode | Auto-area AF | necesar pentru detectarea feței |
| a4 | Face and eye detection on | focus pe ochi; se pune doar din aparat |
| d4 Exposure delay mode | OFF | altfel poza se face cu până la 3 s întârziere |
| Timp de expunere | cel puțin 1/125 s | sub atât, oamenii ies mișcați |

Lasă loc deasupra capetelor și în colțuri, unde vine decorul ramelor.

## Unde se salvează
Totul e în `date\`, care nu ajunge în Git:

| Folder | Conținut |
|---|---|
| `media\processed_full` | pozele finale, cu ramă |
| `media\camera_original` | originalele JPG |
| `raw` | fișierele RAW, dacă aparatul e pe RAW + JPEG |
| `userdata\rame` | ramele, `modele.json` și `eveniment.json` |
| `config` | setările aplicației, inclusiv parola de Admin |
| `database`, `log` | baza de date și jurnalele |

## Cum funcționează
```text
Nikon --USB--> digiCamControl (5513) --> cabina.py + photobooth-app (127.0.0.1:8000) --> browser
                                                        |
                                                        +--> tipareste.ps1 --> imprimantă
```

- **`cabina.py`** pornește photobooth-app și ocolește câteva blocaje cu digiCamControl: primul cadru live gol, cererea de imagine live când aceasta merge deja și fișierele încă ocupate după transfer. Mărește și limita de timp pentru print, de la 6 la 40 de secunde.
- **Curățarea:** digiCamControl lasă în `%TEMP%` câte o copie a fiecărei poze. După circa 20 de secunde, copia JPG preluată se șterge, iar fișierul RAW se mută în `date\raw`.
- **`modele.py`** adaugă paginile proprii înaintea celor din aplicație și pune `modele.js` în pagina de start. La alegerea unui model, poza se reface din original; originalul rămâne neatins.
- **`eveniment.py`** desenează întâi toate ramele și abia apoi înlocuiește fișierele, ca o eroare să nu lase setul pe jumătate schimbat.
- **`sabloane.py`** desenează decorul ca SVG și îl transformă în PNG transparent cu Edge, fără fereastră.

| Adresă | Rol |
|---|---|
| `GET /cabina/modele` | modelele oferite invitaților |
| `GET /cabina/proba/{poza}/{stil}` | previzualizare cu poza invitatului |
| `POST /cabina/alege/{poza}/{stil}` | aplică modelul ales |
| `GET /cabina/pregatire` | pagina de pregătire |
| `GET /cabina/pregatire/date` | setările curente ale evenimentului |
| `POST /cabina/pregatire/proba` | previzualizarea unei rame cu text |
| `POST /cabina/pregatire/salveaza` | salvează evenimentul |
| `GET /cabina/versiune` | anunță ecranul de start că s-a schimbat evenimentul |

## Fișierele
| Fișier | Rol |
|---|---|
| `cabina.py` | pornirea aplicației și corecturile pentru digiCamControl |
| `modele.py`, `modele.js` | alegerea șablonului după poză |
| `eveniment.py`, `pregatire.html` | pagina „Pregătește evenimentul” |
| `alegere.py` | pregătirea evenimentului din linia de comandă |
| `sabloane.py` | cele 8 șabloane de nuntă și botez |
| `rama.py` | ramele simple și setările pentru poză și colaj |
| `rama_craciun.py` | rama de Crăciun |
| `Instaleaza.cmd`, `instaleaza.ps1` | instalarea pe un calculator nou |
| `Verifica.cmd`, `verifica.ps1` | verificarea calculatorului |
| `fa_pachet.ps1` | pachetul pentru mutarea pe alt calculator |
| `configureaza.py`, `leaga_printul.py`, `invitati.py` | setările inițiale, rulate de instalator |
| `tipareste.ps1` | printul |
| `porneste_cabina.ps1`, `deschide_pagina.ps1` | pornirea și deschiderea browserului |
| `testeaza.ps1` | probă rapidă cu aparatul: `.\testeaza.ps1 -Actiune image,collage` |

## Probleme cunoscute
| Problemă | Ce faci |
|---|---|
| „digiCamControl nu răspunde” | verifică serverul web din setările lui și portul 5513 |
| Totul s-a blocat, iar titlul ferestrei negre începe cu „Select” | apasă Esc în fereastra neagră; din versiunea actuală, un clic acolo nu mai oprește cabina |
| Nu apare imaginea live | verifică dacă aparatul e pornit și cablul USB, apoi repornește cabina |
| Pozele ies la 1920×1080 | aparatul e pe film; pune-l pe foto |
| Se văd texte vechi după Salvează | ecranele deschise se actualizează în circa o secundă; dacă nu, reîncarcă pagina cu F5. Pozele făcute înainte de salvare păstrează textul vechi |
| Nu iese foaia | verifică hârtia, coada de print și `date\log`; o nouă apăsare e ignorată 20 de secunde |
| „Take one more!” e în engleză | text din photobooth-app, netradus |
| O ramă proprie nu apare | lipsește unul dintre cele două fișiere PNG |

**La actualizarea photobooth-app** retestează tot. `cabina.py` și `modele.py` depind de părți interne ale versiunii 9.2.2, de aceea versiunea e fixată în `requirements.txt`.

**Netestat încă:** funcționarea mai multe ore la rând, printul cu imprimanta oprită sau fără hârtie, alte aparate și alte imprimante.

## Securitate și date personale
- Cabina ascultă doar pe `127.0.0.1`, deci se deschide numai de pe calculatorul ei.
- **Serverul digiCamControl acceptă conexiuni din toată rețeaua, fără parolă.** Folosește o rețea de încredere, cu firewallul Windows pornit, și închide programul după eveniment.
- Pagina de pregătire nu cere parolă. În ecranul complet invitații nu au bară de adrese, dar cineva cu acces la tastatură o poate deschide.
- `date\` conține pozele invitaților și parola de Admin. Nu îl urca în Git și nu îl trimite nimănui.
- Bifează în aplicație doar grafica pe care ai dreptul să o folosești la evenimente plătite.

## Înainte de eveniment
- [ ] `Verifica.cmd` fără nimic roșu
- [ ] textele și modelele salvate, cu o poză și un colaj de probă
- [ ] un print real din butonul „Tipărește”
- [ ] hârtie și cerneală de rezervă
- [ ] aparatul la priză și cardul gol
- [ ] parola de Admin schimbată
- [ ] loc liber pe disc
- [ ] o repetiție de cel puțin 30 de minute

## Raspberry Pi
**Nu merge încă pe Raspberry Pi.** Acum e făcută pentru Windows. Ce ar trebui schimbat:

| Acum, pe Windows | Pe Raspberry Pi |
|---|---|
| digiCamControl | gphoto2, pe care photobooth-app îl suportă direct |
| `tipareste.ps1` | print prin CUPS, dacă există driver pentru imprimantă pe procesor ARM |
| Edge pentru rame și ecran complet | Chromium |
| fonturile Windows | fonturi libere incluse în proiect |
| lansatoarele `.cmd` și `.ps1` | un serviciu pornit odată cu sistemul |

Alegerea șablonului, pagina de pregătire și ramele sunt în Python și JavaScript, deci se pot păstra în mare parte. De verificat întâi: driverul imprimantei și imaginea live de la aparat prin gphoto2.

## Licențe
Codul din acest depozit este distribuit sub [licența MIT](LICENSE). photobooth-app are tot licența MIT, iar digiCamControl are licența lui proprie; niciunul nu e inclus aici.
