/* ==========================================================================
   Jaay · scripts du site (vitrine, assistant, espace vendeuse)
   Sécurité : tout texte venant du serveur est inséré avec textContent, jamais innerHTML.
   Les seules chaînes HTML/SVG insérées sont les illustrations constantes ci-dessous.
   ========================================================================== */
"use strict";

const API = {
  produits: "https://ixtuaovf2adc4cp6cdbe7wxgbe0yxacs.lambda-url.us-east-1.on.aws/",
  photo: "https://4tragqz5nwnetmqz3fehog2nxu0qrdel.lambda-url.us-east-1.on.aws/",
  assistant: "https://zjyylabelhde3oesj3kvekgkha0becep.lambda-url.us-east-1.on.aws/",
  validation: "https://gexmoen6xhq5oamlk3yesw4r5q0wrwej.lambda-url.us-east-1.on.aws/",
};

const RAYONS = {
  "fruits-legumes": { nom: "Fruits, légumes & céréales", court: "Fruits & céréales", photo: "mangues", accroche: "Niayes, Casamance, Saloum" },
  epices: { nom: "Épices & condiments", court: "Épices", photo: "bissap-seche", accroche: "Bissap, nététou, guedj, kinkéliba" },
  tissus: { nom: "Tissus", court: "Tissus", photo: "wax", accroche: "Wax, bazin riche, pagnes" },
  artisanat: { nom: "Artisanat", court: "Artisanat", photo: "panier", accroche: "Tressé et gravé à la main" },
  cosmetiques: { nom: "Cosmétiques", court: "Beauté", photo: "karite", accroche: "Karité, savon noir, henné, huiles" },
};
const TEINTES_AVATAR = ["#2c2a7a", "#a3123a", "#c4552b", "#1d7a55", "#b5677a", "#8a5a00", "#4a47b8"];

/* ---------- Outils ---------- */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
function el(tag, props = {}, ...enfants) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "text") e.textContent = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  enfants.flat().forEach(c => c !== null && c !== undefined && e.append(c));
  return e;
}
const prixF = n => Number(n).toLocaleString("fr-FR").replace(/ | /g, " ") + " F";
const majuscule = s => (s || "").replace(/(^|[\s-])\p{L}/gu, m => m.toUpperCase());
const sansAccent = s => (s || "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
function teinteAvatar(nom) {
  let h = 0; for (const c of nom || "?") h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return TEINTES_AVATAR[h % TEINTES_AVATAR.length];
}
function avatar(nom, classe = "avatar") {
  const a = el("span", { class: classe, text: (nom || "?").trim().charAt(0).toUpperCase(), "aria-hidden": "true" });
  a.style.setProperty("--a", teinteAvatar(nom));
  return a;
}
async function requete(url, options = {}) {
  const r = await fetch(url, options);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(j.erreur || j.reponse || "erreur " + r.status); e.statut = r.status; throw e; }
  return j;
}
const poster = (url, corps, entetes = {}) =>
  requete(url, { method: "POST", headers: { "Content-Type": "application/json", ...entetes }, body: JSON.stringify(corps) });

function toast(texte, type = "ok") {
  let zone = $(".toasts");
  if (!zone) { zone = el("div", { class: "toasts", role: "status", "aria-live": "polite" }); document.body.append(zone); }
  const t = el("div", { class: "toast " + type, text: texte });
  zone.append(t);
  setTimeout(() => t.remove(), 4200);
}

/* Texte enrichi sûr : seul **gras** est interprété, le reste reste du texte. */
function texteRiche(conteneur, texte) {
  String(texte || "").split(/(\*\*[^*]+\*\*)/g).forEach(part => {
    if (/^\*\*[^*]+\*\*$/.test(part)) conteneur.append(el("strong", { text: part.slice(2, -2) }));
    else if (part) conteneur.append(document.createTextNode(part));
  });
  return conteneur;
}

/* ---------- Icônes d'interface (constantes, dessinées pour Jaay) ---------- */
const SVG = {
  etoile: '<svg viewBox="0 0 64 64"><path d="M32 6l7 18 19 1-15 12 5 19-16-11-16 11 5-19L6 25l19-1z" fill="#f2a81d"/></svg>',
  ia: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/></svg>',
  fleche: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  envoyer: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12l16-8-6 16-2.5-6.5z"/></svg>',
  micro: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="2.5" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3.5"/></svg>',
  stop: '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12" rx="2.5"/></svg>',
  son: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9.5h3.5L12 5v14l-4.5-4.5H4z"/><path d="M16 9a4.5 4.5 0 0 1 0 6M18.8 6.3a8.5 8.5 0 0 1 0 11.4"/></svg>',
  muet: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9.5h3.5L12 5v14l-4.5-4.5H4z"/><path d="M16.5 9.5l5 5M21.5 9.5l-5 5"/></svg>',
  loupe: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>',
  photo: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/></svg>',
};
function svg(nom) {
  const t = document.createElement("template");
  t.innerHTML = SVG[nom] || SVG.etoile;   // constante du fichier, jamais une donnée reçue
  const s = t.content.firstChild;
  s.setAttribute("aria-hidden", "true");
  return s;
}
/* Photos réelles (prises par l'équipe, réencodées en WebP sans métadonnées) */
const PHOTOS = [[/bissap/, /poudre/, "bissap-seche"], [/bissap/, null, "bissap-poudre"], [/mangue/, null, "mangues"],
  [/bazin/, null, "bazin"], [/wax|pagne/, null, "wax"], [/panier|raphia/, null, "panier"], [/karite/, null, "karite"],
  [/selim|diar/, null, "poivre-selim"], [/oignon/, null, "oignons"], [/calebasse/, null, "calebasse"],
  [/thiouraye|encens/, null, "encens"]];
/* Catalogue du marché (produits tilene-*) : la photo porte le nom du produit,
   ex. tilene-gombo -> assets/photos/gombo.webp. Ajouter ici chaque photo livrée. */
const PHOTOS_MARCHE = new Set([
  "anis-etoile", "arachides", "bol-bois", "brocart", "canari", "cannelle", "citronnelle", "citrons-verts",
  "clou-girofle", "crepe-chanel", "crepe-jazz", "curcuma", "dentelle", "dentelle-nigeriane", "encensoir", "gingembre",
  "gombo", "gongo", "guedj", "henne", "huile-amande", "huile-argan", "huile-coco", "khol",
  "kinkeliba", "madd", "manioc", "masque-bois", "menthe", "mortier-pilon", "natte", "netetou",
  "ngoune-ngoune", "niebe", "pagne-manjak", "pain-de-singe", "palman", "patates-douces", "piment-frais", "poivre-noir",
  "sac-tresse", "safran", "sandales-cuir", "soie", "tamarin", "tie-dye", "tissu-perle", "tomates",
  "verveine", "voile-brode", "voile-coton", "yet"]);
/* Produits du marché montrés avec une photo de l'équipe déjà en place */
const ALIAS_MARCHE = { "bazin-getzner": "bazin" };
function photoDe(p) {
  const id = String(p.id || "");
  if (id.startsWith("tilene-")) { const f = id.slice(7); return PHOTOS_MARCHE.has(f) ? f : (ALIAS_MARCHE[f] || null); }
  const n = sansAccent(p.produit || "");
  for (const [oui, non, f] of PHOTOS) if (oui.test(n) && !(non && non.test(n))) return f;
  return null;
}
function image(fichier, alt = "", classe = "") {
  return el("img", { src: `assets/photos/${fichier}.webp`, alt, class: classe || undefined, loading: "lazy", decoding: "async" });
}
function visuel(p, classe = "illus") {
  const rayon = RAYONS[p.rayon] ? p.rayon : "epices";
  const f = photoDe(p);
  if (f) return el("div", { class: `${classe} photo motif-${rayon}` }, el("div", { class: "cadre" }, image(f, p.produit || "")));
  // Pas encore de photo du produit : la photo de son rayon, annoncée comme telle
  return el("div", { class: `${classe} ambiance motif-${rayon}` },
    el("div", { class: "cadre" }, image(`rayon-${rayon}`)),
    el("span", { class: "photo-rayon", text: "Photo du rayon" }));
}

/* ---------- Thème clair / sombre ---------- */
function bascule() {
  const b = $("#theme"); if (!b) return;
  const maj = () => {
    const sombre = document.documentElement.dataset.theme === "dark";
    b.setAttribute("aria-pressed", String(sombre));
    b.setAttribute("aria-label", sombre ? "Passer en mode clair" : "Passer en mode sombre");
    b.title = b.getAttribute("aria-label");
    const meta = $('meta[name="theme-color"]'); if (meta) meta.content = sombre ? "#0f0d24" : "#fbf6ec";
  };
  b.addEventListener("click", () => {
    const suivant = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.classList.add("transition-theme");
    document.documentElement.dataset.theme = suivant;
    try { localStorage.setItem("jaay-theme", suivant); } catch {}
    maj(); setTimeout(() => document.documentElement.classList.remove("transition-theme"), 500);
  });
  maj();
}

/* ---------- Comportements communs ---------- */
function enteteVivant() {
  const barre = el("div", { class: "progression", "aria-hidden": "true" });
  document.body.prepend(barre);
  const avance = () => barre.style.setProperty("--p", Math.min(1, scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight)));
  avance(); addEventListener("scroll", avance, { passive: true });
  const tete = $(".entete");
  if (tete && !tete.classList.contains("defile")) {
    const maj = () => tete.classList.toggle("defile", scrollY > 8);
    maj(); addEventListener("scroll", maj, { passive: true });
  }
  const burger = $(".burger"), nav = $(".nav");
  if (burger && nav) {
    burger.addEventListener("click", () => {
      const ouvert = nav.classList.toggle("ouvert");
      burger.setAttribute("aria-expanded", ouvert);
    });
    $$("a", nav).forEach(a => a.addEventListener("click", () => nav.classList.remove("ouvert")));
  }
}
const observateur = "IntersectionObserver" in window ? new IntersectionObserver(entrees => {
  entrees.forEach(e => { if (e.isIntersecting) { e.target.classList.add("vu"); observateur.unobserve(e.target); } });
}, { threshold: .12 }) : null;
function reveler(racine = document) {
  $$(".revele:not(.vu)", racine).forEach(e => observateur ? observateur.observe(e) : e.classList.add("vu"));
}
function compter(elem, cible) {
  const debut = performance.now(), duree = 1100;
  const pas = t => {
    const k = Math.min(1, (t - debut) / duree), v = Math.round(cible * (1 - Math.pow(1 - k, 3)));
    elem.textContent = v.toLocaleString("fr-FR");
    if (k < 1) requestAnimationFrame(pas);
  };
  requestAnimationFrame(pas);
}

/* ---------- Assistant (widget + page dédiée) ---------- */
const SUGGESTIONS = ["Quel est votre produit le moins cher ?", "Avez-vous du bissap à moins de 1 500 F ?",
  "Je cherche un cadeau artisanal", "Quels tissus avez-vous ?"];
/* ---------- Voix de l'assistant ----------
   Dictée : reconnaissance vocale du navigateur (Web Speech API), quand elle existe.
   Lecture : synthèse vocale du navigateur, en français. Rien n'est enregistré par Jaay. */
const Reconnaissance = window.SpeechRecognition || window.webkitSpeechRecognition;
const voix = {
  active: (() => { try { return localStorage.getItem("jaay-voix") === "1"; } catch { return false; } })(),
  lire(texte) {
    if (!("speechSynthesis" in window) || !texte) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(texte.replace(/\*\*/g, "").replace(/\bF CFA\b|\bF\b(?=\s|$|[.,;])/g, "francs CFA"));
    u.lang = "fr-FR"; u.rate = 1.02;
    const fr = speechSynthesis.getVoices().filter(v => v.lang?.startsWith("fr"));
    u.voice = fr.find(v => /natural|neural|google|amelie|audrey|denise|julie/i.test(v.name)) || fr[0] || null;
    setTimeout(() => speechSynthesis.speak(u), 60);   // Chrome perd parfois un speak() lancé juste après cancel()
  },
  taire() { if ("speechSynthesis" in window) speechSynthesis.cancel(); },
};

function discussion(conteneur, { avecFermer = false, onFermer } = {}) {
  const fil = el("div", { class: "fil", "aria-live": "polite" });
  const champ = el("input", { maxlength: "300", placeholder: "Posez votre question…", autocomplete: "off", "aria-label": "Votre question" });
  const bouton = el("button", { type: "submit", "aria-label": "Envoyer" }, svg("envoyer"));
  const micro = Reconnaissance ? el("button", { class: "micro-chat", type: "button", "aria-label": "Dicter votre question", title: "Dicter votre question" }, svg("micro")) : null;
  const formulaire = el("form", { class: "saisie" }, micro, champ, bouton);
  const hautParleur = "speechSynthesis" in window ? el("button", { class: "voix-chat", type: "button" }) : null;
  const majHautParleur = () => {
    if (!hautParleur) return;
    hautParleur.replaceChildren(svg(voix.active ? "son" : "muet"));
    hautParleur.setAttribute("aria-pressed", String(voix.active));
    hautParleur.setAttribute("aria-label", voix.active ? "Ne plus lire les réponses à voix haute" : "Lire les réponses à voix haute");
    hautParleur.title = hautParleur.getAttribute("aria-label");
  };
  hautParleur?.addEventListener("click", () => {
    voix.active = !voix.active;
    try { localStorage.setItem("jaay-voix", voix.active ? "1" : "0"); } catch {}
    if (!voix.active) voix.taire(); else voix.lire("Lecture à voix haute activée.");
    majHautParleur();
  });
  majHautParleur();
  const sugg = el("div", { class: "suggestions" });
  const tete = el("div", { class: "chat-tete motif-tissus" },
    el("span", { class: "avatar-ia" }, svg("ia")),
    el("div", {}, el("b", { text: "Jaay, l'assistant du marché" }), el("small", { text: "Répond à partir des produits publiés" })),
    hautParleur,
    avecFermer ? el("button", { class: "fermer-chat", type: "button", "aria-label": "Fermer", text: "✕", onclick: onFermer }) : null);
  conteneur.append(tete, fil, sugg, formulaire,
    el("p", { class: "chat-note", text: "IA générative (Amazon Bedrock) protégée par un garde-fou : ni livraison ni remise promises." + (micro ? " Dictée et lecture vocale : fonctions de votre navigateur." : "") }));

  const msg = (texte, qui, meta) => {
    const m = texteRiche(el("div", { class: "msg " + qui }), texte);
    if (meta) m.append(el("span", { class: "meta-msg", text: meta }));
    if (qui.startsWith("jaay") && "speechSynthesis" in window)
      m.append(el("button", { class: "ecouter", type: "button", "aria-label": "Écouter cette réponse", title: "Écouter", onclick: () => voix.lire(texte) }, svg("son")));
    fil.append(m); fil.scrollTop = fil.scrollHeight;
    return m;
  };
  msg("Bonjour ! Je suis Jaay. Demandez-moi un produit, un prix ou une idée de cadeau : je vous réponds à partir du catalogue des vendeuses de Tilène.", "jaay");
  SUGGESTIONS.forEach(s => sugg.append(el("button", { type: "button", text: s, onclick: () => envoyer(s) })));

  async function envoyer(question) {
    question = question.trim();
    if (!question) return;
    sugg.hidden = true;
    msg(question, "client");
    champ.value = ""; champ.disabled = bouton.disabled = true;
    const ecrit = el("div", { class: "ecrit", "aria-label": "Jaay écrit" }, el("i"), el("i"), el("i"));
    fil.append(ecrit); fil.scrollTop = fil.scrollHeight;
    const t0 = performance.now();
    try {
      const r = await poster(API.assistant, { question });
      const meta = r.issue === "bloque_garde_fou" ? "Garde-fou" : `Répondu en ${((performance.now() - t0) / 1000).toFixed(1)} s`;
      msg(r.reponse, r.issue === "bloque_garde_fou" ? "jaay refus" : "jaay", meta);
      if (voix.active) voix.lire(r.reponse);
    } catch (e) {
      msg("Je suis momentanément indisponible. Réessayez dans un instant.", "jaay erreur");
    } finally {
      ecrit.remove(); champ.disabled = bouton.disabled = false; champ.focus();
    }
  }
  formulaire.addEventListener("submit", e => { e.preventDefault(); envoyer(champ.value); });

  // Dictée : on parle, le texte s'écrit dans le champ, puis la question part toute seule
  if (micro) {
    let ecoute = null;
    micro.addEventListener("click", () => {
      if (ecoute) { ecoute.stop(); return; }
      voix.taire();
      ecoute = new Reconnaissance();
      ecoute.lang = "fr-FR"; ecoute.interimResults = true; ecoute.maxAlternatives = 1;
      let final = "";
      ecoute.onresult = e => {
        let provisoire = "";
        for (let i = e.resultIndex; i < e.results.length; i++) {
          if (e.results[i].isFinal) final += e.results[i][0].transcript; else provisoire += e.results[i][0].transcript;
        }
        champ.value = (final + provisoire).slice(0, 300);
      };
      ecoute.onerror = e => { if (e.error === "not-allowed") toast("Autorisez le micro pour dicter votre question", "ko"); };
      ecoute.onend = () => {
        micro.classList.remove("ecoute"); micro.setAttribute("aria-label", "Dicter votre question");
        champ.placeholder = "Posez votre question…"; ecoute = null;
        if (final.trim()) envoyer(final);
      };
      micro.classList.add("ecoute"); micro.setAttribute("aria-label", "Arrêter la dictée");
      champ.value = ""; champ.placeholder = "Je vous écoute…";
      ecoute.start();
    });
  }
  return { envoyer, champ };
}
function widgetAssistant() {
  const lanceur = el("button", { class: "lanceur", type: "button", "aria-haspopup": "dialog" },
    el("span", { class: "pastille" }, svg("ia")), el("span", { text: "Demander à Jaay" }));
  const panneau = el("section", { class: "panneau", role: "dialog", "aria-label": "Assistant Jaay", hidden: true });
  document.body.append(lanceur, panneau);
  let chat = null;
  const ouvrir = question => {
    if (!chat) chat = discussion(panneau, { avecFermer: true, onFermer: fermer });
    panneau.hidden = false; lanceur.hidden = true;
    if (question) chat.envoyer(question); else chat.champ.focus();
  };
  function fermer() { panneau.hidden = true; lanceur.hidden = false; lanceur.focus(); }
  lanceur.addEventListener("click", () => ouvrir());
  addEventListener("keydown", e => { if (e.key === "Escape" && !panneau.hidden) fermer(); });
  $$("[data-ouvrir-assistant]").forEach(b => b.addEventListener("click", e => { e.preventDefault(); ouvrir(); }));
  return { ouvrir };
}

/* ---------- Vitrine ---------- */
async function vitrine() {
  const assistant = widgetAssistant();
  const grille = $("#grille");
  grille.replaceChildren(...Array.from({ length: 6 }, () =>
    el("div", { class: "squelette", "aria-hidden": "true" }, el("div", { class: "a" }), el("div", { class: "b" }), el("div", { class: "c" }))));

  let produits = [];
  try { produits = (await requete(API.produits)).produits || []; }
  catch { grille.replaceChildren(el("div", { class: "vide" }, el("b", { text: "Le catalogue fait une pause" }), "Réessayez dans un instant.")); }
  produits.forEach(p => { p.vendeuse = majuscule(p.vendeuse); p.prix = Number(p.prix) || 0; });

  // Chiffres du héros
  const vendeuses = [...new Set(produits.map(p => p.vendeuse).filter(Boolean))];
  const rayonsActifs = new Set(produits.map(p => p.rayon));
  compter($("#n-produits"), produits.length);
  compter($("#n-vendeuses"), vendeuses.length);
  compter($("#n-rayons"), rayonsActifs.size);

  // L'étal de l'accueil : quatre produits avec leur vraie photo, de rayons différents, tirés à chaque visite
  const etal = $("#etal");
  if (etal) {
    const vus = new Set(), choisis = [];
    const melange = produits.filter(photoDe).sort(() => Math.random() - .5);
    for (const passe of [true, false]) for (const p of melange) {
      if (choisis.length >= 4 || vus.has(photoDe(p)) || choisis.includes(p)) continue;
      if (passe && choisis.some(c => c.rayon === p.rayon)) continue;
      vus.add(photoDe(p)); choisis.push(p);
    }
    const moinsCher = [...produits].filter(p => p.prix > 0).sort((a, b) => a.prix - b.prix)[0];
    etal.replaceChildren(...choisis.map((p, i) => {
      const c = el("button", { class: "cliche", type: "button", onclick: () => ouvrirFiche(p), "aria-label": `${p.produit}, ${prixF(p.prix)}` },
        image(photoDe(p), ""), el("b", { text: p.produit }),
        el("small", {}, prixF(p.prix), el("i", { text: " / " + (p.unite || "pièce") })));
      c.style.setProperty("--d", .15 + i * .12 + "s");
      return c;
    }), moinsCher ? el("div", { class: "bulle-ia", "aria-hidden": "true" }, el("b", { text: "Jaay répond" }),
      `« Le moins cher ? ${moinsCher.produit}, ${prixF(moinsCher.prix)} ${moinsCher.unite ? "par " + moinsCher.unite : "pièce"}, chez ${moinsCher.vendeuse || "une vendeuse"}. »`) : null);
  }

  // Bannière « À la une » : un produit avec photo, qui change à chaque visite
  const une = $("#une");
  const avecPhoto = produits.filter(photoDe);
  if (une && avecPhoto.length) {
    const p = avecPhoto[Math.floor(Math.random() * avecPhoto.length)];
    une.replaceChildren(image(photoDe(p), p.produit, "fond"),
      el("div", { class: "texte-une" },
        el("span", { class: "surtitre", text: "À la une aujourd'hui" }),
        el("h3", { text: p.produit }),
        el("p", { text: (p.description || "").split(/(?<=\.)\s/)[0] }),
        el("div", { class: "bas-une" },
          el("span", { class: "prix-une" }, prixF(p.prix), el("small", { text: " / " + (p.unite || "pièce") })),
          el("button", { class: "btn safran", type: "button", onclick: () => ouvrirFiche(p) }, "Voir la fiche", svg("fleche")),
          el("span", { class: "vendeuse-mini" }, avatar(p.vendeuse), "chez " + (p.vendeuse || "une vendeuse")))));
    une.hidden = false;
  }

  // Le crieur : bandeau défilant des prix
  const piste = $("#piste");
  if (piste && produits.length) {
    const items = produits.map(p => el("span", {}, p.produit, el("b", { text: prixF(p.prix) })));
    piste.replaceChildren(...items, ...items.map(i => i.cloneNode(true)));
    piste.style.setProperty("--duree", Math.max(30, items.length * 4.2) + "s");
  }

  // Rayons
  const zoneRayons = $("#rayons");
  zoneRayons.replaceChildren(...Object.entries(RAYONS).map(([cle, r], i) => {
    const n = produits.filter(p => p.rayon === cle).length;
    const b = el("button", { class: `rayon motif-${cle} revele`, type: "button" },
      image(`rayon-${cle}`, "", "fond-rayon"),
      el("span", { class: "illus-rayon" }, image(r.photo, "")),
      el("span", {}, el("h3", { text: r.nom }), el("small", { text: n ? `${n} produit${n > 1 ? "s" : ""} · ${r.accroche}` : r.accroche })));
    b.style.setProperty("--d", i * 0.07 + "s");
    b.addEventListener("click", () => { filtre.rayon = cle; filtre.n = PAGE; majPuces(); afficher(); $("#catalogue").scrollIntoView(); });
    return b;
  }));

  // Raccourcis de l'accueil : chaque rayon, avec sa photo
  const allerAuRayon = cle => { filtre.rayon = cle; filtre.n = PAGE; majPuces(); afficher(); $("#catalogue").scrollIntoView(); };
  $("#raccourcis")?.replaceChildren(...Object.entries(RAYONS).map(([cle, r]) => {
    const n = produits.filter(p => p.rayon === cle).length;
    return el("a", { href: "#catalogue", onclick: e => { e.preventDefault(); allerAuRayon(cle); } },
      image(r.photo, ""), r.court, n ? el("i", { text: String(n) }) : null);
  }));
  $("#recherche-accueil")?.addEventListener("keydown", e => {
    if (e.key !== "Enter") return;
    e.preventDefault();
    $("#recherche").value = filtre.texte = e.target.value; filtre.rayon = ""; filtre.n = PAGE;
    majPuces(); afficher(); $("#catalogue").scrollIntoView();
  });

  // Catalogue : filtres
  const PAGE = 12;
  const filtre = { rayon: "", texte: "", tri: "pertinence", n: PAGE };
  const plus = el("button", { class: "btn fantome plus", type: "button", hidden: true,
    onclick: () => { filtre.n += PAGE; afficher(); } });
  grille.after(plus);
  const puces = $("#puces");
  function majPuces() {
    puces.replaceChildren(...[["", "Tout", produits.length], ...Object.entries(RAYONS).map(([k, r]) => [k, r.court, produits.filter(p => p.rayon === k).length])]
      .map(([k, nom, n]) => el("button", { class: "puce", type: "button", "aria-pressed": String(filtre.rayon === k),
        onclick: () => { filtre.rayon = k; filtre.n = PAGE; majPuces(); afficher(); } }, nom, el("i", { text: n }))));
  }
  $("#recherche").addEventListener("input", e => { filtre.texte = e.target.value; filtre.n = PAGE; afficher(); });
  $("#tri").addEventListener("change", e => { filtre.tri = e.target.value; filtre.n = PAGE; afficher(); });

  function afficher() {
    const t = sansAccent(filtre.texte.trim());
    let liste = produits.filter(p => (!filtre.rayon || p.rayon === filtre.rayon) &&
      (!t || sansAccent([p.produit, p.description, p.vendeuse, RAYONS[p.rayon]?.nom].join(" ")).includes(t)));
    if (filtre.tri === "pertinence") liste.sort((a, b) => !!photoDe(b) - !!photoDe(a));
    if (filtre.tri === "prix-asc") liste.sort((a, b) => a.prix - b.prix);
    if (filtre.tri === "prix-desc") liste.sort((a, b) => b.prix - a.prix);
    if (filtre.tri === "nom") liste.sort((a, b) => a.produit.localeCompare(b.produit, "fr"));
    if (!liste.length) {
      grille.replaceChildren(el("div", { class: "vide" }, el("b", { text: "Rien de tel sur les étals… pour l'instant" }),
        "Essayez un autre mot, ou ", el("a", { href: "#", text: "demandez à l'assistant", onclick: e => { e.preventDefault(); assistant.ouvrir(filtre.texte ? `Avez-vous ${filtre.texte} ?` : ""); } }), "."));
      return;
    }
    const visibles = liste.slice(0, filtre.n);
    grille.replaceChildren(...visibles.map((p, i) => {
      const c = carte(p); c.classList.add("revele"); c.style.setProperty("--d", Math.min(i % PAGE, 8) * 0.05 + "s"); return c;
    }));
    const reste = liste.length - visibles.length;
    plus.hidden = reste <= 0;
    plus.replaceChildren(`Afficher ${Math.min(reste, PAGE)} produits de plus`, el("small", { text: `${visibles.length} sur ${liste.length}` }));
    reveler(grille);
  }
  function carte(p) {
    const ill = visuel(p);
    ill.append(el("span", { class: "etiquette" }, prixF(p.prix), el("small", { text: "/ " + (p.unite || "pièce") })));
    return el("button", { class: "carte", type: "button", onclick: () => ouvrirFiche(p), "aria-label": `${p.produit}, ${prixF(p.prix)}` },
      ill,
      el("span", { class: "voir", "aria-hidden": "true" }, "Voir la fiche", svg("fleche")),
      el("div", { class: "corps" },
        el("span", { class: "rayon-mini", text: RAYONS[p.rayon]?.nom || p.rayon }),
        el("h3", { text: p.produit }),
        el("p", { class: "extrait", text: p.description || "" }),
        el("div", { class: "pied" }, el("span", { class: "vendeuse-mini" }, avatar(p.vendeuse), p.vendeuse || "Vendeuse"),
          el("span", { class: "rayon-mini", text: "Voir →" }))));
  }

  // Fiche produit
  const fiche = $("#fiche");
  function ouvrirFiche(p) {
    const ill = visuel(p);
    fiche.replaceChildren(
      el("button", { class: "fermer", type: "button", "aria-label": "Fermer", text: "✕", onclick: () => fiche.close() }),
      el("div", { class: "fiche-grille" }, ill,
        el("div", { class: "texte" },
          el("span", { class: "surtitre", text: RAYONS[p.rayon]?.nom || "" }),
          el("h2", { text: p.produit }),
          el("div", { class: "grand-prix" }, prixF(p.prix), el("small", { text: " / " + (p.unite || "pièce") })),
          el("p", { class: "desc", text: p.description || "" }),
          el("div", { class: "vendeuse-mini" }, avatar(p.vendeuse), "Vendu par " + (p.vendeuse || "une vendeuse de Tilène")),
          el("div", { class: "garanties" },
            el("span", { text: "Fiche relue et validée par la vendeuse" }),
            el("span", { text: "Prix affiché fixé par elle, au marché Tilène" })),
          el("div", { class: "actions" },
            el("button", { class: "btn bissap", type: "button", onclick: () => { fiche.close(); assistant.ouvrir(`Parlez-moi du produit « ${p.produit} »`); } },
              svg("ia"), "Poser une question")))));
    fiche.showModal();
  }
  fiche.addEventListener("click", e => { if (e.target === fiche) fiche.close(); });

  // Vendeuses
  const zoneV = $("#liste-vendeuses");
  zoneV.replaceChildren(...vendeuses.map((nom, i) => {
    const siens = produits.filter(p => p.vendeuse === nom);
    const rayons = [...new Set(siens.map(p => RAYONS[p.rayon]?.court).filter(Boolean))];
    const carteV = el("article", { class: "vendeuse revele" }, avatar(nom), el("h3", { text: nom }),
      el("p", { text: rayons.join(" · ") }), el("span", { class: "compte", text: `${siens.length} produit${siens.length > 1 ? "s" : ""}` }));
    carteV.style.setProperty("--d", i * 0.06 + "s");
    return carteV;
  }));

  majPuces(); afficher(); reveler();
}

/* ---------- Message vocal de la vendeuse (palier 6 : Amazon Transcribe) ----------
   Enregistrement dans le navigateur (MediaRecorder) ou fichier audio. Le son est envoyé
   tel quel dans S3 ; la transcription et l'extraction du prix se font côté AWS. */
function enregistreurVocal() {
  const bouton = $("#enregistrer"), titre = $("#vocal-titre"), aide = $("#vocal-aide"), chrono = $("#chrono");
  const lecteur = $("#ecoute"), barres = $$("#onde i"), boite = $("#vocal"), fichierAudio = $("#fichier-vocal");
  const DUREE_MAX = 30, FORMATS = [["audio/mp4", "mp4"], ["audio/webm;codecs=opus", "webm"], ["audio/webm", "webm"], ["audio/ogg;codecs=opus", "ogg"]];
  let valeur = null, rec = null, flux = null, minuteur = null, anim = null, debut = 0;

  const formatDe = type => {
    type = (type || "").toLowerCase();
    if (/mp4|m4a|aac/.test(type)) return "mp4";
    if (/webm/.test(type)) return "webm";
    if (/mpeg|mp3/.test(type)) return "mp3";
    if (/ogg/.test(type)) return "ogg";
    if (/wav/.test(type)) return "wav";
    return null;
  };
  const etat = (classe, t, a) => { boite.className = "vocal " + classe; titre.textContent = t; aide.textContent = a; };
  function garder(blob, format, libelle) {
    valeur = { blob, format };
    if (lecteur.src) URL.revokeObjectURL(lecteur.src);
    lecteur.src = URL.createObjectURL(blob); lecteur.hidden = false;
    etat("pret", "Message vocal prêt", libelle);
    bouton.replaceChildren(svg("micro")); bouton.setAttribute("aria-label", "Réenregistrer");
  }
  function effacer() {
    valeur = null; lecteur.hidden = true; lecteur.removeAttribute("src"); chrono.textContent = "0:00";
    etat("", "Message vocal", "Appuyez et dites : produit, prix, unité");
  }
  async function demarrer() {
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { toast("Votre navigateur n'enregistre pas le son : choisissez un fichier audio", "ko"); return; }
    try { flux = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
    catch { toast("Autorisez le micro pour enregistrer votre message", "ko"); return; }
    const [mime] = FORMATS.find(([m]) => MediaRecorder.isTypeSupported(m)) || [""];
    rec = new MediaRecorder(flux, mime ? { mimeType: mime } : {});
    const morceaux = [];
    rec.ondataavailable = e => e.data.size && morceaux.push(e.data);
    rec.onstop = () => {
      flux.getTracks().forEach(p => p.stop()); clearInterval(minuteur); cancelAnimationFrame(anim);
      barres.forEach(b => b.style.setProperty("--h", ".15"));
      const type = rec.mimeType || mime || "audio/webm", format = formatDe(type);
      const blob = new Blob(morceaux, { type });
      if (blob.size < 2000 || !format) { effacer(); toast("Message trop court, réessayez", "ko"); }
      else garder(blob, format, `Enregistré (${chrono.textContent}) : réécoutez avant d'envoyer`);
      rec = null;
    };
    // Petite onde animée pendant l'enregistrement
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const an = ctx.createAnalyser(); an.fftSize = 64;
      ctx.createMediaStreamSource(flux).connect(an);
      const data = new Uint8Array(an.frequencyBinCount);
      const tour = () => { an.getByteFrequencyData(data);
        barres.forEach((b, i) => b.style.setProperty("--h", (0.15 + data[2 + i * 2] / 300).toFixed(2)));
        anim = requestAnimationFrame(tour); };
      tour();
    } catch {}
    rec.start(); debut = Date.now();
    etat("ecoute", "J'écoute…", "Ex. : « Bissap de Kaolack, mille deux cents francs le sachet »");
    bouton.replaceChildren(svg("stop")); bouton.setAttribute("aria-label", "Arrêter l'enregistrement");
    minuteur = setInterval(() => {
      const s = Math.floor((Date.now() - debut) / 1000);
      chrono.textContent = `0:${String(s).padStart(2, "0")}`;
      if (s >= DUREE_MAX) rec?.stop();
    }, 250);
  }
  bouton.addEventListener("click", () => rec ? rec.stop() : demarrer());
  fichierAudio.addEventListener("change", () => {
    const f = fichierAudio.files[0]; fichierAudio.value = "";
    if (!f) return;
    const format = formatDe(f.type) || formatDe(f.name.split(".").pop());
    if (!format) { toast("Format audio non reconnu (m4a, mp3, webm, ogg ou wav)", "ko"); return; }
    if (f.size > 10e6) { toast("Fichier trop lourd (10 Mo maximum)", "ko"); return; }
    garder(f, format, f.name);
  });
  effacer();
  return { valeur: () => valeur, effacer };
}

/* ---------- Page assistant ---------- */
function pageAssistant() {
  const chat = discussion($("#discussion"));
  const q = new URLSearchParams(location.search).get("q");
  if (q) chat.envoyer(q.slice(0, 300)); else chat.champ.focus();
}

/* ---------- Espace vendeuse ---------- */
function espaceVendeuse() {
  const code = () => sessionStorage.getItem("jaay-code") || "";
  const appel = corps => poster(API.validation, corps, { "x-jaay-code": code() });
  const etat = $("#etat");
  let produits = [], vue = "brouillon";

  $("#connexion").addEventListener("submit", async e => {
    e.preventDefault();
    sessionStorage.setItem("jaay-code", $("#code").value.trim());
    $("#code").value = "";
    await charger();
  });
  $("#deconnexion").addEventListener("click", () => { sessionStorage.removeItem("jaay-code"); location.reload(); });
  $$(".compteur").forEach(b => b.addEventListener("click", () => { vue = b.dataset.vue; afficher(); }));

  async function charger() {
    etat.className = "message-etat"; etat.textContent = "Ouverture de votre espace…";
    try {
      produits = (await appel({ action: "lister" })).produits || [];
      produits.forEach(p => { p.vendeuse = majuscule(p.vendeuse); });
      $("#porte").hidden = true; $("#tableau").hidden = false; etat.textContent = "";
      afficher();
    } catch (err) {
      sessionStorage.removeItem("jaay-code");
      $("#porte").hidden = false; $("#tableau").hidden = true;
      etat.className = "message-etat erreur";
      etat.textContent = err.statut === 401 ? "Code incorrect. Vérifiez-le auprès de la coopérative." : "Connexion impossible : " + err.message;
    }
  }

  function afficher() {
    const n = s => produits.filter(p => p.statut === s).length;
    [["brouillon", "#c-brouillon"], ["publie", "#c-publie"], ["signale", "#c-signale"]].forEach(([s, id]) => compter($(id), n(s)));
    $$(".compteur").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.vue === vue)));
    const liste = produits.filter(p => p.statut === vue);
    const zone = $("#liste");
    const textesVides = { brouillon: "Aucune fiche à valider. Ajoutez un produit avec une photo : Jaay prépare la fiche pour vous.",
      publie: "Aucun produit publié pour l'instant.", signale: "Aucun produit écarté par la modération." };
    zone.replaceChildren(...(liste.length ? liste.map(ficheVendeuse) : [el("div", { class: "vide" }, el("b", { text: "Tout est à jour" }), textesVides[vue])]));
  }

  function ficheVendeuse(p) {
    const contenu = el("div", { class: "contenu" },
      el("div", { class: "ligne-titre" }, el("h3", { text: p.produit || "Produit sans nom" }),
        el("span", { class: "statut " + p.statut, text: { brouillon: "À valider", publie: "En ligne", signale: "Écarté" }[p.statut] || p.statut })));
    const indices = el("div", { class: "indices" });
    if (p.vendeuse) indices.append(el("span", {}, "Vendeuse : ", el("b", { text: p.vendeuse })));
    if (p.transcription) indices.append(el("span", {}, "Message vocal : ", el("b", { text: "« " + p.transcription + " »" })));
    if (p.etiquettes?.length) indices.append(el("span", {}, "Vu sur la photo : ", el("b", { text: p.etiquettes.slice(0, 6).join(", ") })));
    if (indices.childNodes.length) contenu.append(indices);
    const fiche = el("article", { class: "fiche-v " + p.statut }, visuel(p), contenu);

    if (p.statut === "signale") {
      contenu.append(el("p", { class: "alerte", text: "Écarté par la modération : " + (p.motif_signalement || "photo non reconnue") + ". Déposez une nouvelle photo." }));
      return fiche;
    }
    if (p.statut === "publie") {
      contenu.append(el("p", { text: `${prixF(p.prix)} / ${p.unite || "pièce"} · ${RAYONS[p.rayon]?.nom || p.rayon}` }),
        el("p", { class: "indices", text: p.description || "" }),
        el("div", { class: "actions" }, el("button", { class: "btn fantome petit", type: "button", text: "Retirer du catalogue",
          onclick: async e => { if (await action(e.currentTarget, { action: "retirer", id: p.id })) { toast("Produit retiré du catalogue"); p.statut = "brouillon"; afficher(); } } })));
      return fiche;
    }
    // Brouillon : relecture puis publication
    const champ = (lib, input, classe) => el("label", { class: "champ " + (classe || "") }, el("span", { text: lib }), input);
    const nom = el("input", { required: true, maxlength: "80" }); nom.value = p.produit || "";
    const prix = el("input", { type: "number", min: "1", max: "1000000", step: "1", required: true, inputmode: "numeric" }); prix.value = p.prix ?? "";
    const unite = el("input", { maxlength: "20", placeholder: "kg, sachet…" }); unite.value = p.unite || "";
    const rayon = el("select", { required: true });
    Object.entries(RAYONS).forEach(([v, r]) => { const o = el("option", { value: v, text: r.nom }); o.selected = v === p.rayon; rayon.append(o); });
    const desc = el("textarea", { rows: "4", maxlength: "600", required: true, placeholder: "2 ou 3 phrases qui donnent envie…" });
    desc.value = p.description || "";
    const blocDesc = champ("Description", desc, "large redaction");
    const rediger = el("button", { class: "btn clair petit", type: "button" }, svg("ia"), "Proposer une description");
    rediger.addEventListener("click", async () => {
      blocDesc.classList.add("en-cours");
      const r = await action(rediger, { action: "rediger", id: p.id });
      blocDesc.classList.remove("en-cours");
      if (r) { desc.value = r.description; toast("Description proposée : relisez-la avant de publier"); }
    });
    const publier = el("button", { class: "btn bissap petit", type: "submit" }, "Valider et publier", svg("fleche"));
    const f = el("form", {},
      champ("Produit", nom), champ("Prix (F CFA)", prix), champ("Unité", unite), champ("Rayon", rayon), blocDesc,
      el("div", { class: "actions" }, rediger, publier));
    f.addEventListener("submit", async e => {
      e.preventDefault();
      const r = await action(publier, { action: "publier", id: p.id, produit: nom.value.trim(), prix: Number(prix.value),
        unite: unite.value.trim(), rayon: rayon.value, description: desc.value.trim() });
      if (r) { toast("Publié ! Le produit est en ligne."); Object.assign(p, { statut: "publie", produit: nom.value, prix: Number(prix.value), unite: unite.value, rayon: rayon.value, description: desc.value }); afficher(); }
    });
    contenu.append(f);
    return fiche;
  }

  async function action(bouton, corps) {
    bouton.disabled = true;
    try { return await appel(corps); }
    catch (err) { toast(err.message, "ko"); return null; }
    finally { bouton.disabled = false; }
  }

  // Dépôt d'un nouveau produit : photo -> S3 (lien temporaire), fiche brouillon -> jaay-produits
  const zone = $("#zone-photo"), fichier = $("#photo"), apercu = $("#apercu");
  zone.addEventListener("click", e => { if (e.target !== fichier) fichier.click(); });
  zone.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fichier.click(); } });
  ["dragenter", "dragover"].forEach(t => zone.addEventListener(t, e => { e.preventDefault(); zone.classList.add("survol"); }));
  ["dragleave", "drop"].forEach(t => zone.addEventListener(t, e => { e.preventDefault(); zone.classList.remove("survol"); }));
  zone.addEventListener("drop", e => { if (e.dataTransfer.files[0]) { fichier.files = e.dataTransfer.files; montrer(); } });
  fichier.addEventListener("change", montrer);
  function montrer() {
    const f = fichier.files[0];
    if (!f) return;
    if (f.type !== "image/jpeg") { toast("Choisissez une photo au format JPEG", "ko"); fichier.value = ""; return; }
    const img = el("img", { alt: "Aperçu de la photo" });
    img.src = URL.createObjectURL(f);
    apercu.replaceChildren(img, el("span", { text: f.name }));
  }
  const vocal = enregistreurVocal();
  $("#depot").addEventListener("submit", async e => {
    e.preventDefault();
    const f = fichier.files[0], b = $("#deposer"), v = vocal.valeur();
    const produit = $("#d-produit").value.trim(), unite = $("#d-unite").value.trim();
    if (!f) { toast("Ajoutez d'abord une photo du produit", "ko"); return; }
    if (!v && !produit) { toast("Dites le produit dans un message vocal, ou écrivez son nom", "ko"); $("#d-produit").focus(); return; }
    b.disabled = true;
    try {
      // 1. Liens de dépôt temporaires (photo, et vocal si présent) pour un nouvel identifiant
      const lien = await requete(API.photo + (v ? "?vocal=" + v.format : ""));
      // 2. La fiche brouillon d'abord, puis les fichiers qui déclenchent Rekognition et Transcribe
      const fiche = { id: lien.id, photo: lien.key, vendeuse: $("#d-vendeuse").value.trim() };
      if (produit) fiche.produit = produit;
      if (unite || !v) fiche.unite = unite || "pièce";
      await poster(API.produits, fiche);
      const envoi = await fetch(lien.url, { method: "PUT", headers: { "Content-Type": "image/jpeg" }, body: f });
      if (!envoi.ok) throw new Error("photo refusée (" + envoi.status + ")");
      if (v) {
        const envoiVocal = await fetch(lien.url_vocal, { method: "PUT", headers: { "Content-Type": lien.content_type_vocal },
          body: new Blob([v.blob], { type: lien.content_type_vocal }) });
        if (!envoiVocal.ok) throw new Error("vocal refusé (" + envoiVocal.status + ")");
      }
      toast(v ? "Photo et vocal reçus : Jaay transcrit votre message et prépare la fiche (environ 30 s)"
              : "Photo reçue : Jaay analyse l'image et prépare la fiche");
      e.target.reset(); vocal.effacer();
      apercu.replaceChildren(svg("photo"), el("span", { text: "Glissez une photo ici ou cliquez" }));
      // La transcription prend quelques dizaines de secondes : on recharge plusieurs fois
      [6, 20, 40, 70].forEach(s => setTimeout(charger, s * 1000));
    } catch (err) { toast("Envoi impossible : " + err.message, "ko"); }
    finally { b.disabled = false; }
  });

  if (code()) charger();
}

/* ---------- Démarrage ---------- */
document.addEventListener("DOMContentLoaded", () => {
  enteteVivant(); bascule();
  $$("[data-svg]").forEach(n => n.replaceWith(svg(n.dataset.svg)));
  const page = document.body.dataset.page;
  if (page === "vitrine") vitrine();
  if (page === "assistant") pageAssistant();
  if (page === "vendeuse") espaceVendeuse();
  reveler();
});
