# Rently - Vehicle Rental Platform (Odoo 19 + n8n)

ISG Sousse - Gestion des Technologies de l'Information - Group 5
Team: Toumi Amal (lead), Omri Dorra, Oueslati Malek, Zramdini Zouhour

Rently is a vehicle rental platform built on Odoo 19 Community with a custom module
(`vehicle_rental_manager`) and an AI-assisted n8n workflow that generates rental contracts.

## Features
- Fleet with daily rates and availability; reservations with overlap protection
- Pricing rules, digital handover / return inspections with damages, photos and signature
- Return wizard with late fees, damage charges and invoice
- n8n workflow: contract generation (PDF), checks, AI summary, email, write-back to Odoo
- Public website (catalog, availability, booking) and customer portal (/my/reservations)
- Dashboard: analysis graph / pivot and late returns

## Prerequisites
Docker Desktop, Git, (VS Code).

## Quick start
```bash
git clone https://github.com/toumi-amall/Projet-ERP-Rently.git
cd Projet-ERP-Rently
cp .env.example .env        # then edit the values
docker compose up -d
```
- Odoo: http://localhost:8069
- n8n: http://localhost:5678

1. Create the Odoo database `rently` (tick "Demo data").
2. Install the app: Apps > search "Vehicle Rental Manager" > Install
   (or `docker compose exec odoo odoo -d rently -i vehicle_rental_manager --stop-after-init` then restart Odoo).
3. Import the workflow in n8n: Workflows > Import from file > `workflows/<file>.json`,
   create the Odoo credentials, set the webhook token (same value as `N8N_WEBHOOK_TOKEN` in `.env`), activate it.

## Demo accounts
| Role | Login | Notes |
|------|-------|-------|
| Admin | the account created with the database | full access |
| Agent | create a user with group "Rental: Agent" | |
| Customer | Contacts > a demo customer > Action > Grant portal access | portal |

## Repository structure
```
config/odoo.conf        Odoo configuration
custom_addons/          custom Odoo modules (vehicle_rental_manager)
workflows/              n8n workflow exports (.json, no credentials)
docs/                   diagrams, test checklist
docker-compose.yml      Odoo 19 + PostgreSQL 16 + n8n
```

## Tests
```bash
docker compose exec odoo odoo -d rently_test -i vehicle_rental_manager --test-enable --test-tags /vehicle_rental_manager --stop-after-init
```

## Screenshots
(add them here)
