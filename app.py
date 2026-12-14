from ui import banner, kpis, table, download, fr, st
from pipeline import audit_files, scenario, STEPS, TIMES
from generate import LAST

@st.cache_data(show_spinner=False)
def calculate(version):
    return scenario()

audit = audit_files()
snapshots, journal = calculate(tuple(audit.sha256))
banner("Ops média", "26 octobre · Paris", "Le bilan d’hier est-il publiable ?",
       "Cinq campagnes. Seules les journées complètes et contrôlées sont visibles dans le reporting.",
       "#27204D","#C7BBFF")
choices = ["08 h 00 · Collecte","08 h 36 · Retard","08 h 42 · Correction","08 h 48 · Rejeu"]
selection = st.radio("Arrêté simulé",choices,horizontal=True,label_visibility="collapsed")
index = choices.index(selection)
stage = STEPS[index]
snap = snapshots[stage]
lot = snap["lots"].iloc[-1]
mart = snap["mart"]
today = snap["candidate"].iloc[-5:]
kpis(("Bilan du 25 octobre",lot.etat, "Consolidation à "+TIMES[index]),
     ("Événements uniques",f"{lot.recus} / {lot.attendus}",f"{lot.brut-lot.recus} doublons écartés"),
     ("En quarantaine",lot.erreurs,"Clés après déduplication"),
     ("Journées validées",f"{mart.business_date.nunique()} / 14", "Hors prévisualisation"))
errors = [
    "Dix événements manquent au manifeste. Maintenir le dernier bilan validé et attendre le complément.",
    "Une campagne X02 est absente du référentiel. La collecte est à 100 % mais le bilan reste suspendu.",
    "Le correctif X02 → C02 lève le blocage. Trois commandes supplémentaires ont été rapprochées.",
    "Rejeu terminé. Le nombre de commandes et l’empreinte du tableau validé sont inchangés."
]
[st.warning, st.error, st.success, st.success][index](errors[index])
batch, perf, incident = st.tabs(["01   Collecte", "02   Performance validée", "03   Reprise"])
with batch:
    st.subheader("Contrôles par jour commercial")
    checks = snap["lots"].iloc[::-1].copy()
    checks["dernier_utc"] = checks.dernier_utc.dt.tz_convert("Europe/Paris").dt.strftime("%d/%m à %H:%M")
    checks["business_date"] = checks.business_date.dt.strftime("%d/%m")
    table(checks[["business_date","etat","recus","attendus","completude","retard_max_min",
                  "dernier_utc","couts_recus","couts_attendus","erreurs"]].rename(columns={
        "business_date":"Jour", "etat":"État","recus":"Reçus","attendus":"Attendus","completude":"Complet %",
        "retard_max_min":"Retard max (min)","dernier_utc":"Dernière arrivée", "couts_recus":"Coûts reçus",
        "couts_attendus":"Coûts attendus","erreurs":"Rejets"}),6)
    with st.expander("Empreintes des fichiers du scénario"):
        table(audit)
with perf:
    a,b = st.columns(2)
    channels = a.multiselect("Canaux",sorted(mart.channel.unique()),default=sorted(mart.channel.unique()))
    day = b.selectbox("Période",["Toutes les journées validées"]+sorted(mart.business_date.dt.strftime("%Y-%m-%d").unique(),reverse=True))
    results = mart[mart.channel.isin(channels)]
    if day!="Toutes les journées validées":
        results = results[results.business_date.dt.strftime("%Y-%m-%d")==day]
    if results.empty:
        st.info("Sélectionnez un canal.")
    else:
        metrics = ["impressions","clics","achats","ca","depenses"]
        agg = results.groupby(["business_date","channel"],as_index=False)[metrics].sum()
        agg["CTR %"] = (100*agg.clics/agg.impressions.replace(0,float("nan"))).round(2)
        agg["ROAS"] = (agg.ca/agg.depenses.replace(0,float("nan"))).round(2)
        st.subheader("Chiffre d’affaires et dépenses en euros")
        st.bar_chart(agg.groupby("business_date")[["ca","depenses"]].sum(),
                     color=["#6048CB","#D78254"],stack=False,height=220)
        table(agg.rename(columns={"business_date":"Jour","channel":"Canal","ca":"CA €","depenses":"Dépense €"}).iloc[::-1],6)
        st.caption("Valeur manquante si dénominateur nul. Les commandes sont directement rattachées à une campagne fictive.")
        download(results,"Exporter le périmètre validé","performance.csv")
with incident:
    st.subheader("Journal de la reprise du 25 octobre")
    table(journal.iloc[:index+1].drop(columns="sha256"))
    st.caption("Les achats admissibles sont provisoires tant que le lot est bloqué ou incomplet.")
    if index==0:
        st.warning("Le manifeste porte sur toute la journée. Les campagnes touchées ne sont pas encore connues.")
    else:
        st.write("Dix événements tardifs touchent C01 à C05. L’identifiant X02 doit être rattaché à C02.")
        table(snapshots["retard"]["quarantine"])
    if index>=2:
        st.write("Correctif appliqué sur la seule clé 2026-10-25-097, sans modifier la source.")
    table(today[["campaign_id","channel","etat","impressions","clics","achats","ca","depenses"]])
    st.caption("SHA-256 du tableau validé · "+journal.iloc[index].sha256)
    if index < 3:
        st.info("Passez à l’heure suivante en haut de page pour observer l’effet de la reprise.")
