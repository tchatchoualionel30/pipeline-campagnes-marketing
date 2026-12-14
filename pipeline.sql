-- Conserver les horodatages absolus et calculer la date commerciale en France.
set timezone='UTC';
create or replace temp table staged as
with normalized as (
    select e.* exclude(campaign_id,event_ts,ingested_at), e.campaign_id as raw_campaign,
           coalesce(c.replacement,e.campaign_id) as campaign_id,
           try_cast(e.event_ts as timestamptz) as event_ts,
           try_cast(e.ingested_at as timestamptz) as ingested_at
    from raw_events e
    left join fixes c on c.event_id=e.event_id and c.initial=e.campaign_id
), ranked as (
    select *, timezone('Europe/Paris',event_ts)::date as business_date,
        date_diff('second', event_ts, ingested_at)/60.0 as lag_minutes,
        row_number() over(partition by event_id order by ingested_at, event_ts, raw_campaign) as num
    from normalized
)
select r.*, case
    when r.event_id is null or event_ts is null or ingested_at is null or ingested_at<event_ts then 'Horodatage ou clé'
    when c.campaign_id is null then 'Campagne absente'
    when c.channel<>r.channel then 'Canal incohérent'
    when event_type not in ('impression','click','purchase') then 'Type inconnu'
    when event_type='purchase' and (order_id is null or amount_eur is null or amount_eur<0) then 'Achat invalide'
    end as rejet
from ranked r left join campaigns c using(campaign_id);

create or replace temp table f_event as
    select * from staged where num=1 and rejet is null;
create or replace temp table f_purchase as
    select * from f_event where event_type='purchase'
    qualify row_number() over (partition by order_id order by event_ts, event_id)=1;
create or replace temp table quarantine as
    select event_id,business_date,raw_campaign,channel,rejet
    from staged where num=1 and rejet is not null;

create or replace temp table lots as
with events as (
    select business_date, count(*) as brut, count(distinct event_id) as recus,
           count(*) filter(where rejet is not null and num=1) as erreurs,
           round(max(lag_minutes),1) as retard_max_min, max(ingested_at) as dernier_utc,
           string_agg(distinct raw_campaign, ', ' order by raw_campaign)
             filter(where lag_minutes>60 or rejet is not null) as a_verifier
    from staged group by 1
), costs as (
    select business_date, count(distinct spend_id) as couts_recus,
       count(*)-count(distinct spend_id)+count(*) filter(
        where c.campaign_id is null or s.spend_eur<0 or s.spend_eur is null) as couts_erreurs
    from spend s left join campaigns c using(campaign_id) group by 1
), expected as (
    select date as business_date, max(expected_rows) filter(where source='events') as attendus,
           max(expected_rows) filter(where source='spend') as couts_attendus
    from manifest group by 1
)
select *, round(100.0*coalesce(recus,0)/nullif(attendus,0),1) as completude,
  case when coalesce(erreurs,0)>0 or coalesce(couts_erreurs,0)>0 or recus>attendus then 'Bloqué'
       when recus=attendus and couts_recus=couts_attendus then 'Validé'
       else 'Incomplet' end as etat
from expected left join events using(business_date) left join costs using(business_date)
order by business_date;

-- Trois agrégats indépendants. Ni le CA ni les dépenses ne sont dupliqués par les événements.
create or replace temp table candidate as
with touchpoints as (
    select business_date,campaign_id,
      count(*) filter(where event_type='impression') as impressions,
      count(*) filter(where event_type='click') as clics
    from f_event group by 1,2
), orders as (
    select business_date,campaign_id,count(*) as achats,sum(amount_eur) as ca
    from f_purchase group by 1,2
), costs as (
    select business_date,campaign_id,round(sum(spend_eur),2) as depenses
    from spend group by 1,2
)
select l.business_date,c.campaign_id,c.channel,l.etat,
       coalesce(t.impressions,0) as impressions,coalesce(t.clics,0) as clics,
       coalesce(o.achats,0) as achats,coalesce(o.ca,0) as ca,coalesce(s.depenses,0) as depenses,
       round(100*t.clics/nullif(t.impressions,0),2) as ctr,
       round(coalesce(o.ca,0)/nullif(s.depenses,0),2) as roas
from lots l cross join campaigns c
left join touchpoints t on t.business_date=l.business_date and t.campaign_id=c.campaign_id
left join orders o on o.business_date=l.business_date and o.campaign_id=c.campaign_id
left join costs s on s.business_date=l.business_date and s.campaign_id=c.campaign_id;
