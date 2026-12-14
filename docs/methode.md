# Contrat des données et limites

Tous les événements, volumes, identifiants et coûts sont générés avec une graine de 42. Aucune session ni donnée personnelle n'est nécessaire. L'heure de collecte du scénario est une heure locale simulée. La date commerciale résulte de la conversion depuis UTC vers Europe/Paris, y compris au changement d'heure du 25 octobre 2026.

| Source | Grain et champs |
|---|---|
| events.jsonl et retard.jsonl | event_id, instant event_ts et ingested_at en UTC, campaign_id, channel, event_type, order_id facultatif, amount_eur. Le second fichier contient le complément tardif. |
| campaigns.csv | campaign_id unique et canal de référence |
| spend.csv | spend_id, business_date, campaign_id, spend_eur. Deux lignes de coûts par campagne et par jour. |
| manifest.csv | source × date locale, expected_rows attendues, distinctes pour events et spend |
| corrections.csv | event_id, clé initiale, clé de remplacement et motif de la décision simulée |

La génération remplace uniquement les fichiers d'exemple. Le traitement suit la lecture brute par un inventaire de lignes et un contrôle SHA-256 avant/après. La correction est une surcouche appliquée à une seule clé. Elle ne modifie aucun événement sur disque.

### Règles de diffusion

1. Dédupliquer par event_id, conserver l'ingestion la plus ancienne, puis appliquer les règles d'intégrité. Une clé ou un horodatage invalide, un canal incohérent, une campagne inconnue, un type inconnu ou un achat sans commande valide sont isolés. Un événement non datable interrompt la publication.
2. Pour les achats, garder le premier événement admissible de chaque order_id, départagé par event_id. L'association campagne–commande est directe et simulée. Aucun modèle de dernier clic ni effet causal.
3. Complétude = événements distincts reçus / attendus. Le retard est l'intervalle ingestion moins événement en minutes. Une journée complète avec un seul rejet reste bloquée. Les coûts sont contrôlés séparément. La fraîcheur et le dernier instant reçu permettent de distinguer retard et sous-performance.
4. Le mart validé contient une ligne par date et campagne, même sans achat. Les achats, les interactions et les coûts sont préagrégés indépendamment. CTR = 100 × clics / impressions. ROAS = montant des achats / dépenses. Quand le dénominateur est nul, le résultat est indisponible. Le tableau recalcule les rapports des sommes par jour et canal.
5. Le candidat contient les montants provisoires, interdits de diffusion. Le mart ne contient que les journées validées. La reprise recalcule le staging en mémoire sur ce petit historique puis remplace transactionnellement la seule partition choisie du mart. Les relectures sont simulées, sans ordonnanceur externe. Les heures de consolidation sont des repères de démonstration.

### Exploitation

À l'ouverture d'un incident, conserver le dernier bilan validé, identifier le fichier grâce au manifeste et vérifier la source avant de créer toute correction. Après l'arrivée d'un complément, comparer le nombre de clés et les dépenses avec l'attendu. Contrôler que les journées antérieures restent identiques. Pour cette démo, les doublons d'événement sont des copies exactes. En production il faudrait traiter les versions contradictoires, authentifier les approbations et prévoir un recalcul multi-journées si une commande était réattribuée à une autre date.
