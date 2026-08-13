**Relationship Schema**[Overview](https://ddf12f8a-3f0e-4543-b036-ec7c4b35d11e.frame.claudeusercontent.com/_f/1786380130-5402/#overview)[Field glossary](https://ddf12f8a-3f0e-4543-b036-ec7c4b35d11e.frame.claudeusercontent.com/_f/1786380130-5402/#glossary)[Field-level types](https://ddf12f8a-3f0e-4543-b036-ec7c4b35d11e.frame.claudeusercontent.com/_f/1786380130-5402/#fieldtypes)[Relationship map](https://ddf12f8a-3f0e-4543-b036-ec7c4b35d11e.frame.claudeusercontent.com/_f/1786380130-5402/#map)[Query templates](https://ddf12f8a-3f0e-4543-b036-ec7c4b35d11e.frame.claudeusercontent.com/_f/1786380130-5402/#templates)[Notes](https://ddf12f8a-3f0e-4543-b036-ec7c4b35d11e.frame.claudeusercontent.com/_f/1786380130-5402/#notes)  
Sangam CRM · Internal reference for AI-assisted querying

# How modules connect, and how to query across them

Every field below, and every row in the relationship map, was read directly from the live relationships table — not inferred from documentation. Give this whole document to an AI assistant alongside the API collection so it can build cross-module queries (e.g. "Leads with no Contacts") correctly on the first try.

Tenant 14bcf7b4-7210-416b-91c4-9151cdd20378Captured 2026-08-10Active relationships 69Source relationships table / get-relationships API

## Overview

Sangam CRM does not use Eloquent-style relationship methods on its models. Every link between two modules — Lead↔Contact, Account↔Ticket, Contract↔Product — is a row in one central relationships table, resolved at runtime. That table is also exactly what POST /api/v2/get-relationships returns, so anything below is discoverable purely through the API, without codebase access.

The mechanism is uniform: **every relationship, whether "one-to-many" or "many-to-many," is implemented as its own soft-deletable pivot table** — never a foreign-key column sitting directly on the module's own table. To join two modules, you always go: module A → pivot table → module B. There is no shortcut.

## Field glossary

Plain-language explanation of every field, with a real example for each one.

parent\_module  
related\_module  
The two modules this row connects. "Parent" just means whichever side this connection happens to be written from — it doesn't mean that module is more important.

Example: The row Contact → Lead simply means "Contacts can be linked to Leads." Contact is the parent here only because that's the side this particular row was written from.  
relationship\_name  
reverse\_relationship\_name  
The name shown on each side of the connection. relationship\_name is the label on the parent's page. reverse\_relationship\_name is the label on the other module's page.

Example: Open a Contact's page and you'll see a "Leads" tab — that name comes from relationship\_name. Open one of those Leads and you'll see a "Contacts" tab — that name comes from reverse\_relationship\_name. Same connection, just labelled differently depending which record you're looking at.  
relationship\_type  
**One To Many** (61 of 69 rows) — one record can have several linked records, but each linked record normally stays tied to just one parent at a time.

**Many To Many** (8 of 69\) — both sides can have several links to each other, all at once.

**One To One** — a third option the CRM supports, but nothing in this account currently uses it.

Example: One Contact can have many Leads, and each Lead usually stays linked to one Contact — that's One To Many. But one Contact can also sit on many Opportunities (deals), and one Opportunity (like a big deal) can have several Contacts on it at once — that's Many To Many, like three people from the same company all being part of one sales deal.  
relation\_config  
The name of the hidden table where the connection is actually stored. It comes back from the database wrapped in quote marks, so you need to remove those quotes before using it as a table name.

Example: For Contact ↔ Lead, this hidden table is called contact\_lead. Every time you link a Lead to a Contact, a new row gets added there — the raw value you get back is "contact\_lead" (with quotes), so trim those off first.  
parent\_id\_name  
related\_id\_name  
The two column names inside that hidden table — one stores the parent's ID, the other stores the linked record's ID. Copy them exactly as written; the capitalization isn't always consistent.

Example: In the contact\_lead table, the column contact\_id holds the Contact's ID and lead\_id holds the Lead's ID. One row might read: contact\_id \= Yesha's ID, lead\_id \= a specific Lead's ID — meaning that Lead belongs to Yesha.  
text\_relationship Best guess  
A yes/no flag. Only 4 of the 69 connections have it turned on. It isn't explained anywhere in the code, but based on how it's used elsewhere, it looks like it marks connections that only show up as a tab — with no matching dropdown field anywhere on the record's edit form.

Example: Contact→Lead has this flag turned on. You'll see the "Contacts" tab on a Lead's page, but there's no separate "Contact" dropdown field to pick one directly on the Lead's edit form for this connection.  
is\_custom  
Whether this connection came built into the CRM, or was added later by an admin.

Example: Right now every one of the 69 connections in this account is still "built-in" — no admin has created a custom connection yet.

### Field-level types (fielddefs)

Everything above is about the hidden connection table between two modules. But most of the dropdown fields you actually see on a form are simpler than that — they live directly on the record itself. Here's what each kind of field really does, in plain terms.

relate  
A normal dropdown field that lets you pick one other record. The choice is saved right there on the same record — no hidden table needed.

Example: The "Account Name" field on a Lead. Pick "Acme Pvt Ltd" from the dropdown, and the Lead just stores Acme's ID in one of its own columns. Done — nothing else happens behind the scenes.  
text-relationship  
Looks and works exactly like a normal dropdown field, but picking a value also quietly adds a row to one of those hidden connection tables from the section above — so a tab elsewhere updates too.

Example: The "Account Name" field on a Lead is actually one of these. Picking an Account fills the dropdown *and* adds a row to the hidden account\_lead table, which is why that Lead also shows up on the Account's "Leads" tab.  
custom-relationship  
Works the same as text-relationship above, just for dropdown fields an admin builds later, instead of ones the CRM ships with by default.

Example: Your admin adds a new "Related Vendor" dropdown to Tickets using the module builder — that new field becomes this type.  
flex-relate  
A dropdown field that isn't locked to one module — it can point to a Lead, a Contact, an Account, or something else entirely, and the CRM remembers which one you actually picked.

Example: The "Related To" field on a Task. You could link one Task to a Lead today, and link tomorrow's Task to an Account instead — same field, different type of record each time.  
tag (multi-tag)  
The Tags field. It works like one shared sticky-note system — any record, from any module, can carry any tag from the same shared list.

Example: You create a tag called "VIP" and put it on a Lead and also on a Contact. Both records are pulling from the exact same shared Tags list — there's no separate "Lead tags" or "Contact tags."  
comment  
Not really a stored field at all — it's a live lookup that shows the newest comment left on that record, fetched fresh every time you open it.

Example: A Ticket's list view has a "Last Comment" column. It always shows whatever was typed most recently, even though the Ticket itself doesn't store a "comment" value anywhere.  
team / team\_id / default\_team  
A dropdown field, same as relate, except it's always locked to picking a Team — nothing else.

Example: The "Team" field on a Lead. You can only choose from your list of Teams there, never a Contact, Account, or anything else.  
assigned\_user\_id  
The "Owner" field — a dropdown that's always locked to picking a User.

Example: Nearly every Lead, Ticket, and Account has this field — it's simply who that record is assigned to.  
phone / email / address (+ multi-\*)  
Not a connection to another record at all — just contact details saved directly on the record itself, and shown a little formatted (sometimes partly hidden) on screen.

Example: A Contact's phone number and email address are stored right there on the Contact record — no other table is involved in showing them.  
"default relate" / "custom relate" Best guess  
Those exact words aren't used anywhere I could find in the CRM itself — they're your own way of describing it. Best match: "default relate" is the plain relate type above, and "custom relate" is custom-relationship.

Example: A stock "Account Name" field on Lead \= default relate. A new dropdown your admin builds later in Studio \= custom relate.

## Full relationship map

All 69 active rows from the relationships table, pivot-table quotes already stripped. Grouped by parent module. Filter box searches every column.

69 of 69 relationships

1:N One To ManyN:N Many To Many◆ text\_relationship \= 1

| Parent | Related | Pivot table | Parent FK | Related FK | Type | relationship\_name ⇄ reverse |  | Real example |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | ----- | :---- |
| Account | Account | account\_account | account\_id | account\_id\_id | 1:N | accounts⇄accounts\_rev |  | Linking a parent Account to a subsidiary/branch Account. |
| Account | Contact | account\_contact | account\_id | contact\_id | 1:N | contacts⇄accounts |  | All the people (Contacts) who work at one Account. |
| Account | Contract | account\_contract | account\_id | contract\_id | 1:N | contracts⇄accounts |  | Which service Contract belongs to which client Account. |
| Account | InwardOutward | account\_inward\_outward | account\_id | inward\_outward\_id | 1:N | inward\_outwards⇄accounts |  | Goods sent to / received from an Account, logged as Inward/Outward entries. |
| Account | InwardOutward | account\_inward\_outward\_1 | account\_id\_1 | inward\_outward\_id\_1 | 1:N | inward\_outwards\_1⇄accounts\_1 |  | A second, separate Inward/Outward log for the same Account (e.g. a different site). |
| Account | InwardOutward | account\_inward\_outward\_2 | account\_id\_2 | inward\_outward\_id\_2 | 1:N | inward\_outwards\_2⇄accounts\_2 |  | A third Inward/Outward log instance for the Account. |
| Account | InwardOutward | account\_inward\_outward\_3 | account\_id\_3 | inward\_outward\_id\_3 | 1:N | inward\_outwards\_3⇄accounts\_3 |  | A fourth Inward/Outward log instance for the Account. |
| Account | Lead | account\_lead | account\_id | lead\_id | 1:N | leads⇄accounts | ◆ | Which Leads came in under an Account you already have as a customer. |
| Account | Opportunity | account\_opportunity | account\_id | opportunity\_id | 1:N | opportunities⇄accounts |  | The open deals (Opportunities) tied to one Account. |
| Account | Opportunity | account\_opportunity\_1 | account\_id\_1 | opportunity\_id\_1 | 1:N | opportunities\_1⇄accounts\_1 |  | A second set of deals tracked separately for the same Account. |
| Account | PaymentDetail | account\_payment\_detail | account\_id | payment\_detail\_id | 1:N | payment\_details⇄accounts |  | An Account's saved bank/payment details. |
| Account | Product | account\_product | account\_id | product\_id | 1:N | products⇄accounts |  | The Products an Account has purchased or owns. |
| Account | Quotation | account\_quotation | account\_id | quotation\_id | 1:N | quotations⇄accounts |  | Quotations sent to an Account. |
| Account | Rma | account\_rma | account\_id | rma\_id | 1:N | rmas⇄accounts |  | RMA (return) cases raised against an Account. |
| Account | Rma | account\_rma\_1 | account\_id\_1 | rma\_id\_1 | 1:N | rmas\_1⇄accounts\_1 |  | A second RMA log for the Account. |
| Account | Rma | account\_rma\_2 | account\_id\_2 | rma\_id\_2 | 1:N | rmas\_2⇄accounts\_2 |  | A third RMA log for the Account. |
| Account | TallyBranch | account\_tally\_branch | account\_id | tally\_branch\_id | 1:N | tally\_branches⇄accounts |  | Which Tally accounting branch an Account is billed under. |
| Account | Ticket | account\_ticket | account\_id | ticket\_id | 1:N | tickets⇄accounts |  | Support Tickets raised by an Account. |
| Account | User | account\_user | account\_id | user\_id | 1:N | users⇄accounts |  | Which staff Users are linked to managing an Account. |
| CallCampaign | CallCampaignLog | call\_campaign\_call\_campaign\_log | call\_campaign\_id | call\_campaign\_log\_id | N:N | call\_campaign\_logs⇄call\_campaigns |  | The call logs produced by running a Call Campaign. |
| CallCampaign | CallCheckList | call\_campaign\_call\_check\_list | call\_campaign\_id | call\_check\_list\_id | 1:N | call\_check\_lists⇄call\_campaign |  | The checklist agents must follow while working a Call Campaign. |
| Campaign | CheckList | campaign\_checklist | campaign\_id | check\_list\_id | 1:N | checklists⇄campaigns |  | A checklist attached to a marketing Campaign. |
| Campaign | Lead | campaign\_lead | campaign\_id | lead\_id | 1:N | leads⇄campaigns |  | The Leads a marketing Campaign generated. |
| Campaign | Opportunity | campaign\_opportunity | campaign\_id | opportunity\_id | 1:N | opportunities⇄campaigns |  | Deals (Opportunities) that came from a Campaign. |
| Campaign | Whatsapp | campaign\_whatsapp | campaign\_id | whatsapp\_id | 1:N | whatsapps⇄campaigns |  | WhatsApp messages sent as part of a Campaign. |
| Contact | Account | contact\_account | contact\_id | account\_id | 1:N | accounts1⇄contacts1 | ◆ | The Account a Contact belongs to, seen from the Contact's side. |
| Contact | EventMember | contact\_event\_member | contact\_id | event\_member\_id | 1:N | event\_members⇄contacts |  | A Contact registered as an attendee of an Event. |
| Contact | Lead | contact\_lead | contact\_id | lead\_id | 1:N | leads⇄contacts | ◆ | The Leads linked to one Contact — the exact pair used in this document's "Leads with no Contacts" example. |
| Contact | Opportunity | contact\_opportunity | contact\_id | opportunity\_id | N:N | opportunities⇄contacts |  | The people (Contacts) involved in a deal — e.g. three stakeholders from one company on the same Opportunity. |
| Contact | Ticket | contact\_ticket | contact\_id | ticket\_id | 1:N | tickets⇄contacts |  | Support Tickets raised by a specific Contact. |
| Contract | Product | contract\_product | contract\_id | product\_id | N:N | products⇄contracts |  | Which Products are covered under a service Contract. |
| Contract | Ticket | contract\_ticket | contract\_id | ticket\_id | 1:N | tickets⇄contracts |  | Tickets raised under an active service Contract. |
| Email | EmailEvent | email\_email\_events | email\_id | email\_event\_id | 1:N | email\_email\_events⇄emails |  | Open/click/bounce events tracked for a sent Email. |
| Email | EmailRecipient | email\_email\_recipients | email\_id | email\_recipient\_id | 1:N | email\_email\_recipients⇄emails |  | Everyone an Email actually went out to. |
| EventManagement | EventMember | event\_management\_event\_member | event\_management\_id | event\_member\_id | 1:N | event\_members⇄event\_managements |  | Everyone who registered or attended an Event. |
| InwardOutward | InwardOutward | inward\_outward\_inward\_outward | inward\_outward\_id | inward\_outward\_id\_id | 1:N | inward\_outwards⇄inward\_outwards\_rev |  | Linking a return shipment back to the original Inward/Outward entry it belongs to. |
| IPRestriction | User | i\_p\_restriction\_user | i\_p\_restriction\_id | user\_id | N:N | users⇄i\_p\_restrictions |  | Which Users are covered by a given IP login-restriction rule. |
| Opportunity | Contract | opportunity\_contract | opportunity\_id | Contract\_id | 1:N | contracts⇄opportunities |  | A service Contract generated once a deal (Opportunity) closed. |
| Opportunity | Lead | opportunity\_lead | opportunity\_id | lead\_id | 1:N | leads⇄opportunities |  | The original Lead a deal (Opportunity) was created from. |
| Opportunity | PaymentDetail | opportunity\_payment\_detail | opportunity\_id | payment\_detail\_id | 1:N | payment\_details⇄opportunities |  | Payment details recorded against a specific deal. |
| Opportunity | Product | opportunity\_product | opportunity\_id | product\_id | 1:N | products⇄opportunities |  | The Products included in a deal. |
| Opportunity | Quotation | opportunity\_quotation | opportunity\_id | quotation\_id | 1:N | quotations⇄opportunities |  | The Quotation(s) sent for a deal. |
| Opportunity | QuotationLineItem | opportunity\_quotationlineitem | opportunity\_id | quotationlineitem\_id | 1:N | quotation\_line\_items⇄opportunities |  | The individual priced line items quoted within a deal. |
| PriceBook | Account | pricebook\_account | pricebook\_id | account\_id | 1:N | accounts⇄price\_books |  | Which special Price Book (custom pricing) applies to an Account. |
| PriceBook | ProductMaster | pricebook\_productmaster | pricebook\_id | productmaster\_id | N:N | product\_masters⇄price\_books |  | The Products that have custom pricing defined in a Price Book. |
| Product | Product | product\_product | product\_id | product\_id\_id | 1:N | products⇄products\_rev |  | Linking a Product to its replacement/alternate Product. |
| Product | Rma | product\_rma | product\_id | rma\_id | 1:N | rmas⇄products |  | RMA (return) cases raised for a specific Product. |
| Product | Rma | product\_rma\_1 | product\_id\_1 | rma\_id\_1 | 1:N | rmas\_1⇄products\_1 |  | A second RMA log for the Product. |
| Product | Rma | product\_rma\_2 | product\_id\_2 | rma\_id\_2 | 1:N | rmas\_2⇄products\_2 |  | A third RMA log for the Product. |
| Product | Ticket | product\_ticket | product\_id | ticket\_id | 1:N | tickets⇄products |  | Support Tickets raised about a specific Product. |
| ProductGroupMaster | ProductMaster | productgroupmaster\_productmaster | productgroupmaster\_id | productmaster\_id | N:N | product\_masters⇄product\_group\_masters |  | The Products that belong to a Product Group / category. |
| Project | ProjectTask | project\_project\_task | project\_id | project\_task\_id | 1:N | project\_tasks⇄projects |  | The Tasks that make up a Project. |
| Quotation | CollectionLineItem | quotation\_collection\_line\_item | quotation\_id | collection\_line\_item\_id | 1:N | collection\_line\_items⇄quotations |  | Payment-collection line items tied to a Quotation. |
| Quotation | Product | quotation\_product | quotation\_id | product\_id | 1:N | products⇄quotations |  | Products listed on a Quotation. |
| Quotation | QuotationLineItem | quotation\_quotationlineitem | quotation\_id | quotationlineitem\_id | 1:N | quotation\_line\_items⇄quotations |  | The individual priced line items on a Quotation. |
| Quotation | Task | quotation\_task | quotation\_id | task\_id | 1:N | quotation\_tasks⇄task\_quotations |  | A follow-up Task created from a Quotation, e.g. "call the customer about this quote." |
| Rma | InwardOutward | rma\_inward\_outward | rma\_id | inward\_outward\_id | 1:N | inward\_outwards⇄rmas |  | The physical Inward/Outward shipment tied to an RMA return. |
| Template | TemplateUsage | template\_template\_usage | template\_id | template\_usage\_id | 1:N | *—*⇄templates | ◆ | Every time an email/document Template was actually used, logged as a usage record. |
| Ticket | ArrivalEstimate | ticket\_arrival\_estimate | ticket\_id | arrival\_estimate\_id | 1:N | arrival\_estimates⇄tickets |  | The expected arrival date for a spare part needed to close out a Ticket. |
| Ticket | ErrorCode | ticket\_error\_code | ticket\_id | error\_code\_id | 1:N | error\_codes⇄tickets |  | The specific error code(s) logged against a support Ticket. |
| Ticket | Rma | ticket\_rma | ticket\_id | rma\_id | 1:N | rmas⇄tickets |  | A return (RMA) raised while resolving a Ticket. |
| Ticket | SparePart | ticket\_spare\_part | ticket\_id | spare\_part\_id | 1:N | spare\_parts⇄tickets |  | The spare parts used to resolve a Ticket. |
| TourPlanning | TourPlanningLineItem | tour\_planning\_tour\_planning\_line\_item | tour\_planning\_id | tour\_planning\_line\_item\_id | 1:N | tour\_planning\_line\_items⇄tour\_plannings |  | The individual stops/visits planned within a field Tour Plan. |
| TravelExpense | TravelExpenseLineItem | travel\_expense\_travel\_expense\_line\_item | travel\_expense\_id | travel\_expense\_line\_item\_id | 1:N | travelexpenselineitems⇄travelexpenses |  | The individual expense items (fuel, food, hotel) inside one Travel Expense claim. |
| User | EmployeeCost | user\_employeecost | user\_id | employee\_cost\_id | 1:N | employee\_costs⇄users |  | The salary/cost record tied to a staff User. |
| User | GoogleCalendarPreference | google\_calendar\_preference\_user | user\_id | google\_calendar\_preference\_id | N:N | google\_calendar\_preferences⇄users |  | A User's synced Google Calendar settings. |
| User | IPRestriction | i\_p\_restriction\_user | user\_id | i\_p\_restriction\_id | N:N | i\_p\_restrictions⇄users |  | The IP-restriction rules that apply to a User (same pivot as row 37, opposite direction). |
| User | Masking | user\_masking | user\_id | masking\_id | 1:N | maskings⇄users |  | Which data-masking rule applies to what a User is allowed to see. |
| User | MobileAppStatistic | mobileappstatistics\_user | user\_id | mobileappstatistics\_id | 1:N | mobile\_app\_statistics⇄users |  | A User's mobile app usage / login statistics. |

Some module pairs link through several distinct pivot tables (e.g. Account↔InwardOutward has four: base plus \_1/\_2/\_3 suffixed) — these are separate relationship instances, not duplicates; match by relationship\_name/label to pick the right one. IPRestriction↔User and User↔IPRestriction share the same pivot table i\_p\_restriction\_user — it's one many-to-many relationship exposed from both sides, don't double-count it.

## Query templates

How to turn a row from the map above into a working get-listview-data query.

Once you know the pivot table and FK columns for a module pair, both directions of cross-module filtering reduce to the same shape:

"Module A with no related Module B"

NOT EXISTS (  
  SELECT 1 FROM \<pivot table\> x  
  WHERE x.\<FK col for Module B\> \= \<module\_A\_table\>.id  
    AND x.deleted\_at IS NULL  
)

"Module A with at least one related Module B"

EXISTS (  
  SELECT 1 FROM \<pivot table\> x  
  WHERE x.\<FK col for Module B\> \= \<module\_A\_table\>.id  
    AND x.deleted\_at IS NULL  
)

Worked example — Leads with no Contacts

Using the Contact → Lead row: pivot contact\_lead, related FK lead\_id.

POST /api/v2/get-listview-data  
{  
  "rest\_data": {  
    "module\_name": "Lead",  
    "max\_result": 10,  
    "sort": "updated\_at",  
    "order\_by": "DESC",  
    "query": "NOT EXISTS (SELECT 1 FROM contact\_lead cl WHERE cl.lead\_id \= leads.id AND cl.deleted\_at IS NULL)",  
    "favorite": false,  
    "name\_value\_list": {  
      "select\_fields": \["id", "name", "email\_primary", "phone\_primary", "created\_at"\]  
    }  
  }  
}

Verified live against this tenant — result matched a directCOUNT(\*)on the tenant database exactly.

Worked example — Accounts with no Tickets

Real-world question: "Which of our Accounts have never raised a support Ticket?" Using the Account → Ticket row: pivot account\_ticket, FK ticket\_id on that pivot for the Ticket side, account\_id for the Account side.

POST /api/v2/get-listview-data  
{  
  "rest\_data": {  
    "module\_name": "Account",  
    "max\_result": 10,  
    "sort": "updated\_at",  
    "order\_by": "DESC",  
    "query": "NOT EXISTS (SELECT 1 FROM account\_ticket at2 WHERE at2.account\_id \= accounts.id AND at2.deleted\_at IS NULL)",  
    "favorite": false,  
    "name\_value\_list": {  
      "select\_fields": \["id", "name", "phone\_office", "created\_at"\]  
    }  
  }  
}

Same pattern as the Leads example above, applied to a different pair from the map. Built from the verified pattern but not independently re-run this session.

Worked example — Contacts with at least one Opportunity

Real-world question: "Which Contacts are actually involved in an open deal?" Using the Contact → Opportunity row (a Many To Many): pivot contact\_opportunity, FK opportunity\_id.

POST /api/v2/get-listview-data  
{  
  "rest\_data": {  
    "module\_name": "Contact",  
    "max\_result": 10,  
    "sort": "updated\_at",  
    "order\_by": "DESC",  
    "query": "EXISTS (SELECT 1 FROM contact\_opportunity co WHERE co.contact\_id \= contacts.id AND co.deleted\_at IS NULL)",  
    "favorite": false,  
    "name\_value\_list": {  
      "select\_fields": \["id", "first\_name", "last\_name", "email\_primary"\]  
    }  
  }  
}

Note this uses EXISTS, not NOT EXISTS — the "has at least one" variant. The pivot-table pattern doesn't change even though this relationship is Many To Many rather than One To Many.

Worked example — filtering by a plain relate field (no subquery needed)

Real-world question: "Show me every Lead under Account X." account\_id on Lead is a plain relate field (see the field glossary above) — the Account's ID is stored directly on the Lead row, so there's no pivot table and no subquery to write at all. Just compare the column directly.

POST /api/v2/get-listview-data  
{  
  "rest\_data": {  
    "module\_name": "Lead",  
    "max\_result": 10,  
    "sort": "updated\_at",  
    "order\_by": "DESC",  
    "query": "leads.account\_id \= 'a80e3f08-aafa-4526-871d-1996ea09bfc2'",  
    "favorite": false,  
    "name\_value\_list": {  
      "select\_fields": \["id", "name", "status", "created\_at"\]  
    }  
  }  
}

This is the cheaper case: whenever the field glossary above tells you a field is plain relate (not text-relationship), you can skip the pivot-table lookup entirely and just filter on the FK column directly.

General recipe

Walked through below using the same real question as the first worked example: **"Leads with no Contacts."**

1. First check the field glossary above — is the field a plain relate? If so, skip straight to filtering the column directly, no subquery needed.  
   Example: Lead doesn't have a single "Contact" dropdown field at all — a Lead can have several linked Contacts, so this is a subpanel-style relationship, not a plain relate field. Can't skip ahead — move to step 2\.  
2. Otherwise, find the row in the map above matching your two modules (check both directions — parent→related and related→parent may both exist).  
   Example: Scanning the map for Contact/Lead turns up the row parent\_module: Contact, related\_module: Lead.  
3. Note the pivot table and whichever FK column belongs to the module you're testing for absence/presence.  
   Example: That row gives pivot table contact\_lead. We're testing Leads (the related side here), so the column we need is related\_id\_name \= lead\_id.  
4. Build the EXISTS / NOT EXISTS subquery against that pivot table, always filtering deleted\_at IS NULL on it.  
   Example: NOT EXISTS (SELECT 1 FROM contact\_lead cl WHERE cl.lead\_id \= leads.id AND cl.deleted\_at IS NULL) — "no active row in contact\_lead points at this Lead."  
5. Send it as the query field of get-listview-data, with module\_name set to the module you're listing.  
   Example: module\_name: "Lead", query set to the string above — sent to get-listview-data, and verified live to return exactly the Leads with zero linked Contacts.

## Notes

**This is a snapshot, not a live view.** Captured 2026-08-10 from tenant 14bcf7b4-7210-416b-91c4-9151cdd20378. If relationships are added or changed later (custom relationships via the relationship builder, product updates), re-pull get-relationships to refresh this table — it will not stay in sync automatically.

**get-listview-data's query field has no keyword or character filtering** — that's what makes the subquery pattern above work, but it also means the field should only ever receive query fragments composed by a trusted caller (you, or an AI following this document), never raw end-user input passed straight through.

