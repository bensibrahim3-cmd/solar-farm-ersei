import math
import streamlit as st
import matplotlib.pyplot as plt

st.set_page_config(page_title="SolarFarm ERSEI", page_icon="☀️", layout="wide")

# CSS بسيط لمنع اقتطاع الأرقام في cartes metrics
st.markdown(
    """
    <style>
    [data-testid="stMetricValue"] {
        font-size: 1.55rem !important;
        white-space: nowrap !important;
        overflow: visible !important;
        text-overflow: clip !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

PANNEAUX = {
    "Mono 450 Wc (Économique)": {"p_w": 450, "surface_m2": 2.10, "prix_dh": 1150},
    "Mono 550 Wc (Standard Ferme)": {"p_w": 550, "surface_m2": 2.58, "prix_dh": 1380},
    "TOPCon 620 Wc (Haute densité)": {"p_w": 620, "surface_m2": 2.85, "prix_dh": 1620},
}

st.title("☀️ Calculateur Solaire pour Fermes & Exploitations (ERSEI)")
st.caption("Outil de pré-dimensionnement : nombre de panneaux, surface, coût, économies annuelles et retour sur investissement.")

col_in, col_out = st.columns([1, 1.45], gap="large")

with col_in:
    st.subheader("📥 Paramètres de l'exploitation")
    surface_ha = st.number_input("Surface de la ferme (ha)", min_value=0.1, value=14.5, step=0.5)
    surface_dispo_m2 = st.number_input("Surface dédiée aux panneaux (m²)", min_value=10.0, value=460.0, step=20.0)
    conso_jour_kwh = st.number_input("Consommation journalière (kWh/jour)", min_value=1.0, value=95.0, step=5.0)
    budget_dh = st.number_input("Budget disponible (DH)", min_value=5000.0, value=180000.0, step=5000.0)

    with st.expander("⚙️ Paramètres techniques & économiques"):
        type_panneau = st.selectbox("Type de panneau solaire", list(PANNEAUX.keys()), index=1)
        h_eq = st.slider("Ensoleillement équivalent (h/jour)", min_value=3.5, max_value=6.8, value=5.4, step=0.1)
        pr = st.slider("Performance Ratio (PR)", min_value=0.65, max_value=0.90, value=0.80, step=0.01)
        k_espacement = st.slider("Facteur d'espacement inter-rangées", min_value=1.2, max_value=2.2, value=1.6, step=0.1)
        tarif_dh_kwh = st.number_input("Tarif de référence (DH/kWh)", min_value=0.5, value=1.45, step=0.05)
        ratio_bos = st.slider("Part BOS (onduleur, câbles, pose)", min_value=0.25, max_value=0.80, value=0.45, step=0.05)

panneau = PANNEAUX[type_panneau]
p_panneau_kw = panneau["p_w"] / 1000.0

puissance_cible_kw = conso_jour_kwh / (h_eq * pr)
nb_requis = math.ceil(puissance_cible_kw / p_panneau_kw)

nb_max_surface = max(1, math.floor(surface_dispo_m2 / (panneau["surface_m2"] * k_espacement)))
cout_unitaire_global = panneau["prix_dh"] * (1.0 + ratio_bos)
nb_max_budget = max(0, math.floor(budget_dh / cout_unitaire_global))

nb_retenu = min(nb_requis, nb_max_surface, nb_max_budget if nb_max_budget > 0 else nb_requis)
if budget_dh < cout_unitaire_global:
    nb_retenu = 0

puissance_inst_kw = nb_retenu * p_panneau_kw
surface_occupee_m2 = nb_retenu * panneau["surface_m2"] * k_espacement
cout_total_dh = nb_retenu * cout_unitaire_global

prod_jour_kwh = puissance_inst_kw * h_eq * pr
autocons_jour_kwh = min(prod_jour_kwh, conso_jour_kwh)
economie_annuelle_dh = autocons_jour_kwh * 365.0 * tarif_dh_kwh

taux_couverture = min(100.0, (prod_jour_kwh / conso_jour_kwh) * 100.0) if conso_jour_kwh > 0 else 0.0
payback_ans = (cout_total_dh / economie_annuelle_dh) if economie_annuelle_dh > 0 else None

def fmt_dh(val):
    return f"{val:,.0f}".replace(",", " ") + " DH"

with col_out:
    st.subheader("📊 Résultats & décision")

    if nb_retenu == 0:
        st.error("Le budget saisi est insuffisant pour installer un système minimal.")
    else:
        if nb_max_budget < nb_requis:
            st.warning(f"Contrainte budget : {nb_requis} panneaux requis, maximum finançable = {nb_max_budget}.")
        if nb_max_surface < nb_requis:
            st.warning(f"Contrainte surface : {surface_dispo_m2:.0f} m² permettent au maximum {nb_max_surface} panneaux.")
        if nb_retenu >= nb_requis:
            st.success("Le système couvre le besoin journalier dans les limites de surface et de budget.")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Panneaux", f"{nb_retenu}")
        m2.metric("Puissance", f"{puissance_inst_kw:.2f} kWc")
        m3.metric("Coût estimé", fmt_dh(cout_total_dh))
        m4.metric("Économie / an", fmt_dh(economie_annuelle_dh))

        st.markdown(
            f"- **Panneau retenu :** {type_panneau}\n"
            f"- **Surface occupée (avec espacement) :** {surface_occupee_m2:.1f} m² / {surface_dispo_m2:.1f} m² (ferme : {surface_ha:.1f} ha)\n"
            f"- **Taux de couverture journalier :** {taux_couverture:.1f} %\n"
            f"- **Temps de retour estimé :** {f'{payback_ans:.1f} ans' if payback_ans else 'N/A'}"
        )

        annees = list(range(0, 16))
        flux_cumule = [-cout_total_dh + a * economie_annuelle_dh for a in annees]

        fig, ax = plt.subplots(figsize=(7.5, 3.4))
        ax.axhline(0, linestyle="--", linewidth=1)
        ax.plot(annees, flux_cumule, marker="o", linewidth=2)
        ax.set_title("Cash-flow cumulé (DH) sur 15 ans")
        ax.set_xlabel("Année")
        ax.set_ylabel("DH")
        ax.grid(True, alpha=0.3)
        st.pyplot(fig)

st.divider()
st.caption("Note académique : prix, BOS et irradiation sont indicatifs pour la simulation ERSEI.")
