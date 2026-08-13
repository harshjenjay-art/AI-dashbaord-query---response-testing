# Sangam CRM — v1.9 SQL Library · COUNT(*) → COUNT(id) Audit

**Report v1.0 · 12 Aug 2026 · source: `Sangam_CRM_SQL_Queries_v1.9.xlsx` (41 queries)**

> Status: **static rewrite complete, not yet fired against the API.** Live re-validation (record counts per query) is blocked on the CRM base URL + UAT credentials.

## 1. Rule applied

`COUNT(*)` → `COUNT(id)`, qualified to the **driving table of the scope the COUNT sits in**:

- no JOIN, no alias → `COUNT(id)`
- alias present → `COUNT(<alias>.id)`
- JOIN but no alias → `COUNT(<table>.id)`
- a `COUNT(*)` inside a subquery or a `UNION` branch is qualified to **that** scope, not the outer one

## 2. Headline

| Metric | Value |
|---|---|
| Queries in library | 41 |
| Queries touched | 30 |
| Queries already clean | 11 |
| `COUNT(*)` occurrences replaced | 36 |
| Queries still blocked after the COUNT fix | 41 (trailing `;`) — of which 3 need more than that (Q12, Q22, Q28) — see §4 |

## 3. Queries touched

| # | Business question | Effective SQL from | n | Replacement |
|---|---|---|---|---|
| 1 | Source wise pending leads | col C | 1 | `COUNT(id)` |
| 2 | Source wise lead conversion | col C | 2 | `COUNT(id)` |
| 3 | Month wise leads flow | col C | 1 | `COUNT(id)` |
| 4 | Last month converted leads by sales rep for Sangam CRM & Sanchay CRM | col C | 1 | `COUNT(l.id)` |
| 6 | What are main reasons for losing leads | col C | 1 | `COUNT(id)` |
| 7 | Leads with no contacts | col G (improved v1.9) | 1 | `COUNT(l.id)` |
| 8 | Last month sales product wise | col C | 1 | `COUNT(id)` |
| 9 | Deals not updated in last 30 days | col C | 1 | `COUNT(id)` |
| 10 | State wise sales | col G (improved v1.9) | 1 | `COUNT(o.id)` |
| 11 | New vs Renewal sales month wise in this year | col C | 1 | `COUNT(id)` |
| 12 | Next month sales funnel | col C | 1 | `COUNT(id)` |
| 13 | Customer wise lost deals in last three months | col G (improved v1.9) | 1 | `COUNT(o.id)` |
| 14 | Leads to Opportunity conversion | col C | 2 | `COUNT(id)` |
| 15 | Opportunities where follow-up date changed more than 30 times | col C | 1 | `COUNT(o.id)` |
| 16 | Won opportunities with no quotations attached | col G (improved v1.9) | 1 | `COUNT(o.id)` |
| 17 | Leads where website is empty | col C | 1 | `COUNT(id)` |
| 18 | Opportunity aging report | col C | 1 | `COUNT(id)` |
| 20 | Contracts about to expire | col C | 1 | `COUNT(id)` |
| 21 | Opportunities where expected close date changed more than 20 times | col C | 1 | `COUNT(o.id)` |
| 22 | Product wise sales contribution | col C | 3 | `COUNT(id)` |
| 24 | Last 6 months Sanchay CRM sales | col C | 1 | `COUNT(id)` |
| 26 | Partner wise total sales this year | col G (improved v1.9) | 1 | `COUNT(o.id)` |
| 27 | Most deals given by partners name | col C | 1 | `COUNT(l.id)` |
| 28 | Leads & Sales from Asirt event | col C | 2 | `COUNT(l.id) + COUNT(o.id)` |
| 30 | Lead converted but no opportunity created | col G (improved v1.9) | 1 | `COUNT(l.id)` |
| 31 | Accounts which have no contacts connected | col G (improved v1.9) | 1 | `COUNT(a.id)` |
| 32 | Opportunities created by Taufik Patel | col C | 1 | `COUNT(o.id)` |
| 34 | Product wise leads converted and opportunity closed | col C | 2 | `COUNT(l2.id) + COUNT(o.id)` |
| 39 | Leads and their status from social media | col C | 1 | `COUNT(id)` |
| 41 | Opportunities closed by Frenil | col C | 1 | `COUNT(o.id)` |

## 4. Queries clean on COUNT but still blocked by the API

These need a change beyond the COUNT swap before they will execute:

| # | Blocker | Why | Fix |
|---|---|---|---|
| **all 41** | trailing `;` | `;` is a blocked character on `select` | strip the terminator before firing |
| **28** | `UNION ALL` | `union` is a blocked keyword (word-boundary) | split into two separate `custom-query` calls and merge client-side |
| **22** | `SUM(...) OVER()` | window function is not on the documented supported-function list | verify live; if rejected, compute the share % client-side from the returned rows |
| **12** | `FIELD()` | not on the documented supported-function list | verify live; if rejected, move the ordering client-side |

No query uses `SELECT *`, and no other blocked keyword or comment sequence appears in the library.

## 5. Rewritten SQL (all 30 touched queries)

### Q1 — Source wise pending leads

Tables: `leads` · source: col C

```sql
SELECT lead_source, COUNT(id) AS pending_count
FROM leads
WHERE deleted_at IS NULL
  AND status IN ('New', 'Assigned', 'In Process', 'Recycled')
GROUP BY lead_source
ORDER BY pending_count DESC;
```

### Q2 — Source wise lead conversion

Tables: `leads` · source: col C

```sql
SELECT lead_source,
       COUNT(id) AS total_leads,
       SUM(CASE WHEN status = 'Converted' THEN 1 ELSE 0 END) AS converted,
       ROUND(100.0 * SUM(CASE WHEN status = 'Converted' THEN 1 ELSE 0 END) / COUNT(id), 1) AS conversion_pct
FROM leads
WHERE deleted_at IS NULL
GROUP BY lead_source
ORDER BY conversion_pct DESC;
```

### Q3 — Month wise leads flow

Tables: `leads` · source: col C

```sql
SELECT DATE_FORMAT(created_at, '%Y-%m') AS month,
       COUNT(id) AS total,
       SUM(CASE WHEN status = 'Converted' THEN 1 ELSE 0 END) AS converted,
       SUM(CASE WHEN status = 'Dead' THEN 1 ELSE 0 END) AS dead,
       SUM(CASE WHEN status = 'Recycled' THEN 1 ELSE 0 END) AS recycled,
       SUM(CASE WHEN status IN ('New','Assigned','In Process') THEN 1 ELSE 0 END) AS pending
FROM leads
WHERE deleted_at IS NULL
GROUP BY DATE_FORMAT(created_at, '%Y-%m')
ORDER BY month DESC;
```

### Q4 — Last month converted leads by sales rep for Sangam CRM & Sanchay CRM

Tables: `leads, users` · source: col C

```sql
SELECT u.name AS sales_rep,
       l.product_sub_category,
       COUNT(l.id) AS converted_count
FROM leads l
JOIN users u ON u.id = l.assigned_user_id
WHERE l.deleted_at IS NULL
  AND l.status = 'Converted'
  AND l.product_sub_category IN ('sangam_crm', 'Sanchay CRM')
  AND l.created_at >= DATE_FORMAT(CURRENT_DATE - INTERVAL 1 MONTH, '%Y-%m-01')
  AND l.created_at <  DATE_FORMAT(CURRENT_DATE, '%Y-%m-01')
GROUP BY u.id, u.name, l.product_sub_category
ORDER BY converted_count DESC;
```

### Q6 — What are main reasons for losing leads

Tables: `leads` · source: col C

```sql
SELECT lost_reason, COUNT(id) AS lost_count
FROM leads
WHERE deleted_at IS NULL
  AND status = 'Dead'
  AND lost_reason IS NOT NULL
  AND lost_reason != ''
GROUP BY lost_reason
ORDER BY lost_count DESC;
```

### Q7 — Leads with no contacts

Tables: `leads, contact_lead (pivot)` · source: col G

```sql
SELECT COUNT(l.id) AS leads_without_contact
FROM leads l
LEFT JOIN contact_lead cl
  ON cl.lead_id = l.id
  AND cl.deleted_at IS NULL
WHERE l.deleted_at IS NULL
  AND cl.contact_id IS NULL;
```

### Q8 — Last month sales product wise

Tables: `opportunities` · source: col C

```sql
SELECT product_sub_category,
       COUNT(id) AS won_deals,
       SUM(amount) AS total_amount
FROM opportunities
WHERE deleted_at IS NULL
  AND sales_stage = 'Closed Won'
  AND closed_date >= DATE_FORMAT(CURRENT_DATE - INTERVAL 1 MONTH, '%Y-%m-01')
  AND closed_date <  DATE_FORMAT(CURRENT_DATE, '%Y-%m-01')
GROUP BY product_sub_category
ORDER BY total_amount DESC;
```

### Q9 — Deals not updated in last 30 days

Tables: `opportunities` · source: col C

```sql
SELECT COUNT(id) AS stale_deal_count
FROM opportunities
WHERE deleted_at IS NULL
  AND sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued')
  AND updated_at < CURRENT_DATE - INTERVAL 30 DAY;
```

### Q10 — State wise sales

Tables: `opportunities, account_opportunity (pivot), accounts` · source: col G

```sql
SELECT COALESCE(NULLIF(a.state, ''), 'Not Set') AS state,
       COUNT(o.id) AS won_deals,
       SUM(o.amount) AS total_amount
FROM opportunities o
JOIN account_opportunity ao
  ON ao.opportunity_id = o.id
  AND ao.deleted_at IS NULL
JOIN accounts a ON a.id = ao.account_id
WHERE o.deleted_at IS NULL
  AND o.sales_stage = 'Closed Won'
GROUP BY COALESCE(NULLIF(a.state, ''), 'Not Set')
ORDER BY total_amount DESC;
```

### Q11 — New vs Renewal sales month wise in this year

Tables: `opportunities` · source: col C

```sql
SELECT DATE_FORMAT(closed_date, '%Y-%m') AS month,
       SUM(CASE WHEN opportunity_type = 'New' THEN 1 ELSE 0 END) AS new_deals,
       SUM(CASE WHEN opportunity_type = 'New' THEN amount ELSE 0 END) AS new_amount,
       SUM(CASE WHEN opportunity_type = 'Renewal' THEN 1 ELSE 0 END) AS renewal_deals,
       SUM(CASE WHEN opportunity_type = 'Renewal' THEN amount ELSE 0 END) AS renewal_amount,
       SUM(CASE WHEN opportunity_type = 'Additional Users' THEN 1 ELSE 0 END) AS addn_deals,
       SUM(CASE WHEN opportunity_type = 'Additional Users' THEN amount ELSE 0 END) AS addn_amount,
       COUNT(id) AS total_won,
       SUM(amount) AS total_amount
FROM opportunities
WHERE deleted_at IS NULL
  AND sales_stage = 'Closed Won'
  AND closed_date >= DATE_FORMAT(CURRENT_DATE, '%Y-01-01')
  AND closed_date <  DATE_FORMAT(CURRENT_DATE + INTERVAL 1 YEAR, '%Y-01-01')
GROUP BY DATE_FORMAT(closed_date, '%Y-%m')
ORDER BY month;
```

### Q12 — Next month sales funnel

Tables: `opportunities` · source: col C

```sql
SELECT sales_stage,
       COUNT(id) AS deal_count,
       SUM(amount) AS pipeline_amount
FROM opportunities
WHERE deleted_at IS NULL
  AND sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued')
  AND expected_closed_date >= DATE_FORMAT(CURRENT_DATE + INTERVAL 1 MONTH, '%Y-%m-01')
  AND expected_closed_date <  DATE_FORMAT(CURRENT_DATE + INTERVAL 2 MONTH, '%Y-%m-01')
GROUP BY sales_stage
ORDER BY FIELD(sales_stage,
  'Qualification Done', 'Demo', 'Proposal_Price Quote',
  'Negotiation/Review', 'On Hold');
```

### Q13 — Customer wise lost deals in last three months

Tables: `opportunities, account_opportunity (pivot), accounts` · source: col G

```sql
SELECT a.name AS customer,
       COUNT(o.id) AS lost_deals,
       SUM(o.amount) AS lost_amount
FROM opportunities o
JOIN account_opportunity ao
  ON ao.opportunity_id = o.id
  AND ao.deleted_at IS NULL
JOIN accounts a ON a.id = ao.account_id
WHERE o.deleted_at IS NULL
  AND o.sales_stage = 'Closed Lost'
  AND o.closed_date >= CURRENT_DATE - INTERVAL 3 MONTH
GROUP BY a.id, a.name
ORDER BY lost_deals DESC;
```

### Q14 — Leads to Opportunity conversion

Tables: `leads` · source: col C

```sql
SELECT COUNT(id) AS total_leads,
       SUM(CASE WHEN status = 'Converted' THEN 1 ELSE 0 END) AS converted_to_opp,
       ROUND(100.0 * SUM(CASE WHEN status = 'Converted' THEN 1 ELSE 0 END) / COUNT(id), 1) AS conversion_pct
FROM leads
WHERE deleted_at IS NULL;
```

### Q15 — Opportunities where follow-up date changed more than 30 times

Tables: `opportunities, opportunities_cstm` · source: col C

```sql
SELECT COUNT(o.id) AS opp_count
FROM opportunities o
JOIN opportunities_cstm oc ON oc.id_c = o.id
WHERE o.deleted_at IS NULL
  AND oc.followup_date_count_c > 30;
```

### Q16 — Won opportunities with no quotations attached

Tables: `opportunities, opportunity_quotation (pivot)` · source: col G

```sql
SELECT COUNT(o.id) AS won_no_quote
FROM opportunities o
LEFT JOIN opportunity_quotation oq
  ON oq.opportunity_id = o.id
  AND oq.deleted_at IS NULL
WHERE o.deleted_at IS NULL
  AND o.sales_stage = 'Closed Won'
  AND oq.quotation_id IS NULL;
```

### Q17 — Leads where website is empty

Tables: `leads` · source: col C

```sql
SELECT COUNT(id) AS leads_no_website
FROM leads
WHERE deleted_at IS NULL
  AND (website IS NULL OR website = '');
```

### Q18 — Opportunity aging report

Tables: `opportunities` · source: col C

```sql
SELECT
  CASE
    WHEN DATEDIFF(CURRENT_DATE, created_at) <= 30 THEN '0-30 days'
    WHEN DATEDIFF(CURRENT_DATE, created_at) <= 60 THEN '31-60 days'
    WHEN DATEDIFF(CURRENT_DATE, created_at) <= 90 THEN '61-90 days'
    WHEN DATEDIFF(CURRENT_DATE, created_at) <= 180 THEN '91-180 days'
    ELSE '180+ days'
  END AS age_bucket,
  COUNT(id) AS deal_count,
  SUM(amount) AS pipeline_amount
FROM opportunities
WHERE deleted_at IS NULL
  AND sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued')
GROUP BY age_bucket
ORDER BY MIN(DATEDIFF(CURRENT_DATE, created_at));
```

### Q20 — Contracts about to expire

Tables: `contracts` · source: col C

```sql
SELECT COUNT(id) AS expiring_contracts
FROM contracts
WHERE deleted_at IS NULL
  AND status = 'Active'
  AND end_date >= CURRENT_DATE
  AND end_date <= CURRENT_DATE + INTERVAL 30 DAY;
```

### Q21 — Opportunities where expected close date changed more than 20 times

Tables: `opportunities, opportunities_cstm` · source: col C

```sql
SELECT COUNT(o.id) AS opp_count
FROM opportunities o
JOIN opportunities_cstm oc ON oc.id_c = o.id
WHERE o.deleted_at IS NULL
  AND oc.expected_closedate_count_c > 20;
```

### Q22 — Product wise sales contribution

Tables: `opportunities` · source: col C

```sql
SELECT product_sub_category,
       COUNT(id) AS won_deals,
       SUM(amount) AS total_amount,
       ROUND(100.0 * COUNT(id) / SUM(COUNT(id)) OVER(), 1) AS deal_share_pct,
       ROUND(100.0 * SUM(amount) / SUM(SUM(amount)) OVER(), 1) AS amount_share_pct
FROM opportunities
WHERE deleted_at IS NULL
  AND sales_stage = 'Closed Won'
GROUP BY product_sub_category
ORDER BY total_amount DESC;
```

### Q24 — Last 6 months Sanchay CRM sales

Tables: `opportunities` · source: col C

```sql
SELECT DATE_FORMAT(closed_date, '%Y-%m') AS month,
       COUNT(id) AS won_deals,
       SUM(amount) AS total_amount
FROM opportunities
WHERE deleted_at IS NULL
  AND sales_stage = 'Closed Won'
  AND product_sub_category = 'Sanchay CRM'
  AND closed_date >= CURRENT_DATE - INTERVAL 6 MONTH
GROUP BY DATE_FORMAT(closed_date, '%Y-%m')
ORDER BY month;
```

### Q26 — Partner wise total sales this year

Tables: `opportunities, opportunities_cstm, account_opportunity (pivot), account_account (self-ref pivot), accounts` · source: col G

```sql
SELECT pa.name AS partner_name,
       COUNT(o.id) AS won_deals,
       SUM(o.amount) AS total_amount,
       SUM(CASE WHEN oc.commission_status_c = 'Done' THEN oc.commission_amount_c ELSE 0 END) AS commission_paid,
       SUM(CASE WHEN oc.commission_status_c = 'Pending' THEN oc.commission_amount_c ELSE 0 END) AS commission_pending
FROM opportunities o
JOIN opportunities_cstm oc ON oc.id_c = o.id
JOIN account_opportunity ao
  ON ao.opportunity_id = o.id
  AND ao.deleted_at IS NULL
JOIN account_account aa
  ON aa.account_id_id = ao.account_id
  AND aa.deleted_at IS NULL
JOIN accounts pa ON pa.id = aa.account_id
WHERE o.deleted_at IS NULL
  AND o.sales_stage = 'Closed Won'
  AND o.lead_source = 'Partner'
  AND o.closed_date >= DATE_FORMAT(CURRENT_DATE, '%Y-01-01')
GROUP BY pa.id, pa.name
ORDER BY total_amount DESC;
```

### Q27 — Most deals given by partners name

Tables: `leads, leads_cstm` · source: col C

```sql
SELECT lc.partner_name_c AS partner_name,
       lc.partner_code_c AS partner_code,
       COUNT(l.id) AS total_leads,
       SUM(CASE WHEN l.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads
FROM leads l
JOIN leads_cstm lc ON lc.id_c = l.id
WHERE l.deleted_at IS NULL
  AND l.lead_source = 'Partner'
  AND lc.partner_code_c IS NOT NULL
  AND lc.partner_code_c != ''
GROUP BY lc.partner_name_c, lc.partner_code_c
ORDER BY total_leads DESC;
```

### Q28 — Leads & Sales from Asirt event

Tables: `leads, leads_cstm, opportunities` · source: col C

```sql
SELECT
  'Leads' AS metric,
  COUNT(l.id) AS total_count
FROM leads l
JOIN leads_cstm lc ON lc.id_c = l.id
WHERE l.deleted_at IS NULL
  AND l.lead_source = 'Event'
  AND lc.event_name_c LIKE '%Asirt%'
UNION ALL
SELECT
  'Won deals' AS metric,
  COUNT(o.id) AS total_count
FROM opportunities o
WHERE o.deleted_at IS NULL
  AND o.sales_stage = 'Closed Won'
  AND o.lead_source = 'Event'
  AND o.description LIKE '%Asirt%';
```

### Q30 — Lead converted but no opportunity created

Tables: `leads, opportunity_lead (pivot)` · source: col G

```sql
SELECT COUNT(l.id) AS converted_no_opp
FROM leads l
LEFT JOIN opportunity_lead ol
  ON ol.lead_id = l.id
  AND ol.deleted_at IS NULL
WHERE l.deleted_at IS NULL
  AND l.status = 'Converted'
  AND ol.opportunity_id IS NULL;
```

### Q31 — Accounts which have no contacts connected

Tables: `accounts, account_contact (pivot)` · source: col G

```sql
SELECT COUNT(a.id) AS accounts_no_contact
FROM accounts a
LEFT JOIN account_contact ac
  ON ac.account_id = a.id
  AND ac.deleted_at IS NULL
WHERE a.deleted_at IS NULL
  AND ac.contact_id IS NULL;
```

### Q32 — Opportunities created by Taufik Patel

Tables: `opportunities, users` · source: col C

```sql
SELECT COUNT(o.id) AS opp_count
FROM opportunities o
JOIN users u ON u.id = o.created_by
WHERE o.deleted_at IS NULL
  AND u.name LIKE '%Taufik%Patel%';
```

### Q34 — Product wise leads converted and opportunity closed

Tables: `leads, opportunities` · source: col C

```sql
SELECT product_sub_category,
       (SELECT COUNT(l2.id)
        FROM leads l2
        WHERE l2.deleted_at IS NULL
          AND l2.status = 'Converted'
          AND l2.product_sub_category = o.product_sub_category) AS leads_converted,
       COUNT(o.id) AS opps_won,
       SUM(amount) AS won_amount
FROM opportunities o
WHERE o.deleted_at IS NULL
  AND o.sales_stage = 'Closed Won'
GROUP BY product_sub_category
ORDER BY won_amount DESC;
```

### Q39 — Leads and their status from social media

Tables: `leads` · source: col C

```sql
SELECT lead_source,
       status,
       COUNT(id) AS lead_count
FROM leads
WHERE deleted_at IS NULL
  AND lead_source IN ('Facebook', 'LinkedIn', 'Instagram')
GROUP BY lead_source, status
ORDER BY lead_source, lead_count DESC;
```

### Q41 — Opportunities closed by Frenil

Tables: `opportunities, users` · source: col C

```sql
SELECT COUNT(o.id) AS won_by_frenil
FROM opportunities o
JOIN users u ON u.id = o.assigned_user_id
WHERE o.deleted_at IS NULL
  AND o.sales_stage = 'Closed Won'
  AND u.name LIKE '%Frenil%';
```

---

## Changelog

| Version | Date | Change |
|---|---|---|
| v1.0 | 12 Aug 2026 | Initial audit. 36 `COUNT(*)` occurrences across 30 queries rewritten to scope-qualified `COUNT(id)`. Live re-validation pending credentials. |
