import math
import streamlit as st
import matplotlib.pyplot as plt

st.set_page_config(page_title="SolarFarm ERSEI", page_icon="☀️", layout="wide")

PANNEAUX = {
    "Mono 450 Wc (Économique)": {"p_w": 450, "surface_m2": 2.10, "prix_mad": 1150},
    "Mono 550 Wc (Standard Ferme)": {"p_w": 550, "surface_m2": 2.58, "prix_mad": 1380},
    "TOPCon 620 Wc (Haute densité)": {"p_w": 620, "surface_m2": 2.85, "prix_mad": 1620},
}

st.title("☀️ حاسبة الطاقة الشمسية للضيعات والفيرمات (ERSEI)")
st.caption("أداة محاكاة أولية لتقدير عدد الألواح، المساحة، التكلفة، التوفير السنوي، وفترة الاسترجاع.")

col_in, col_out = st.columns([1, 1.35], gap="large")

with col_in:
    st.subheader("📥 معطيات الضيعة والمستخدم")
    surface_ha = st.number_input("مساحة الضيعة / الفيرمة (ha)", min_value=0.1, value=5.0, step=0.5)
    surface_dispo_m2 = st.number_input("المساحة المخصصة للألواح (m²)", min_value=10.0, value=400.0, step=20.0)
    conso_jour_kwh = st.number_input("الاستهلاك اليومي للطاقة (kWh/jour)", min_value=1.0, value=60.0, step=5.0)
    budget_mad = st.number_input("الميزانية المتاحة (MAD)", min_value=5000.0, value=180000.0, step=5000.0)

    with st.expander("⚙️ إعدادات تقنية واقتصادية (قابلة للتعديل)"):
        type_panneau = st.selectbox("نوع اللوح الشمسي", list(PANNEAUX.keys()), index=1)
        h_eq = st.slider("ساعات الإشعاع المكافئة (h/jour)", min_value=3.5, max_value=6.8, value=5.4, step=0.1)
        pr = st.slider("معامل الأداء PR (Pertes câbles, chaleur...)", min_value=0.65, max_value=0.90, value=0.80, step=0.01)
        k_espacement = st.slider("معامل التباعد بين الصفوف", min_value=1.2, max_value=2.2, value=1.6, step=0.1)
        tarif_mad_kwh = st.number_input("سعر الكيلوواط ساعة المرجعي (MAD/kWh)", min_value=0.5, value=1.45, step=0.05)
        ratio_bos = st.slider("نسبة التركيب والعاكس والكوابل (BOS)", min_value=0.25, max_value=0.80, value=0.45, step=0.05)

panneau = PANNEAUX[type_panneau]
p_panneau_kw = panneau["p_w"] / 1000.0

puissance_cible_kw = conso_jour_kwh / (h_eq * pr)
nb_requis = math.ceil(puissance_cible_kw / p_panneau_kw)

nb_max_surface = max(1, math.floor(surface_dispo_m2 / (panneau["surface_m2"] * k_espacement)))
cout_unitaire_global = panneau["prix_mad"] * (1.0 + ratio_bos)
nb_max_budget = max(0, math.floor(budget_mad / cout_unitaire_global))

nb_retenu = min(nb_requis, nb_max_surface, nb_max_budget if nb_max_budget > 0 else nb_requis)
if budget_mad < cout_unitaire_global:
    nb_retenu = 0

puissance_inst_kw = nb_retenu * p_panneau_kw
surface_occupee_m2 = nb_retenu * panneau["surface_m2"] * k_espacement
cout_total_mad = nb_retenu * cout_unitaire_global

prod_jour_kwh = puissance_inst_kw * h_eq * pr
autocons_jour_kwh = min(prod_jour_kwh, conso_jour_kwh)
economie_annuelle_mad = autocons_jour_kwh * 365.0 * tarif_mad_kwh

taux_couverture = min(100.0, (prod_jour_kwh / conso_jour_kwh) * 100.0) if conso_jour_kwh > 0 else 0.0
payback_ans = (cout_total_mad / economie_annuelle_mad) if economie_annuelle_mad > 0 else None

with col_out:
    st.subheader("📊 نتائج التحليل والقرار الذكي")

    if nb_retenu == 0:
        st.error("الميزانية المدخلة لا تكفي حتى لتركيب منظومة أولية واحدة بالمعطيات الحالية.")
    else:
        if nb_max_budget < nb_requis:
            st.warning(f"قيد الميزانية: المطلوب {nb_requis} لوحاً، والميزانية تسمح بـ {nb_max_budget} لوحاً كحد أقصى.")
        if nb_max_surface < nb_requis:
            st.warning(f"قيد المساحة: المساحة المخصصة ({surface_dispo_m2:.0f} m²) تكفي لـ {nb_max_surface} لوحاً فقط مع التباعد.")
        if nb_retenu >= nb_requis:
            st.success("المنظومة المقترحة تغطي الاحتياج اليومي ضمن حدود المساحة والميزانية.")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("عدد الألواح", f"{nb_retenu} لوح")
        m2.metric("القدرة المركبة", f"{puissance_inst_kw:.2f} kWc")
        m3.metric("التكلفة التقديرية", f"{cout_total_mad:,.0f} MAD")
        m4.metric("التوفير السنوي", f"{economie_annuelle_mad:,.0f} MAD")

        st.markdown(
            f"- **اللوح المختار:** {type_panneau}\n"
            f"- **المساحة الفعلية مع التباعد:** {surface_occupee_m2:.1f} m² (من أصل {surface_dispo_m2:.1f} m² داخل ضيعة {surface_ha:.1f} ha)\n"
            f"- **نسبة تغطية الاستهلاك اليومي:** {taux_couverture:.1f}%\n"
            f"- **فترة الاسترجاع التقديرية:** {f'{payback_ans:.1f} سنة' if payback_ans else 'غير متاحة'}"
        )

        annees = list(range(0, 16))
        flux_cumule = [-cout_total_mad + a * economie_annuelle_mad for a in annees]

        fig, ax = plt.subplots(figsize=(7, 3.3))
        ax.axhline(0, linestyle="--", linewidth=1)
        ax.plot(annees, flux_cumule, marker="o", linewidth=2)
        ax.set_title("Cumulative Cash Flow (MAD) - 15 Years")
        ax.set_xlabel("Year")
        ax.set_ylabel("MAD")
        ax.grid(True, alpha=0.3)
        st.pyplot(fig)

st.divider()
st.caption("ملاحظة أكاديمية: الأسعار ومعاملات BOS والإشعاع تقديرية لأغراض المحاكاة في عرض ERSEI.")
