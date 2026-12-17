// Palier 7 : espace vendeuse (validation) et assistant clients.
// Sécurité côté page : tout texte venant du serveur est inséré avec textContent (jamais innerHTML),
// le code vendeuse reste en sessionStorage (effacé à la fermeture de l'onglet).
"use strict";
const URL_VALIDATION = "https://4ohlu2wbwkiqqmxoxmbsft6lqe0ybekx.lambda-url.us-east-1.on.aws/";
const URL_ASSISTANT = "https://yorj74xedggqenb2fep7drxpje0fyprt.lambda-url.us-east-1.on.aws/";
const RAYONS = { "fruits-legumes": "Fruits et légumes", epices: "Épices", tissus: "Tissus",
                 artisanat: "Artisanat", cosmetiques: "Cosmétiques" };

const $ = (s, r = document) => r.querySelector(s);
function el(tag, props = {}, ...enfants) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") e.className = v; else if (k === "text") e.textContent = v; else e.setAttribute(k, v);
  }
  enfants.forEach(c => c && e.append(c));
  return e;
}

async function post(url, corps, entetes = {}) {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", ...entetes },
                               body: JSON.stringify(corps) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.erreur || "erreur " + r.status);
  return j;
}

/* ---------- Espace vendeuse ---------- */
function vendeuse() {
  const code = () => sessionStorage.getItem("jaay-code") || "";
  const appel = corps => post(URL_VALIDATION, corps, { "x-jaay-code": code() });
  const etat = $("#etat");

  $("#connexion").addEventListener("submit", e => {
    e.preventDefault();
    sessionStorage.setItem("jaay-code", $("#code").value.trim());
    $("#code").value = "";
    charger();
  });
  $("#deconnexion").addEventListener("click", () => { sessionStorage.removeItem("jaay-code"); location.reload(); });

  async function charger() {
    etat.textContent = "Chargement…";
    try {
      const { produits } = await appel({ action: "lister" });
      $("#connexion").hidden = true; $("#espace").hidden = false;
      const liste = $("#liste"); liste.replaceChildren();
      produits.forEach(p => liste.append(carte(p)));
      etat.textContent = produits.length ? "" : "Aucun produit pour le moment.";
    } catch (err) {
      sessionStorage.removeItem("jaay-code");
      $("#connexion").hidden = false; $("#espace").hidden = true;
      etat.textContent = err.message;
    }
  }

  function carte(p) {
    const c = el("article", { class: "carte " + p.statut });
    c.append(el("div", { class: "entete" },
      el("b", { text: p.produit || "(produit sans nom)" }),
      el("span", { class: "badge " + p.statut, text: p.statut })));
    if (p.vendeuse) c.append(el("p", { class: "meta", text: "Vendeuse : " + p.vendeuse }));
    if (p.transcription) c.append(el("p", { class: "meta", text: "Message vocal : « " + p.transcription + " »" }));
    if (p.etiquettes?.length) c.append(el("p", { class: "meta", text: "Vu sur la photo : " + p.etiquettes.join(", ") }));

    if (p.statut === "signale") {
      c.append(el("p", { class: "alerte", text: "Écarté par la modération : " + (p.motif_signalement || "photo non reconnue") +
                                                ". Il ne peut pas être publié ; déposez une nouvelle photo." }));
      return c;
    }
    if (p.statut === "publie") {
      c.append(el("p", { text: `${p.prix} F CFA / ${p.unite || "pièce"} · ${RAYONS[p.rayon] || p.rayon}` }),
               el("p", { class: "desc", text: p.description || "" }));
      const b = el("button", { class: "sec", type: "button", text: "Retirer du catalogue" });
      b.onclick = async () => { await action(b, { action: "retirer", id: p.id }); charger(); };
      c.append(b);
      return c;
    }
    // Brouillon : formulaire de relecture
    const f = el("form", { class: "fiche" });
    const champ = (lib, input) => el("label", {}, el("span", { text: lib }), input);
    const nom = el("input", { required: "", maxlength: "80" }); nom.value = p.produit || "";
    const prix = el("input", { type: "number", min: "1", max: "1000000", step: "1", required: "" }); prix.value = p.prix ?? "";
    const unite = el("input", { maxlength: "20", placeholder: "kg, sachet, pièce…" }); unite.value = p.unite || "";
    const rayon = el("select", { required: "" });
    Object.entries(RAYONS).forEach(([v, t]) => { const o = el("option", { value: v, text: t }); o.selected = v === p.rayon; rayon.append(o); });
    const desc = el("textarea", { rows: "4", maxlength: "600", required: "", placeholder: "Description (2 ou 3 phrases)" });
    desc.value = p.description || "";
    const rediger = el("button", { type: "button", class: "sec", text: "✨ Proposer une description" });
    rediger.onclick = async () => {
      const r = await action(rediger, { action: "rediger", id: p.id });
      if (r) desc.value = r.description;
    };
    const publier = el("button", { type: "submit", text: "Valider et publier" });
    f.onsubmit = async e => {
      e.preventDefault();
      const r = await action(publier, { action: "publier", id: p.id, produit: nom.value, prix: Number(prix.value),
                                        unite: unite.value, rayon: rayon.value, description: desc.value });
      if (r) charger();
    };
    f.append(champ("Produit", nom), champ("Prix (F CFA)", prix), champ("Unité", unite), champ("Rayon", rayon),
             champ("Description", desc), el("div", { class: "actions" }, rediger, publier));
    c.append(f);
    return c;
  }

  async function action(bouton, corps) {
    const t = bouton.textContent; bouton.disabled = true; bouton.textContent = "…";
    try { return await appel(corps); }
    catch (err) { alert(err.message); return null; }
    finally { bouton.disabled = false; bouton.textContent = t; }
  }

  if (code()) charger();
}

/* ---------- Assistant ---------- */
function assistant() {
  const fil = $("#fil");
  const bulle = (texte, qui) => { fil.append(el("div", { class: "bulle " + qui, text: texte })); fil.scrollTop = fil.scrollHeight; };
  bulle("Bonjour ! Je réponds aux questions sur les produits publiés du marché Tilène.", "jaay");
  $("#question").addEventListener("submit", async e => {
    e.preventDefault();
    const champ = $("#q"), q = champ.value.trim();
    if (!q) return;
    bulle(q, "client"); champ.value = ""; champ.disabled = true;
    try { bulle((await post(URL_ASSISTANT, { question: q })).reponse, "jaay"); }
    catch (err) { bulle("Désolé, l'assistant est indisponible (" + err.message + ").", "jaay erreur"); }
    finally { champ.disabled = false; champ.focus(); }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  if (document.body.dataset.page === "vendeuse") vendeuse();
  if (document.body.dataset.page === "assistant") assistant();
});
