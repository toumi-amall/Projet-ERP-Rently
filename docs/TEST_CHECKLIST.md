# Manual end-to-end test checklist (Rently)

Fill the "Result" column (OK / KO + comment) and copy this table into the report.

| # | Scenario | Steps | Expected result | Result |
|---|----------|-------|-----------------|--------|
| 1 | Happy path | Create reservation, Confirm, Hand over (entry inspection + signature), Register return (exit inspection + signature) | Statuses: Draft > Confirmed > In progress > Returned; chatter shows both inspections | |
| 2 | Overlap refused | Confirm two reservations on the same vehicle with overlapping dates | Error "already reserved" on the second | |
| 3 | Back-to-back | Second reservation starts exactly when the first ends | Both confirm fine | |
| 4 | Missing signature | Validate an inspection without signature | Error, state unchanged | |
| 5 | Lower exit mileage | Exit mileage < entry mileage | Error | |
| 6 | New damage flag | Add a damage in a new zone at return | "New damage" ticked, cost shown in comparison | |
| 7 | Contract (n8n) | Confirm a reservation with the n8n workflow active | Contract PDF attached, `contract_sent` ticked, chatter message, email sent | |
| 8 | n8n conflict path | Trigger the workflow on a conflicting reservation | Reservation reset to draft, agent alerted | |
| 9 | Unverified customer | Trigger with a customer missing ID / licence data | Odoo activity created, customer emailed | |
| 10 | Late return | In progress reservation with past end date | Appears in Reporting > Late returns, alert sent | |
| 11 | Website catalog | /vehicles with dates | Only free vehicles are shown | |
| 12 | Website booking | Book as a visitor | Draft reservation created, confirmation page, partner created | |
| 13 | Portal | Log in as a portal customer | /my/reservations shows only their reservations; contract downloadable | |
| 14 | Portal isolation | Open another customer's reservation URL | Redirected, no data | |
| 15 | Dashboard | Rently > Reporting > Analysis | Graph / pivot display revenue per month and vehicle | |
