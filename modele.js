// Dupa poza sau colaj: invitatul alege sablonul vazand propria poza in fiecare.
(() => {
  const stil = document.createElement('style');
  stil.textContent = `
    #alege-model { position: fixed; inset: 0; z-index: 9000; background: #f6f3ee; color: #3d3a36;
      display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4vh; padding: 3vh 2vw;
      font-family: inherit; user-select: none; }
    #alege-model h1 { font-size: clamp(28px, 4.4vw, 76px); line-height: 1.1; margin: 0; font-weight: 600; text-align: center; }
    #alege-model .lista { display: flex; flex-wrap: wrap; justify-content: center; gap: 2vw; width: 100%; }
    #alege-model button { flex: 0 1 var(--lat, 30%); min-width: 220px; border: 0; padding: 0 0 1.4vh; background: #fff; border-radius: 14px;
      overflow: hidden; cursor: pointer; box-shadow: 0 6px 24px #0003; font: inherit; color: inherit; }
    #alege-model button:active, #alege-model button.ales { outline: 6px solid #7b9a80; }
    #alege-model img { display: block; width: 100%; aspect-ratio: 3 / 2; object-fit: contain; background: #e6e1d9; }
    #alege-model span { display: block; padding-top: 1.4vh; font-size: clamp(18px, 1.9vw, 34px); }
    #alege-model.lucreaza { pointer-events: none; }
    #alege-model.lucreaza button:not(.ales) { opacity: .35; }
    #alt-model { position: fixed; top: 24px; right: 24px; z-index: 8000; border: 0; border-radius: 16px; padding: 18px 28px;
      font-family: inherit; font-weight: 600; font-size: clamp(20px, 1.9vw, 36px); line-height: 1.3; color: #fff; background: #5f7f66; cursor: pointer; box-shadow: 0 4px 14px #0004; }
    #pregatire { position: fixed; left: 20px; bottom: 20px; z-index: 7000; padding: 10px 18px; border-radius: 12px; background: #000a; color: #fff;
      font: 600 17px 'Segoe UI', sans-serif; text-decoration: none; }
    body.dupa-poza .action-button-delete { display: none !important; }`;
  document.head.append(stil);

  let curent = null;
  const scoate = () => document.querySelectorAll('#alege-model, #alt-model').forEach((e) => e.remove());

  function butonAltModel(id, modele) {
    const b = document.createElement('button');
    b.id = 'alt-model';
    b.textContent = 'Alt model';
    b.onclick = () => arata(id, modele);
    document.body.append(b);
  }

  function arata(id, modele) {
    scoate();
    const ecran = document.createElement('div');
    ecran.id = 'alege-model';
    const titlu = document.createElement('h1');
    titlu.textContent = 'Alegeți modelul';
    const lista = document.createElement('div');
    lista.className = 'lista';
    lista.style.setProperty('--lat', Math.min(30, Math.max(21, 92 / modele.length - 2)) + '%'); // 4 modele incap pe un rand
    for (const m of modele) {
      const b = document.createElement('button');
      const img = document.createElement('img');
      img.src = `/cabina/proba/${id}/${m.stil}`;
      img.alt = '';
      const nume = document.createElement('span');
      nume.textContent = m.eticheta;
      b.append(img, nume);
      b.onclick = async () => {
        ecran.classList.add('lucreaza');
        b.classList.add('ales');
        titlu.textContent = 'Se pregătește poza…';
        try {
          const r = await fetch(`/cabina/alege/${id}/${m.stil}`, { method: 'POST' });
          if (!r.ok) throw new Error(r.status);
          await new Promise((gata) => setTimeout(gata, 400)); // pagina incarca poza noua
          if (curent === id) { scoate(); butonAltModel(id, modele); }
        } catch {
          ecran.classList.remove('lucreaza');
          b.classList.remove('ales');
          titlu.textContent = 'Nu a mers. Mai încercați o dată.';
        }
      };
      lista.append(b);
    }
    ecran.append(titlu, lista);
    document.body.append(ecran);
  }

  async function verifica() {
    const id = location.hash.match(/^#\/itempresenter\/([0-9a-f-]{36})/)?.[1] ?? null;
    if (id === curent) return;
    curent = id;
    scoate();
    document.body.classList.toggle('dupa-poza', !!id);
    if (!id) return;
    try {
      const [item, modele] = await Promise.all(
        [`/api/mediacollection/${id}`, '/cabina/modele'].map((u) => fetch(u).then((r) => r.json())));
      if (curent === id && modele.length > 1 && ['image', 'collage'].includes(item.media_type)) arata(id, modele);
    } catch (e) { console.warn('alegerea modelului nu e disponibila', e); }
  }

  // butonul Delete nu are o clasa proprie; il recunosc dupa pictograma
  function ascundeStergerea() {
    if (!curent) return;
    for (const i of document.querySelectorAll('#q-app button .q-icon')) {
      if (i.textContent.trim() === 'delete') i.closest('button').classList.add('action-button-delete');
    }
  }
  setInterval(() => { verifica(); ascundeStergerea(); }, 200); // aplicatia schimba adresa fara eveniment

  // intoarcerea la configurare: buton vizibil in fereastra obisnuita; la invitati, 5 atingeri in coltul din stanga jos
  const PREGATIRE = '/cabina/pregatire';
  const laStart = () => /^(#\/)?$/.test(location.hash);
  if (new URLSearchParams(location.search).has('invitati')) localStorage.setItem('cabina-invitati', '1'); // ecranul complet are profilul lui
  const invitati = localStorage.getItem('cabina-invitati') === '1';
  if (!invitati) {
    const a = document.createElement('a');
    a.id = 'pregatire';
    a.href = PREGATIRE;
    a.textContent = '⚙ Pregătește evenimentul';
    document.body.append(a);
    setInterval(() => { a.hidden = !laStart(); a.style.display = a.hidden ? 'none' : ''; }, 200);
  }
  let atingeri = [];
  document.addEventListener('pointerdown', (e) => {
    if (!laStart() || e.clientX > 130 || e.clientY < innerHeight - 130) { atingeri = []; return; }
    atingeri = [...atingeri.filter((t) => e.timeStamp - t < 3000), e.timeStamp];
    if (atingeri.length >= 5) location.href = PREGATIRE;
  }, true);

  // dupa salvarea unui eveniment, orice ecran deschis isi schimba textul pe loc, si in timpul unei poze
  let versiune = null, intreaba = false;
  async function improspateaza() {
    if (intreaba) return;
    intreaba = true;
    try {
      const v = await fetch('/cabina/versiune', { cache: 'no-store' }).then((r) => r.json());
      if (v !== versiune) {
        const nou = await fetch('/api/config', { cache: 'no-store' }).then((r) => r.json());
        const magazin = document.querySelector('#q-app').__vue_app__.config.globalProperties.$pinia.state.value['configuration-store'];
        Object.assign(magazin.configuration.uisettings, nou.uisettings);
        versiune = v;
      }
    } catch { /* cabina e oprita sau pagina inca se incarca; mai incearca */ }
    intreaba = false;
  }
  setInterval(improspateaza, 1000);
  for (const e of ['pageshow', 'focus']) addEventListener(e, improspateaza);
  document.addEventListener('visibilitychange', improspateaza); // in fundal, browserul rareste verificarile
})();
