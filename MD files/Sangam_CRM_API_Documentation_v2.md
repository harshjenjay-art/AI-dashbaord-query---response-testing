---

Sangam CRM API Documentation  
**Version 2.0 | June 2026**

A Complete Guide for Developers and Business Users

---

# Introduction to APIs

## What is an API?

An API (Application Programming Interface) is a set of rules and protocols that allows different software applications to communicate with each other. In the context of Sangam CRM, APIs enable you to:

- **Create, read, update, and delete** CRM records programmatically  
- **Integrate** third-party applications (websites, telephony, marketing tools)  
- **Automate** business processes without manual data entry  
- **Build custom** dashboards and reports

## How to Use This Guide

This documentation is organized into logical sections:

1. **Getting Started** – Base URL, headers, and authentication  
2. **Core APIs** – Metadata, relationships, and CRUD operations  
3. **Advanced APIs** – Search, audit trails, and usage statistics  
4. **Integration Guides** – Real-world code examples for common use cases

**Prerequisites:**

- A Sangam CRM account with API access enabled  
- Your domain URL (e.g., `https://yourcompany.sangamcrm.com`)  
- A valid authentication token (see Authentication section)

---

\# Sangam CRM API — Basics & Common Reference

> Read this file FIRST. Every AI building products on Sangam CRM must understand these fundamentals before calling any endpoint.

---

## Table of Contents

1. [Base URL](#base-url)  
2. [API Versioning](#api-versioning)  
3. [All Endpoints Overview](#all-endpoints-overview)  
4. [Required Headers](#required-headers)  
5. [Authentication Flow](#authentication-flow)  
6. [Request Envelope Pattern](#request-envelope-pattern)  
7. [Rate Limits](#rate-limits)  
8. [HTTP Status Codes](#http-status-codes)  
9. [Error Response Format](#error-response-format)  
10. [Module Naming Convention](#module-naming-convention)  
11. [Primary Key Format](#primary-key-format)  
12. [Timezone & UTC Convention](#timezone--utc-convention)  
13. [Timestamp Format](#timestamp-format)  
14. [Query Parameter Guide](#query-parameter-guide)  
15. [Module Query Aliases](#module-query-aliases)  
16. [Query Operators Reference](#query-operators-reference)  
17. [Phone & Email Storage Format](#phone--email-storage-format)  
18. [Custom Fields Convention](#custom-fields-convention)  
19. [Custom Field Types Reference](#custom-field-types-reference)  
20. [Soft Deletes](#soft-deletes)  
21. [Quick Start Flow](#quick-start-flow)

---

## Base URL

All API requests use this base URL pattern:

https://YOUR\_DOMAIN/api/v1/...

https://YOUR\_DOMAIN/api/v2/...

Replace `YOUR_DOMAIN` with your actual Sangam CRM domain.

**Examples:**

- `https://demo.sangamcrm.com/api/v2/login`  
- `https://yourcompany.sangamcrm.com/api/v1/setentry-create`

---

## API Versioning

Two versions coexist:

| Version | Used For |
| :---- | :---- |
| **v1** | CRUD operations (create, update, detail), audit, logout |
| **v2** | Metadata, relationships, list view, search, integrations, usage stats |

---

## All Endpoints Overview

| \# | Method | Path | Version | Auth Required | Purpose |
| :---- | :---- | :---- | :---- | :---- | :---- |
| 1 | POST | `/api/v2/login` | v2 | No | Authenticate, obtain Bearer Token |
| 2 | POST | `/api/v2/mobile-layout` | v2 | Yes | Get module metadata, layouts, field definitions |
| 3 | POST | `/api/v2/third-party-integration-status` | v2 | Yes | Check health of external integrations |
| 4 | POST | `/api/v2/get-relationships` | v2 | Yes | Get all module relationship definitions |
| 5 | POST | `/api/v1/setentry-create` | v1 | Yes | Create a new record in any module |
| 6 | POST | `/api/v1/setentry-update` | v1 | Yes | Update an existing record by UUID |
| 7 | POST | `/api/v1/getentry-detail` | v1 | Yes | Get full details of a single record by UUID |
| 8 | POST | `/api/v2/get-listview-data` | v2 | Yes | Query/list records with filtering, sorting, pagination |
| 9 | POST | `/api/v2/search-by-contact` | v2 | Yes\* | Search across modules by phone or email |
| 10 | POST | `/api/v1/audit-list` | v1 | Yes | Get change history/audit trail for a record |
| 11 | POST | `/api/v2/module-usage-stats` | v2 | Yes | Get usage analytics per module |
| 12 | POST | `/api/v1/logout` | v1 | Yes | Invalidate Bearer Token, end session |

> \*Endpoint 9 (search-by-contact) uses a special WordPress Plugin Token, not the regular Bearer Token.

---

## Required Headers

Every API request (except login) must include these headers:

| Header | Value | Purpose |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Server returns data in JSON format |
| `Accept-Encoding` | `gzip, deflate, br` | Enables compressed responses for faster transfer |
| `Content-Type` | `application/json` | You are sending JSON data |
| `Authorization` | `Bearer YOUR_TOKEN` | Your access token (obtained from login) |

**curl example:**

curl \--location 'https://YOUR\_DOMAIN/api/v2/mobile-layout' \\

  \--header 'Accept: application/json' \\

  \--header 'Accept-Encoding: gzip, deflate, br' \\

  \--header 'Content-Type: application/json' \\

  \--header 'Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...' \\

  \--data '{ "rest\_data": { "type": "all" } }'

---

## Authentication Flow

┌─────────────┐     ┌──────────────┐     ┌─────────────────┐

│  1\. Login   │────▶│  Get Token   │────▶│  Use Token in   │

│  POST /login│     │  (JWT Bearer)│     │  ALL other APIs │

└─────────────┘     └──────────────┘     └─────────────────┘

                                                │

                                                ▼

                                        ┌───────────────┐

                                        │  4\. Logout    │

                                        │  Token invalid│

                                        └───────────────┘

**Step-by-step:**

1. Call `POST /api/v2/login` with `user_name` and `password`  
2. Receive `token` in response  
3. Include `Authorization: Bearer TOKEN` in all subsequent requests  
4. Call `POST /api/v1/logout` when done (token becomes invalid)

---

## Request Envelope Pattern

All Sangam API requests wrap their parameters inside a `rest_data` object:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "name\_value\_list": {

            "name": "My Record",

            "status": "New"

        }

    }

}

**Exception:** Some endpoints use flat parameters:

- Login: `{ "user_name": "...", "password": "..." }`  
- Search by contact: `{ "phone": "...", "email": "...", "modules": {} }`  
- Module usage stats: `{ "module": "Contact" }`

---

## Rate Limits

- **60 requests per user per minute**  
- If exceeded, expect HTTP 429 or error response  
- Implement backoff/retry logic in your product

---

## HTTP Status Codes

| Code | Meaning | Action |
| :---- | :---- | :---- |
| 200 | Success | Process the response |
| 400 | Bad Request | Check request body format |
| 401 | Unauthorized | Token expired or invalid — re-login |
| 404 | CRM URL Not Found | Check domain and endpoint path |
| 500 | Server Error | Retry after delay, contact support if persistent |

---

## Error Response Format

{

    "status": 400,

    "message": "Validation failed",

    "errors": {

        "module\_name": \["The module\_name field is required."\]

    }

}

Or simpler:

{

    "status": 401,

    "message": "Unauthorized access"

}

---

## Module Naming Convention

**CRITICAL:** The `module_name` (API key) is DIFFERENT from `module_label` (UI display name).

| module\_name (use in API) | module\_label (shown in UI) |
| :---- | :---- |
| `Ticket` | Case |
| `Task` | Activity |
| `Contract` | Amc/Cmc |
| `ProductMaster` | Product Master |
| `Rma` | Rma |
| `CallCampaign` | Call Campaign |

**Always use `module_name` in API calls.**

To discover all module names, call the Metadata API (`POST /api/v2/mobile-layout`).

---

## Primary Key Format

All records use UUID v4 as primary keys:

Format: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx

Example: c41fb7f0-1564-4f70-81c5-90efaa4d7bae

- Stored as `char(36)` in the database  
- Always included as `id` field in responses  
- Required for Update and Detail API calls

---

## Timezone & UTC Convention

**All timestamps in Sangam CRM are stored in UTC.**

### Converting Current Time to UTC

**Python:**

from datetime import datetime, timezone

utc\_now \= datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')

print(utc\_now)  \# 2026-08-06 14:30:00

**JavaScript:**

const utcNow \= new Date().toISOString().slice(0, 19).replace('T', ' ');

console.log(utcNow);  // 2026-08-06 14:30:00

**curl (using date command):**

date \-u \+"%Y-%m-%d %H:%M:%S"

\# Output: 2026-08-06 14:30:00

**Go:**

import "time"

utcNow := time.Now().UTC().Format("2006-01-02 15:04:05")

fmt.Println(utcNow)  // 2026-08-06 14:30:00

**PHP:**

$utcNow \= gmdate('Y-m-d H:i:s');

echo $utcNow;  // 2026-08-06 14:30:00

**Java:**

import java.time.LocalDateTime;

import java.time.ZoneOffset;

String utcNow \= LocalDateTime.now(ZoneOffset.UTC)

    .format(java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss"));

// 2026-08-06 14:30:00

### Date Range Queries — Always Use UTC

When filtering by date, convert your local time range to UTC:

- If user says "today" → use UTC start/end of day  
- If user says "last 30 days" → subtract 30 days from current UTC time  
- If user says "this month" → first day of month 00:00:00 UTC to last day 23:59:59 UTC

**Example — "Today's leads" in IST (UTC+5:30):**

from datetime import datetime, timezone, timedelta

ist\_offset \= timedelta(hours=5, minutes=30)

now\_ist \= datetime.now(timezone.utc) \+ ist\_offset

today\_start\_ist \= now\_ist.replace(hour=0, minute=0, second=0, microsecond=0)

\# Convert back to UTC for query

today\_start\_utc \= today\_start\_ist \- ist\_offset

today\_end\_utc \= today\_start\_utc \+ timedelta(days=1)

query \= f"leads.created\_at \>= '{today\_start\_utc.strftime('%Y-%m-%d %H:%M:%S')}' AND leads.created\_at \< '{today\_end\_utc.strftime('%Y-%m-%d %H:%M:%S')}'"

---

## Timestamp Format

Format: YYYY-MM-DD HH:MM:SS

Example: 2026-08-06 14:30:00

- Always 24-hour format  
- Always UTC timezone  
- Space separator (not T)  
- No timezone offset suffix

---

## Query Parameter Guide

### Where is `query` used?

| API | Parameter |
| :---- | :---- |
| List View (`get-listview-data`) | `rest_data.query` |
| Audit (`audit-list`) | `rest_data.query` |

### Query Alias \= Table Prefix

Every module has a query alias (lowercase table name). You MUST prefix field names with this alias:

| Module | Query Alias | Example |
| :---- | :---- | :---- |
| Lead | `leads` | `leads.status = 'New'` |
| Account | `accounts` | `accounts.name LIKE '%Tech%'` |
| Contact | `contacts` | `contacts.email_primary IS NOT NULL` |
| Opportunity | `opportunities` | `opportunities.amount > 50000` |
| Ticket | `tickets` | `tickets.priority = 'High'` |
| Call | `calls` | `calls.status = 'Held'` |
| Quotation | `quotations` | `quotations.total_amount > 100000` |
| Contract | `contracts` | `contracts.end_date >= '2026-12-31'` |
| Product | `products` | `products.name LIKE '%Camera%'` |
| Vendor | `vendors` | `vendors.vendor_status = 'Active'` |
| Campaign | `campaigns` | `campaigns.status = 'Active'` |

### assigned\_user\_id Filter Examples

**Filter records assigned to a specific user:**

"query": "leads.assigned\_user\_id \= '813950f2-a806-46c6-86a7-3f69809c1c06'"

**Find unassigned records:**

"query": "leads.assigned\_user\_id IS NULL"

**Find records assigned to any user:**

"query": "leads.assigned\_user\_id IS NOT NULL"

**Combine assigned\_user\_id with other filters:**

"query": "leads.assigned\_user\_id \= '813950f2-a806-46c6-86a7-3f69809c1c06' AND leads.status \= 'New'"

---

## Query Operators Reference

| Operator | Description | Example |
| :---- | :---- | :---- |
| `=` | Exact match | `leads.status = 'New'` |
| `!=` | Not equal | `leads.status != 'Converted'` |
| `>` | Greater than | `opportunities.amount > 50000` |
| `<` | Less than | `leads.created_at < '2024-06-01'` |
| `>=` | Greater or equal | `tickets.created_at >= '2026-01-01 00:00:00'` |
| `<=` | Less or equal | `leads.untouched_since_days <= 30` |
| `BETWEEN` | Range (inclusive) | `created_at BETWEEN '2024-01-01' AND '2024-12-31'` |
| `LIKE` | Partial match (% \= wildcard) | `accounts.name LIKE '%Reliance%'` |
| `NOT LIKE` | Exclude partial match | `leads.email NOT LIKE '%test%'` |
| `IN` | Match any in list | `leads.status IN ('New', 'Assigned')` |
| `NOT IN` | Exclude any in list | `leads.status NOT IN ('Dead', 'Converted')` |
| `IS NULL` | Field is empty | `leads.assigned_user_id IS NULL` |
| `IS NOT NULL` | Field has value | `contacts.phone_mobile IS NOT NULL` |
| `AND` | Both conditions true | `status = 'New' AND amount > 1000` |
| `OR` | Either condition true | `status = 'New' OR status = 'Assigned'` |
| `()` | Group conditions | `(a = 1 OR b = 2) AND c = 3` |

### Unsupported Query Features

| Feature | Not Supported | Use Instead |
| :---- | :---- | :---- |
| Aggregate functions | `SUM()`, `COUNT()`, `AVG()` | CRM Reports |
| Grouping | `GROUP BY`, `HAVING` | CRM Reports |
| Joins | `JOIN`, `UNION` | API handles relationships automatically |
| SQL ordering | `ORDER BY` | Use `sort` and `order_by` API params |
| SQL limits | `LIMIT`, `OFFSET` | Use `max_result` API param |
| Complex subqueries | Nested subqueries | Use simple `IN` or `EXISTS` clauses |

---

## Module Query Aliases

Full reference for the `query` parameter:

| module\_name | Query Alias | Common Fields |
| :---- | :---- | :---- |
| Lead | `leads` | first\_name, last\_name, email\_primary, phone\_mobile, status, created\_at, untouched\_since\_days, assigned\_user\_id, next\_followup\_date |
| Account | `accounts` | name, account\_status, industry, rating, billing\_address\_city, billing\_address\_state, created\_at, assigned\_user\_id |
| Contact | `contacts` | first\_name, last\_name, email\_primary, phone\_mobile, designation, department, created\_at, assigned\_user\_id |
| Opportunity | `opportunities` | name, amount, sales\_stage, probability, expected\_closed\_date, created\_at, assigned\_user\_id |
| Ticket | `tickets` | name, status, priority, ticket\_type, ticket\_source, created\_at, assigned\_user\_id, due\_date |
| Call | `calls` | name, status, date\_start, duration\_hours, parent\_type, created\_at, assigned\_user\_id |
| Quotation | `quotations` | name, status, total\_amount, valid\_until, created\_at, assigned\_user\_id |
| Contract | `contracts` | name, status, start\_date, end\_date, contract\_value, created\_at, assigned\_user\_id |
| Product | `products` | name, product\_number, product\_type, unit\_price, created\_at |
| Vendor | `vendors` | name, vendor\_status, vendor\_type, phone, created\_at |
| Campaign | `campaigns` | name, status, campaign\_type, start\_date, end\_date, created\_at |
| Task | `tasks` | name, status, priority, date\_start, date\_due, parent\_type, assigned\_user\_id |

---

## Phone & Email Storage Format

Phone and email data are stored as JSON arrays within each record:

**phone\_json format:**

\[

    {

        "phone\_number": "+919879815299",

        "primary": true

    },

    {

        "phone\_number": "+919825012345",

        "primary": false

    }

\]

**email\_json format:**

\[

    {

        "id": "519e6b69-8460-441f-88e5-36cffb74e7f5",

        "email\_address": "user@example.com",

        "status": "valid",

        "primary": true,

        "module\_id": "record-uuid",

        "module\_name": "Ticket"

    }

\]

**Simple fields also available:**

- `phone_primary` → primary phone number as string  
- `email_primary` → primary email as string

---

## Custom Fields Convention

### Naming Pattern

Custom fields follow the `*_c` suffix convention:

| Custom Field Name | Description | Module |
| :---- | :---- | :---- |
| `equipment_sl_no_c` | Equipment Serial Number | Ticket |
| `pm_type_c` | Preventive Maintenance Type | Ticket |
| `business_impact_level_c` | Business Impact Level | Ticket |
| `urgency_c` | Urgency | Ticket |
| `risk_level_c` | Risk Level | Ticket |
| `users_impact_c` | Users Impact | Ticket |
| `regulatory_requirement_c` | Regulatory Requirement | Ticket |
| `total_score_c` | Total Score | Ticket |
| `id_c` | Custom ID field | Ticket |
| `area_c` | Area | Ticket |
| `location_c` | Location | Ticket |
| `problem_reported_c` | Problem Reported | Ticket |
| `product_reported_c` | Product Reported | Ticket |
| `select_state_c` | Selected State | Ticket |
| `qty_c` | Quantity | Ticket |
| `unit_price_c` | Unit Price | Ticket |
| `total_price_c` | Total Price | Ticket |
| `tax_c` | Tax | Ticket |
| `total_amount_c` | Total Amount | Ticket |

### How to Discover Custom Fields

1. Call Metadata API → `mobile_layout` → `fielddefs[]`  
2. Look for `is_custom: 1` → this is a custom field  
3. The field name always ends with `_c`

### Using Custom Fields in APIs

**Create:**

"name\_value\_list": {

    "name": "New Ticket",

    "equipment\_sl\_no\_c": "EQ-12345",

    "pm\_type\_c": "Quarterly",

    "business\_impact\_level\_c": "High"

}

**Update:**

"name\_value\_list": {

    "risk\_level\_c": "Critical",

    "total\_score\_c": "85"

}

**List View Query (Standard \+ Custom Fields):**

// Standard field only

"query": "tickets.status \= 'New'"

// Custom field only (use \_cstm suffix)

"query": "tickets\_cstm.equipment\_sl\_no\_c \= 'EQ-12345'"

// Multiple custom fields

"query": "tickets\_cstm.equipment\_sl\_no\_c \= 'EQ-12345' AND tickets\_cstm.pm\_type\_c \= 'Quarterly'"

// Combined standard \+ custom fields

"query": "tickets.status \= 'New' AND tickets\_cstm.business\_impact\_level\_c \= 'High' AND tickets.created\_at \>= '2026-01-01'"

// Custom field with date range

"query": "tickets.created\_at \>= '2026-01-01' AND tickets\_cstm.risk\_level\_c \= 'Critical'"

// Custom field null check

"query": "tickets\_cstm.equipment\_sl\_no\_c IS NULL"

**Detail select\_fields:**

"select\_fields": \["id", "ticket\_number", "name", "status", "equipment\_sl\_no\_c", "pm\_type\_c", "business\_impact\_level\_c"\]

### Custom Field Table Naming (CRITICAL for Queries)

When querying custom fields in List View API or Audit API, use the **`_cstm` suffix** for the table name in the `query` parameter.

#### Standard Fields vs Custom Fields

| Scenario | Query Alias | Example |
| :---- | :---- | :---- |
| Standard field | Module query alias | `tickets.status = 'New'` |
| Custom field | Module alias \+ `_cstm` | `tickets_cstm.equipment_sl_no_c = 'EQ-12345'` |
| Combined | Both aliases | `tickets.status = 'New' AND tickets_cstm.pm_type_c = 'Monthly'` |

#### Query Examples

// Standard field filter

"query": "tickets.status \= 'New'"

// Single custom field

"query": "tickets\_cstm.equipment\_sl\_no\_c \= 'EQ-12345'"

// Multiple custom fields

"query": "tickets\_cstm.equipment\_sl\_no\_c \= 'EQ-12345' AND tickets\_cstm.pm\_type\_c \= 'Quarterly'"

// Custom \+ standard combined

"query": "tickets.status \= 'New' AND tickets\_cstm.business\_impact\_level\_c \= 'High'"

// Custom field with date range

"query": "tickets.created\_at \>= '2026-01-01' AND tickets\_cstm.risk\_level\_c \= 'Critical'"

// Custom field null check

"query": "tickets\_cstm.equipment\_sl\_no\_c IS NULL"

#### Module Query Aliases for Custom Fields

| Module | Standard Query Alias | Custom Fields Query Alias |
| :---- | :---- | :---- |
| Lead | `leads` | `leads_cstm` |
| Account | `accounts` | `accounts_cstm` |
| Contact | `contacts` | `contacts_cstm` |
| Opportunity | `opportunities` | `opportunities_cstm` |
| Ticket | `tickets` | `tickets_cstm` |
| Call | `calls` | `calls_cstm` |
| Quotation | `quotations` | `quotations_cstm` |
| Contract | `contracts` | `contracts_cstm` |
| Product | `products` | `products_cstm` |
| Vendor | `vendors` | `vendors_cstm` |
| Campaign | `campaigns` | `campaigns_cstm` |
| Task | `tasks` | `tasks_cstm` |

#### How to Build Custom Field Queries

def build\_custom\_field\_query(module\_name, standard\_filters, custom\_filters):

    """Build a query with both standard and custom field filters."""

    query\_alias \= module\_name.lower() \+ "s"

    custom\_alias \= query\_alias \+ "\_cstm"

    conditions \= \[\]

    for field, value in standard\_filters.items():

        conditions.append(f"{query\_alias}.{field} \= '{value}'")

    for field, value in custom\_filters.items():

        conditions.append(f"{custom\_alias}.{field} \= '{value}'")

    return " AND ".join(conditions)

\# Example

query \= build\_custom\_field\_query(

    "Ticket",

    {"status": "New"},

    {"equipment\_sl\_no\_c": "EQ-12345", "pm\_type\_c": "Quarterly"}

)

\# Result: "tickets.status \= 'New' AND tickets\_cstm.equipment\_sl\_no\_c \= 'EQ-12345' AND tickets\_cstm.pm\_type\_c \= 'Quarterly'"

---

## Custom Field Types Reference

| Type | Value Format | Example |
| :---- | :---- | :---- |
| `text` | String | `"EQ-12345"` |
| `number` | Integer/Decimal | `"100"` or `"99.5"` |
| `select` | Dropdown value (from dom\_list) | `"High"` |
| `date` | `YYYY-MM-DD` | `"2026-08-06"` |
| `datetime` | `YYYY-MM-DD HH:MM:SS` | `"2026-08-06 14:30:00"` |
| `bool` | `"1"` or `"0"` | `"1"` |
| `relate` | UUID of related record | `"a80e3f08-aafa-4526-871d-1996ea09bfc2"` |
| `phone` | String | `"9825012345"` |
| `email` | String | `"user@example.com"` |
| `url` | URL string | `"https://example.com"` |
| `currency` | Decimal | `"150000.00"` |

---

## Soft Deletes

Records are never hard-deleted. Instead, a `deleted_at` timestamp is set:

{

    "deleted\_at": "2026-08-06 14:30:00"  // Record is soft-deleted

}

- `deleted_at: ""` or `deleted_at: null` → Record is active  
- `deleted_at: "2026-08-06..."` → Record is deleted (but still in database)

List view queries automatically exclude soft-deleted records unless you explicitly filter for them.

---

## Quick Start Flow

Complete flow to build a product using Sangam CRM API:

### Step 1: Login

curl \-X POST 'https://YOUR\_DOMAIN/api/v2/login' \\

  \-H 'Content-Type: application/json' \\

  \-d '{ "user\_name": "Admin", "password": "Admin@123" }'

### Step 2: Get Metadata (field definitions for your module)

curl \-X POST 'https://YOUR\_DOMAIN/api/v2/mobile-layout' \\

  \-H 'Content-Type: application/json' \\

  \-H 'Authorization: Bearer YOUR\_TOKEN' \\

  \-d '{ "rest\_data": { "type": "all" } }'

### Step 3: Create a Record

curl \-X POST 'https://YOUR\_DOMAIN/api/v1/setentry-create' \\

  \-H 'Content-Type: application/json' \\

  \-H 'Authorization: Bearer YOUR\_TOKEN' \\

  \-d '{

    "rest\_data": {

      "module\_name": "Lead",

      "name\_value\_list": {

        "name": "John Doe",

        "phone\_primary": "9825012345",

        "email\_primary": "john@example.com",

        "status": "New"

      }

    }

  }'

### Step 4: List Records with Filters

curl \-X POST 'https://YOUR\_DOMAIN/api/v2/get-listview-data' \\

  \-H 'Content-Type: application/json' \\

  \-H 'Authorization: Bearer YOUR\_TOKEN' \\

  \-d '{

    "rest\_data": {

      "module\_name": "Lead",

      "max\_result": 10,

      "sort": "created\_at",

      "order\_by": "DESC",

      "query": "leads.status \= '\\''New'\\'' AND leads.created\_at \>= '\\''2026-01-01'\\''",

      "name\_value\_list": {

        "select\_fields": \["id", "name", "status", "phone\_primary", "email\_primary"\]

      }

    }

  }'

### Step 5: Get Record Detail

curl \-X POST 'https://YOUR\_DOMAIN/api/v1/getentry-detail' \\

  \-H 'Content-Type: application/json' \\

  \-H 'Authorization: Bearer YOUR\_TOKEN' \\

  \-d '{

    "rest\_data": {

      "action": "show",

      "module\_name": "Lead",

      "id": "RECORD\_UUID\_FROM\_STEP\_3",

      "select\_fields": \["id", "name", "status", "phone\_primary", "email\_primary"\],

      "select\_relate\_fields": \[\]

    }

  }'

### Step 6: Update a Record

curl \-X POST 'https://YOUR\_DOMAIN/api/v1/setentry-update' \\

  \-H 'Content-Type: application/json' \\

  \-H 'Authorization: Bearer YOUR\_TOKEN' \\

  \-d '{

    "rest\_data": {

      "module\_name": "Lead",

      "id": "RECORD\_UUID",

      "name\_value\_list": {

        "status": "Assigned",

        "assigned\_user\_id": "USER\_UUID"

      }

    }

  }'

### Step 7: Logout

curl \-X POST 'https://YOUR\_DOMAIN/api/v1/logout' \\

  \-H 'Content-Type: application/json' \\

  \-H 'Authorization: Bearer YOUR\_TOKEN'

---

## | `10-audit.md` | Audit List API | | `11-module-usage.md` | Module Usage Stats API | | `12-integration-guides.md` | Common integration patterns |

# Authentication API

> Every API call starts here. Login to get a Bearer Token, then use it for all subsequent requests.

---

## Table of Contents

1. [Login API](#login-api)  
2. [Logout API](#logout-api)  
3. [Token Management Best Practices](#token-management-best-practices)

---

## Login API

### Endpoint

POST /api/v2/login

### Authentication Required

No — this is how you obtain the token.

### Purpose

Authenticates a CRM user and returns a Bearer Token (JWT). This token must be included in the `Authorization` header for all other API calls.

### Request Anatomy

#### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |

> No `Authorization` header needed — you don't have a token yet.

#### Request Body

| Parameter | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| `user_name` | string | Yes | CRM username (e.g., "Admin") |
| `password` | string | Yes | CRM password (e.g., "Admin@123") |

### Request Example

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v2/login' \\

  \--header 'Accept-Encoding: gzip, deflate, br' \\

  \--header 'Content-Type: application/json' \\

  \--header 'Accept: application/json' \\

  \--data-raw '{

    "user\_name": "Admin",

    "password": "Admin@123"

  }'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v2/login"

payload \= {

    "user\_name": "Admin",

    "password": "Admin@123"

}

headers \= {

    "Accept": "application/json",

    "Accept-Encoding": "gzip, deflate, br",

    "Content-Type": "application/json"

}

response \= requests.post(url, json=payload, headers=headers)

data \= response.json()

token \= data\["data"\]\["token"\]

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v2/login', {

  method: 'POST',

  headers: {

    'Accept': 'application/json',

    'Accept-Encoding': 'gzip, deflate, br',

    'Content-Type': 'application/json'

  },

  body: JSON.stringify({

    user\_name: 'Admin',

    password: 'Admin@123'

  })

});

const data \= await response.json();

const token \= data.data.token;

### Response Example

{

    "status": 200,

    "message": "Login successful",

    "data": {

        "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJodHRwczovL3lvdXJfZG9tYWluLmNvbSIsImF1ZCI6Imh0dHBzOi8veW91cl9kb21haW4uY29tIiwiaWF0IjoxNzIwMDAwMDAwLCJleHAiOjE3MjAwMDM2MDB9.signature\_here",

        "user\_id": "abc123-def456-ghi789",

        "user\_name": "Admin",

        "role": "Administrator"

    }

}

### Response Fields Explained

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `message` | string | Human-readable status message. |
| `data.token` | string | **JWT Bearer Token.** Store this securely. Include it as `Authorization: Bearer TOKEN` in all subsequent API calls. |
| `data.user_id` | string | UUID of the logged-in user. Use this as `assigned_user_id` when creating records. |
| `data.user_name` | string | Display name of the logged-in user. |
| `data.role` | string | Permission level (e.g., "Administrator", "Manager", "User"). Determines which modules/APIs are accessible. |

### Error Responses

**Invalid credentials:**

{

    "status": 401,

    "message": "Invalid username or password"

}

**Missing fields:**

{

    "status": 400,

    "message": "Validation failed",

    "errors": {

        "user\_name": \["The user\_name field is required."\],

        "password": \["The password field is required."\]

    }

}

### Important Notes

1. Store the token securely — it grants full access to the user's CRM data  
2. Token expires after inactivity — re-login if you get 401 errors  
3. Each user gets 60 requests per minute (rate limit)  
4. The `user_id` returned is the UUID — use this for `assigned_user_id` fields

---

## Logout API

### Endpoint

POST /api/v1/logout

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Invalidates the current Bearer Token, ending the session. After logout, the token will no longer work for any API calls.

### Request Anatomy

#### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

#### Request Body

No body required — the token in the header is what gets invalidated.

### Request Example

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v1/logout' \\

  \--header 'Accept: application/json' \\

  \--header 'Content-Type: application/json' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v1/logout"

headers \= {

    "Accept": "application/json",

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, headers=headers)

print(response.json())  \# {"status": 200, "message": "Logout successful"}

### Response Example

{

    "status": 200,

    "message": "Logout successful"

}

### After Logout

- The token is immediately invalidated  
- Any subsequent API calls with this token will return `401 Unauthorized`  
- To access the CRM again, call the Login API to get a new token

---

## Token Management Best Practices

### Store Token Securely

\# Good — store in environment variable or secure vault

import os

token \= os.environ.get("SANGAM\_CRM\_TOKEN")

\# Bad — hardcoded in source code

token \= "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."

### Handle Token Expiry

def make\_api\_call(endpoint, payload):

    headers \= {

        "Authorization": f"Bearer {token}",

        "Content-Type": "application/json"

    }

    response \= requests.post(endpoint, json=payload, headers=headers)

    if response.status\_code \== 401:

        \# Token expired — re-login

        new\_token \= login(username, password)

        headers\["Authorization"\] \= f"Bearer {new\_token}"

        response \= requests.post(endpoint, json=payload, headers=headers)

    return response.json()

### Reuse Token Across Calls

\# Login once, use token for all subsequent calls

token \= login("Admin", "Admin@123")

\# All these calls use the same token

create\_lead(token, lead\_data)

list\_tickets(token, filters)

get\_record\_detail(token, "Ticket", record\_id)

\# Logout when done

logout(token)

---

## | `12-integration-guides.md` | Complete integration flow examples |

# Metadata API (Mobile Layout)

> Call this API FIRST after login. It returns the complete blueprint of every module — which fields exist, their types, dropdown values, conditional rules, and where they appear in the UI.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Structure](#response-structure)  
4. [modules\[\] — Available Modules](#modules---available-modules)  
5. [mobile\_layout\[\] — Mobile Rendering Blueprint](#mobile_layout---mobile-rendering-blueprint)  
6. [web\_layout\[\] — Desktop Rendering Blueprint](#web_layout---desktop-rendering-blueprint)  
7. [dom\_list — Dropdown Option Sets](#dom_list---dropdown-option-sets)  
8. [field\_dependency — Conditional Visibility Rules](#field_dependency---conditional-visibility-rules)  
9. [subpanel\_modules — Related Sub-Panels](#subpanel_modules---related-sub-panels)  
10. [Practical Examples](#practical-examples)

---

## Overview

### Endpoint

POST /api/v2/mobile-layout

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Returns the complete layout blueprint for all CRM modules. This tells you:

- Which modules exist in the CRM  
- Which fields appear on list views, detail pages, edit forms, and search screens  
- Field types (text, select, date, relate, etc.)  
- Which fields are required, readonly, or searchable  
- Dropdown option values for select fields  
- Conditional field visibility rules  
- Related sub-panels

**Why this matters:** If your admin adds a custom field to the CRM, calling this API will automatically include it. Your product doesn't need code changes when the CRM configuration changes.

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

### Request Body

| Parameter | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| `rest_data` | object | Yes | Wrapper object for all parameters |
| `rest_data.type` | string | Yes | Layout type. Use `"all"` to get all modules. |

### Request Example

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v2/mobile-layout' \\

  \--header 'Accept-Encoding: gzip, deflate, br' \\

  \--header 'Accept: application/json' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN' \\

  \--header 'Content-Type: application/json' \\

  \--data '{

    "rest\_data": {

      "type": "all"

    }

  }'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v2/mobile-layout"

payload \= {

    "rest\_data": {

        "type": "all"

    }

}

headers \= {

    "Accept": "application/json",

    "Accept-Encoding": "gzip, deflate, br",

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, json=payload, headers=headers)

data \= response.json()

\# Access available modules

modules \= data\["modules"\]

for mod in modules:

    print(f"{mod\['module\_name'\]} → {mod\['module\_label'\]}")

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v2/mobile-layout', {

  method: 'POST',

  headers: {

    'Accept': 'application/json',

    'Accept-Encoding': 'gzip, deflate, br',

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${token}\`

  },

  body: JSON.stringify({

    rest\_data: { type: 'all' }

  })

});

const data \= await response.json();

---

## Response Structure

The response is a large JSON object with these top-level sections:

Response

├── status                          (number)  — HTTP status code

├── modules\[\]                       (array)   — List of all available CRM modules

├── mobile\_layout\[\]                 (array)   — Mobile app rendering blueprint per module

│   ├── module\_name                 (string)  — Module API key

│   ├── table\_name                  (string)  — Database table name

│   ├── module\_singular             (string)  — Singular label

│   ├── module\_plural               (string)  — Plural label

│   ├── module\_label                (string)  — Display label

│   ├── web                         (boolean) — Available on web?

│   ├── mobile                      (boolean) — Available on mobile?

│   ├── route\_name                  (string)  — URL route name

│   ├── layoutdefs                  (object)  — Field layouts per view type

│   │   ├── list\[\]                  (array)   — Fields on list screen

│   │   ├── detail\[\]                (array)   — Fields on detail screen

│   │   ├── edit\[\]                  (array)   — Fields on edit form

│   │   ├── checkin-checkout\[\]      (array)   — Fields on check-in/out

│   │   ├── global-search\[\]         (array)   — Searchable fields

│   │   └── initial-filter\[\]        (array)   — Filter panel fields

│   └── fielddefs\[\]                 (array)   — Field definitions

│       ├── name                    (string)  — Backend field name

│       ├── type                    (string)  — Field type

│       ├── readonly                (string)  — "1" \= read-only

│       ├── required                (string)  — "1" \= mandatory

│       ├── searchable              (string)  — "1" \= searchable

│       ├── unique                  (number)  — 1 \= unique value

│       ├── display\_label           (string)  — Human-readable label

│       ├── options                 (string)  — dom\_list key for dropdown values

│       ├── module                  (string)  — Related module (for relate fields)

│       ├── mapping\_relationship    (string)  — Relationship mapping

│       └── is\_custom               (number)  — 0 \= standard, 1 \= custom field

├── web\_layout\[\]                    (array)   — Desktop web rendering (tabs/panels)

├── dom\_list{}                      (object)  — Dropdown option values

│   └── \[key\]\[\]                     (array)   — e.g., ticket\_status\_list → \[{value: "New"}, ...\]

├── field\_dependency\[\]              (array)   — Conditional visibility rules

│   ├── trigger                     (string)  — Which field triggers the rule

│   ├── key                         (string)  — Value that triggers

│   ├── module\_name                 (string)  — Which module

│   ├── values\[\]                    (array)   — Fields to show/hide

│   │   ├── field\_name              (string)  — Field to affect

│   │   └── visibility              (boolean) — true \= show, false \= hide

│   └── fields\_required\[\]           (array)   — Fields that become mandatory

└── subpanel\_modules\[\]              (array)   — Related sub-panels on detail page

---

## modules\[\] — Available Modules

Each entry in the `modules` array represents a CRM module:

{

    "module\_name": "Ticket",

    "module\_label": "Case"

}

### Full Module List

| module\_name | module\_label | Description |
| :---- | :---- | :---- |
| `Account` | Account | Business accounts/clients |
| `Contact` | Contact | Individual contacts |
| `Lead` | Lead | Sales leads |
| `Opportunity` | Opportunity | Sales opportunities/deals |
| `Quotation` | Quotation | Price quotations |
| `Ticket` | Case | Support tickets/cases |
| `Task` | Activity | Tasks and activities |
| `Contract` | Amc/Cmc | Contracts, AMCs, CMCs |
| `Product` | Product | Products |
| `ProductMaster` | Product Master | Product master catalog |
| `User` | User | CRM users |
| `Vendor` | Vendor | Vendor records |
| `Campaign` | Campaign | Marketing campaigns |
| `Rma` | Rma | Return Merchandise Authorization |
| `CallCampaign` | Call Campaign | Call campaigns |

### Important

- **Always use `module_name`** (not `module_label`) in all other API calls  
- The "Case" module is always addressed as `"Ticket"` in API calls  
- The "Activity" module is always addressed as `"Task"` in API calls

---

## mobile\_layout\[\] — Mobile Rendering Blueprint

Each entry describes how a module is rendered in the mobile app.

### Example — Ticket Module (trimmed)

{

    "module\_name": "Ticket",

    "table\_name": "tickets",

    "module\_singular": "Case",

    "module\_plural": "Cases",

    "module\_label": "Cases",

    "web": true,

    "mobile": true,

    "route\_name": "tickets",

    "layoutdefs": {

        "list": \[

            "ticket\_number", "account\_id", "name", "status", "due\_date"

        \],

        "detail": \[

            "ticket\_number", "name", "account\_id", "select\_state\_c",

            "customer\_type", "contact\_id", "product\_id", "phone",

            "email", "address", "status", "due\_date",

            "problem\_observed", "ticket\_source", "ticket\_type",

            "support\_mode", "comment", "resolution", "ticket\_charges",

            "closed\_date", "assigned\_user\_id", "team\_id",

            "created\_at", "updated\_at", "tag"

        \],

        "edit": \[

            "name", "account\_id", "select\_state\_c", "customer\_type",

            "contact\_id", "product\_id", "phone", "email", "address",

            "status", "equipment\_sl\_no\_c", "due\_date",

            "problem\_observed", "ticket\_source", "ticket\_type",

            "support\_mode", "comment", "resolution",

            "assigned\_user\_id", "team\_id"

        \],

        "checkin-checkout": \[

            "status", "due\_date", "spare\_cost", "other\_cost", "comment"

        \],

        "global-search": \[\],

        "initial-filter": \[\]

    }

}

### How to Use layoutdefs

| Layout Type | Purpose | Use Case |
| :---- | :---- | :---- |
| `list` | Fields shown in list/table view | Build a data table |
| `detail` | Fields shown on detail page | Build a detail screen |
| `edit` | Fields on the edit form | Build an edit form |
| `checkin-checkout` | Fields for field technician check-in/out | Build a mobile check-in screen |
| `global-search` | Fields available for global search | Build a search interface |
| `initial-filter` | Fields for initial filtering | Build a filter panel |

---

## fielddefs\[\] — Field Definitions (Complete Reference)

Each field in a module has a definition object. This section explains EVERY parameter based on the actual CRM source code.

---

### All Field Types

| Type | Label | Database Type | Description |
| :---- | :---- | :---- | :---- |
| `text` | Text | string(255) | Short text input (max 255 chars) |
| `textarea` | Text Area | text | Multi-line text (descriptions, notes) |
| `comment` | Comment | text | Comments, remarks |
| `multi-address` | Multi Address | text | Full address (street, city, state, country, postal code) |
| `integer` | Integer | bigint | Whole numbers |
| `decimal` | Decimal | decimal(16,2) | Numbers with decimal places |
| `percentage` | Percentage | decimal(16,2) | Percentage values |
| `currency` | Currency | decimal(16,2) | Monetary values |
| `date` | Date | date | Date only (YYYY-MM-DD) |
| `datetime` | Date and Time | datetime | Date and time (YYYY-MM-DD HH:MM:SS) |
| `time` | Time | time | Time only |
| `checkbox` | Check Box | boolean(2) | True/false toggle |
| `multi-email` | Multi Email | string(255) | Multiple email addresses (JSON array) |
| `multi-phone` | Multi Phone | string(255) | Multiple phone numbers (JSON array) |
| `relate` | Relate | string(255) | Link to another module (UUID) |
| `flex-relate` | Flex Relate | string(255) | Flexible relationship field |
| `select` | Select | string(100) | Single-select dropdown |
| `multi-select` | Multi Select | text | Multi-select dropdown |
| `url` | URL | text | Website URL |
| `untouched` | Untouched | integer | Auto-calculated untouched duration |
| `number` | Number | integer | Numeric value |
| `duration` | Duration | time | Time duration |
| `multi-tag` | Multi Tag | text | Tags/labels |
| `attachment` | Attachment | text(255) | File attachment reference |

---

### Complete Parameter Reference

Every field has these core parameters. Additional parameters depend on the field type.

#### Core Parameters (All Field Types)

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `name` | Field Name | string | **Backend field name.** Use this in ALL API calls. Custom fields end with `_c`. |
| `type` | Field Type | string | Determines data storage and UI rendering. See field types table above. |
| `display_label` | Display Label | string | **Human-readable label.** Shown in CRM UI for form labels and column headers. |
| `system_label` | System Label | string | Internal localization key (e.g., `"LBL_NAME"`). Not used in API calls. |
| `audit` | Change Log | string/number | `"1"` \= track changes in audit trail. `"0"` \= don't track. |
| `readonly` | Read Only | string/number | `"1"` \= field cannot be edited. `"0"` \= editable. |
| `required` | Required | string/number | `"1"` \= field must have a value for create/update. `"0"` \= optional. |
| `searchable` | Searchable | string/number | `"1"` \= field can be searched and filtered. `"0"` \= not searchable. |
| `importable` | Importable | string | `"yes"` \= can be imported via CSV. `"no"` or `""` \= not importable. `"required"` \= mandatory for import. |
| `reportable` | Reportable | string/number | `"1"` \= field can be used in CRM reports. |
| `inline_edit` | Inline Edit | string/number | `"1"` \= can be edited directly in list view. `"0"` \= must open edit form. |
| `mass_update` | Mass Update | string/number | `"1"` \= can be updated for multiple records at once. `"0"` \= individual edit only. |
| `automation` | Workflow | string/number | `"1"` \= field can be used in workflow automation rules. |
| `dependent` | Dependent | string/number | `"0"` or `"1"`. Whether field options depend on another field's value. |
| `help_text` | Help Text | string | Tooltip or help message shown next to the field. |
| `comment_text` | Comment Text | string | Internal documentation about the field. |
| `value` | Default Value | string | Pre-filled value for new records (usually empty `""`). |
| `mapping` | Mapping | string/number | `"0"` or `"1"`. Whether field is used in data mapping. |
| `mapping_relationship` | Map From Module | string | Which relationship this field maps to (e.g., `"product_id"`, `"contact_id"`). |
| `mapping_fields` | Mapping Field | string | Other fields that map to this field. |
| `calculate_value` | Calculate Value | string/number | `"0"` or `"1"`. Whether field value is auto-calculated. |
| `is_custom` | Custom Field | number | `0` \= standard field, `1` \= custom field (always ends with `_c`). |

#### Text-Specific Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `length` | Length | string | Maximum character length (e.g., `"255"`). |
| `global_search` | Global Search | string/number | `"1"` \= included in global search across modules. |
| `placeholder` | Placeholder | string | Hint text shown in empty input fields. |
| `addClass` | Add Class | string | CSS class for custom styling. |
| `duplicate_analysis` | Check Duplicate | string/number | `"1"` \= perform duplicate analysis on this field. |
| `fields_filter_type` | Find Duplicate On | string | `"exact"` \= exact match, `"similar"` \= fuzzy match. |
| `duplicate_prevention` | Duplicate Prevention | string/number | `"1"` \= prevent duplicate records based on this field. |
| `importable_check_duplicate` | Importable Check Duplicate | string/number | `"0"` or `"1"`. Check for duplicates during import. |
| `importable_check_update` | Importable Check Update | string/number | `"0"` or `"1"`. Check for updates during import. |
| `checkout_mapping` | Checkout Mapping | string | Field used in checkout/checkin process. |
| `checkout_mapping_field` | Checkout Mapping Field | string | Which field maps to checkout. |
| `checkout_status_field` | Checkout Status Field | string | Which field tracks checkout status. |

#### Textarea/Comment-Specific Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `rows` | Rows | string | Number of visible rows (e.g., `"3"`). |
| `cols` | Cols | string | Number of visible columns (e.g., `"0"` \= auto). |

#### Select Field Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `options` | Options | string | **Dropdown list key.** Key into `dom_list` to get valid values (e.g., `"ticket_status_list"`). |
| `function` | Function | string | Dynamic options function (usually empty). |

#### Relate Field Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `module` | Module | string | **Related module name.** Which module this field links to (e.g., `"Account"`, `"User"`). |
| `relate` | Relate | string | `"default"` for standard relationships. |
| `table_name` | Table Name | string | Database table for the relationship (e.g., `"account_account"`). |
| `global_search` | Global Search | string/number | `"1"` \= included in global search. |

#### Numeric Field Parameters (Integer, Decimal, Percentage, Currency)

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `max_digit_allowed` | Max Digit Allowed | string | Maximum digits allowed. Options: `""`, `"4"` to `"16"`. |
| `number_decimal_places` | No Of Decimal Places | string | Decimal places allowed. Options: `""`, `"1"` to `"6"`. |
| `rounding` | Rounding | string | Rounding method for the number. |
| `global_search` | Global Search | string/number | `"1"` \= included in global search (for number type). |
| `disable_formate` | Disable Format | string/number | Disable number formatting. |

#### Date/Datetime Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `back_date` | Prevent Back Date | string | `"1"` \= prevent selecting dates in the past. |
| `max_date` | Max Date | string | Maximum allowed date. |
| `max_date_range` | Max No of Days | string | Maximum number of days allowed from current date. |

#### Multi-Phone/Email Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `allow_duplicate_on` | Check Duplicate On | string | `"all"` \= check all phones, `"primary"` \= check primary only. |
| `duplicate_analysis` | Check Duplicate | string/number | `"1"` \= perform duplicate analysis. |
| `duplicate_prevention` | Duplicate Prevention | string/number | `"1"` \= prevent duplicates. |

#### URL Field Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `placeholder` | Placeholder | string | Hint text (e.g., `"www.example.com"`). |
| `field_rows` | Field Rows | string | Display rows for URL field. |
| `field_column` | Field Column | string | Display columns for URL field. |

#### Untouched Field Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `from` | From Date | string | Start date for untouched calculation. |
| `to` | To Date | string | End date for untouched calculation. |
| `interval_in` | Aging In | string | Time unit for aging calculation. |
| `related_field_name` | Related Field Name | string | Which field to track for untouched status. |
| `disable_calculation_post_date` | Disable Calculation Post-Date | string | Stop calculation after a specific date. |

#### Multi-Tag Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `maxlength` | Max Length | number | Maximum characters allowed (e.g., `255`). |
| `addClass` | Add Class | string | CSS class for custom styling. |

#### Flex-Relate Parameters

| Parameter | Label | Type | Description |
| :---- | :---- | :---- | :---- |
| `module` | Module | string | Related module name. |
| `options` | Options | string | Options key. |
| `maxlength` | Max Length | string | Maximum character length. |

---

### Importable Values

| Value | Description |
| :---- | :---- |
| `"yes"` | Field can be imported |
| `"no"` | Field cannot be imported |
| `"required"` | Field is mandatory for import |

### Duplicate Filter Types

| Value | Description |
| :---- | :---- |
| `"exact"` | Exact match for duplicate detection |
| `"similar"` | Fuzzy/similar match for duplicate detection |

### Phone/Email Duplicate Check

| Value | Description |
| :---- | :---- |
| `"all"` | Check all phone/email entries |
| `"primary"` | Check only primary phone/email |

### Max Digit Allowed Options

| Value | Description |
| :---- | :---- |
| `""` | No limit |
| `"4"` to `"16"` | Maximum digits allowed |

### Decimal Place Options

| Value | Description |
| :---- | :---- |
| `""` | Default (2 places) |
| `"1"` to `"6"` | Number of decimal places |

---

### Custom Field Table Naming

> **See `00-sangam-api-basics.md`** → Custom Fields Convention → Custom Field Table Naming section for complete reference on querying custom fields with the `_cstm` suffix.

---

### How to Use fielddefs in Practice

#### 1\. Check if a Field Is Required

required\_fields \= \[

    f for f in module\["fielddefs"\]

    if f.get("required") \== "1" or f.get("required") \== 1

\]

for field in required\_fields:

    print(f"REQUIRED: {field\['name'\]} ({field\['display\_label'\]})")

#### 2\. Check if a Field Is Read-Only

readonly\_fields \= \[

    f for f in module\["fielddefs"\]

    if f.get("readonly") \== "1" or f.get("readonly") \== 1

\]

for field in readonly\_fields:

    print(f"READONLY: {field\['name'\]} ({field\['display\_label'\]})")

#### 3\. Get All Editable Fields

editable\_fields \= \[

    f for f in module\["fielddefs"\]

    if f.get("readonly") \!= "1" and f.get("readonly") \!= 1

\]

#### 4\. Get All Importable Fields

importable\_fields \= \[

    f for f in module\["fielddefs"\]

    if f.get("importable") \== "yes"

\]

#### 5\. Get All Mass-Updateable Fields

mass\_update\_fields \= \[

    f for f in module\["fielddefs"\]

    if f.get("mass\_update") \== "1" or f.get("mass\_update") \== 1

\]

#### 6\. Get All Audited Fields

audited\_fields \= \[

    f for f in module\["fielddefs"\]

    if f.get("audit") \== "1" or f.get("audit") \== 1

\]

#### 7\. Build a Complete Form Definition

def build\_form\_from\_metadata(module, dom\_list):

    """Build a complete form definition from metadata."""

    form \= {

        "required": \[\],

        "optional": \[\],

        "readonly": \[\],

        "selects": {},

        "relates": {}

    }

    for field in module\["fielddefs"\]:

        field\_info \= {

            "name": field\["name"\],

            "label": field\["display\_label"\],

            "type": field\["type"\],

            "is\_custom": field.get("is\_custom", 0\) \== 1

        }

        if field.get("readonly") \== "1":

            form\["readonly"\].append(field\_info)

            continue

        if field.get("required") \== "1":

            form\["required"\].append(field\_info)

        else:

            form\["optional"\].append(field\_info)

        if field\["type"\] \== "select" and field.get("options"):

            form\["selects"\]\[field\["name"\]\] \= {

                "label": field\["display\_label"\],

                "options\_key": field\["options"\],

                "options": dom\_list.get(field\["options"\], \[\])

            }

        if field\["type"\] \== "relate" and field.get("module"):

            form\["relates"\]\[field\["name"\]\] \= {

                "label": field\["display\_label"\],

                "module": field\["module"\]

            }

    return form

\# Usage

for module in data\["mobile\_layout"\]:

    if module\["module\_name"\] \== "Account":

        form \= build\_form\_from\_metadata(module, data\["dom\_list"\])

        print(f"Required: {len(form\['required'\])}")

        print(f"Optional: {len(form\['optional'\])}")

        print(f"Readonly: {len(form\['readonly'\])}")

        print(f"Selects: {list(form\['selects'\].keys())}")

        print(f"Relates: {list(form\['relates'\].keys())}")

#### 8\. Validate Data Before Create/Update

def validate\_record\_data(module, data\_to\_validate, dom\_list):

    """Validate data before creating/updating a record."""

    errors \= \[\]

    for field in module\["fielddefs"\]:

        field\_name \= field\["name"\]

        value \= data\_to\_validate.get(field\_name)

        if field.get("required") \== "1" and (value is None or value \== ""):

            errors.append(f"{field\['display\_label'\]} is required")

        if field.get("readonly") \== "1" and value is not None:

            errors.append(f"{field\['display\_label'\]} is read-only")

        if field\["type"\] \== "select" and value and field.get("options"):

            valid\_options \= dom\_list.get(field\["options"\], \[\])

            valid\_values \= \[list(opt.values())\[0\] for opt in valid\_options if list(opt.keys())\[0\]\]

            if value not in valid\_values:

                errors.append(f"Invalid value for {field\['display\_label'\]}: {value}")

    return errors

#### 9\. Query Custom Fields with Correct Table Alias

def build\_custom\_field\_query(module\_name, standard\_filters, custom\_filters):

    """Build a query with both standard and custom field filters."""

    query\_alias \= module\_name.lower() \+ "s"

    custom\_alias \= query\_alias \+ "\_cstm"

    conditions \= \[\]

    for field, value in standard\_filters.items():

        conditions.append(f"{query\_alias}.{field} \= '{value}'")

    for field, value in custom\_filters.items():

        conditions.append(f"{custom\_alias}.{field} \= '{value}'")

    return " AND ".join(conditions)

\# Example

query \= build\_custom\_field\_query(

    "Ticket",

    {"status": "New"},

    {"equipment\_sl\_no\_c": "EQ-12345", "pm\_type\_c": "Quarterly"}

)

\# Result: "tickets.status \= 'New' AND tickets\_cstm.equipment\_sl\_no\_c \= 'EQ-12345' AND tickets\_cstm.pm\_type\_c \= 'Quarterly'"

---

## dom\_list — Dropdown Option Sets

The `dom_list` object provides the option values for every select-type field:

### Example — Ticket Dropdowns

{

    "ticket\_status\_list": \[

        { "Assigned": "Assigned" },

        { "Closed": "Closed" },

        { "Waiting For Customer Approval": "Waiting For Customer Approval" },

        { "Cancelled": "Cancelled" },

        { "Pending for parts": "Pending for parts" },

        { "Resolved": "Resolved" }

    \],

    "ticket\_priority\_list": \[

        { "": "" },

        { "Normal": "Normal" },

        { "High": "High" },

        { "Critical": "Critical" }

    \],

    "customer\_type\_list": \[

        { "": "" },

        { "Dealer": "Dealer" },

        { "End User": "End User-Customer" },

        { "Partner": "Partner" },

        { "Vendor": "Vendor" }

    \]

}

### How to Use dom\_list

1. Find the field in `fielddefs[]` — note its `options` value (e.g., `"ticket_status_list"`)  
2. Look up that key in `dom_list` to get the valid values  
3. Use those values when creating/updating records

**Example:** To set status to "High" on a ticket:

"name\_value\_list": {

    "priority": "High"

}

### Common Dropdown Lists

| List Key | Module | Values |
| :---- | :---- | :---- |
| `ticket_status_list` | Ticket | Assigned, Closed, Waiting For Customer Approval, Cancelled, Pending for parts, Resolved |
| `ticket_priority_list` | Ticket | Normal, High, Critical |
| `customer_type_list` | Ticket | Dealer, End User, Partner, Vendor |
| `lead_status_list` | Lead | New, Assigned, In Process, Converted, Dead |
| `opportunity_sales_stage_list` | Opportunity | Prospecting, Qualification, Needs Analysis, Value Proposition, Closed Won, Closed Lost |
| `account_type_list` | Account | Customer, Competitor, Vendor, Partner |

---

## field\_dependency — Conditional Visibility Rules

Defines which fields are shown or required when another field is set to a given value:

### Example

\[

    {

        "key": "Closed",

        "trigger": "status",

        "module\_name": "Ticket",

        "values": \[

            { "field\_name": "equipment\_sl\_no\_c", "visibility": true }

        \],

        "fields\_required": \["equipment\_sl\_no\_c"\]

    },

    {

        "key": "pm\_call",

        "trigger": "ticket\_type",

        "module\_name": "Ticket",

        "values": \[

            { "field\_name": "pm\_type\_c", "visibility": true }

        \],

        "fields\_required": \["pm\_type\_c"\]

    }

\]

### How to Interpret

| Property | Meaning |
| :---- | :---- |
| `trigger` | The field that triggers the rule (e.g., `status`) |
| `key` | The value that triggers it (e.g., `"Closed"`) |
| `values[]` | Fields to show/hide when triggered |
| `values[].field_name` | Which field to affect |
| `values[].visibility` | `true` \= show this field |
| `fields_required[]` | Fields that become mandatory when triggered |

### Practical Use

When building an edit form:

1. User changes `status` to `"Closed"`  
2. Check `field_dependency` for `trigger: "status"`, `key: "Closed"`  
3. Show `equipment_sl_no_c` field (visibility: true)  
4. Make it required (in `fields_required`)

---

## subpanel\_modules — Related Sub-Panels

Lists the related-record sub-panels available on a module's detail page:

\[

    "QuotationLineItem",

    "CollectionLineItem",

    "User",

    "TravelExpenseLineItem",

    "OpportunityLineItem",

    "EmailEvent",

    "EmailRecipient",

    "CheckList",

    "RuleEngine",

    "ApprovalJob",

    "ArrivalEstimate",

    "LeadLineItem"

\]

These are child records that can be displayed under a parent record's detail page.

---

## Practical Examples

### Example 1: Find All Fields for Ticket Edit Form

\# After getting metadata response

for module in data\["mobile\_layout"\]:

    if module\["module\_name"\] \== "Ticket":

        edit\_fields \= module\["layoutdefs"\]\["edit"\]

        field\_defs \= {f\["name"\]: f for f in module\["fielddefs"\]}

        for field\_name in edit\_fields:

            field\_def \= field\_defs.get(field\_name, {})

            label \= field\_def.get("display\_label", field\_name)

            field\_type \= field\_def.get("type", "unknown")

            required \= field\_def.get("required", "0") \== "1"

            is\_custom \= field\_def.get("is\_custom", 0\) \== 1

            print(f"{label} ({field\_type}) \- Required: {required} \- Custom: {is\_custom}")

### Example 2: Get Dropdown Values for a Select Field

\# Get all valid status values for Ticket

status\_options \= data\["dom\_list"\]\["ticket\_status\_list"\]

valid\_statuses \= \[list(opt.values())\[0\] for opt in status\_options if list(opt.keys())\[0\]\]

print(f"Valid statuses: {valid\_statuses}")

\# Output: \['Assigned', 'Closed', 'Waiting For Customer Approval', 'Cancelled', 'Pending for parts', 'Resolved'\]

### Example 3: Check If a Field Is Required Before Creating

\# Check if equipment\_sl\_no\_c is required when status \= Closed

for dep in data\["field\_dependency"\]:

    if dep\["trigger"\] \== "status" and dep\["key"\] \== "Closed":

        print(f"Required fields when Closed: {dep\['fields\_required'\]}")

        \# Output: \['equipment\_sl\_no\_c'\]

### Example 4: Build a Dynamic Form

def build\_form(module\_name):

    """Build a form definition from metadata."""

    for module in data\["mobile\_layout"\]:

        if module\["module\_name"\] \== module\_name:

            form\_fields \= \[\]

            for field\_name in module\["layoutdefs"\]\["edit"\]:

                field\_def \= next(

                    (f for f in module\["fielddefs"\] if f\["name"\] \== field\_name),

                    None

                )

                if field\_def:

                    form\_field \= {

                        "name": field\_name,

                        "label": field\_def\["display\_label"\],

                        "type": field\_def\["type"\],

                        "required": field\_def.get("required", "0") \== "1",

                        "readonly": field\_def.get("readonly", "0") \== "1"

                    }

                    if field\_def.get("options"):

                        form\_field\["options"\] \= data\["dom\_list"\].get(field\_def\["options"\], \[\])

                    form\_fields.append(form\_field)

            return form\_fields

ticket\_form \= build\_form("Ticket")

### Example 5: Get All Custom Fields for a Module

def get\_custom\_fields(module\_name):

    """Get all custom fields for a module."""

    for module in data\["mobile\_layout"\]:

        if module\["module\_name"\] \== module\_name:

            return \[f for f in module\["fielddefs"\] if f.get("is\_custom") \== 1\]

custom\_fields \= get\_custom\_fields("Ticket")

for cf in custom\_fields:

    print(f"{cf\['name'\]} \- {cf\['display\_label'\]} ({cf\['type'\]})")

---

---

# Third Party Integration Status API

> Monitor the health of external integrations connected to your CRM — IndiaMART, JustDial, WhatsApp, Email/SMS gateways, and more.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Anatomy](#response-anatomy)  
4. [Integration Types](#integration-types)  
5. [Health Check Pattern](#health-check-pattern)

---

## Overview

### Endpoint

POST /api/v2/third-party-integration-status

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Returns the health status of all external integrations connected to the CRM. This acts like a "health dashboard" — it tells you which integrations are working, which are broken, and when they last synced data.

### When to Use

- **Admin dashboards:** Show integration health at a glance  
- **Alerting:** Detect broken integrations before they affect lead flow  
- **Monitoring:** Track sync frequency and failures  
- **Debugging:** Check if a lead source is actually connected

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

### Request Body

No body required — send an empty POST with the auth header.

### Request Example

**curl:**

curl \--location \--request POST 'https://YOUR\_DOMAIN/api/v2/third-party-integration-status' \\

  \--header 'Accept-Encoding: gzip, deflate, br' \\

  \--header 'Accept: application/json' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN' \\

  \--header 'Content-Type: application/json'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v2/third-party-integration-status"

headers \= {

    "Accept": "application/json",

    "Accept-Encoding": "gzip, deflate, br",

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, headers=headers)

data \= response.json()

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v2/third-party-integration-status', {

  method: 'POST',

  headers: {

    'Accept': 'application/json',

    'Accept-Encoding': 'gzip, deflate, br',

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${token}\`

  }

});

const data \= await response.json();

---

## Response Anatomy

### Response Example

{

    "status": 200,

    "data": {

        "indiamart": {

            "configured": true,

            "last\_data\_received": "2026-05-30 14:22:10",

            "last\_success": "2026-05-30 14:22:10",

            "last\_failure": ""

        },

        "justdial": {

            "configured": false,

            "last\_data\_received": "",

            "last\_success": "",

            "last\_failure": ""

        },

        "whatsapp": {

            "configured": true,

            "last\_data\_received": "2026-06-01 09:15:00",

            "last\_success": "2026-06-01 09:15:00",

            "last\_failure": ""

        },

        "email\_gateway": {

            "configured": true,

            "last\_data\_received": "2026-06-01 10:30:00",

            "last\_success": "2026-06-01 10:30:00",

            "last\_failure": "2026-05-28 16:45:00"

        },

        "sms\_gateway": {

            "configured": false,

            "last\_data\_received": "",

            "last\_success": "",

            "last\_failure": ""

        },

        "viasocket": {

            "configured": true,

            "last\_data\_received": "2026-06-01 11:00:00",

            "last\_success": "2026-06-01 11:00:00",

            "last\_failure": ""

        },

        "company\_website": {

            "configured": true,

            "last\_data\_received": "2026-06-01 08:00:00",

            "last\_success": "2026-06-01 08:00:00",

            "last\_failure": ""

        }

    }

}

### Response Fields Explained

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `data` | object | Contains status for each integration |
| `[integration_name].configured` | boolean | Whether the integration is set up and active |
| `[integration_name].last_data_received` | string | Timestamp (UTC) of last incoming data from this source |
| `[integration_name].last_success` | string | Timestamp (UTC) of last successful sync |
| `[integration_name].last_failure` | string | Timestamp (UTC) of last failed sync. Empty string \= no failures. |

---

## Integration Types

| Integration | Description | What It Does |
| :---- | :---- | :---- |
| `indiamart` | IndiaMART lead capture | Pulls leads from IndiaMART marketplace |
| `justdial` | JustDial lead capture | Pulls leads from JustDial directory |
| `whatsapp` | WhatsApp messaging | Send/receive WhatsApp messages |
| `email_gateway` | Email integration | Send/receive emails, email-to-ticket |
| `sms_gateway` | SMS integration | Send/receive SMS messages |
| `viasocket` | Socket-based integration | Real-time data sync via Viasocket |
| `company_website` | Website lead capture | Captures leads from company website forms |

---

## Health Check Pattern

### Basic Health Check

def check\_integration\_health(token):

    """Check if all integrations are healthy."""

    response \= requests.post(

        "https://YOUR\_DOMAIN/api/v2/third-party-integration-status",

        headers={"Authorization": f"Bearer {token}"}

    )

    data \= response.json()\["data"\]

    health\_report \= {}

    for name, status in data.items():

        health\_report\[name\] \= {

            "healthy": status\["configured"\] and status\["last\_failure"\] \== "",

            "configured": status\["configured"\],

            "last\_sync": status\["last\_success"\],

            "has\_failure": status\["last\_failure"\] \!= ""

        }

    return health\_report

### Alert on Failure

def check\_and\_alert(token):

    """Alert if any integration has recent failures."""

    from datetime import datetime, timezone, timedelta

    response \= requests.post(

        "https://YOUR\_DOMAIN/api/v2/third-party-integration-status",

        headers={"Authorization": f"Bearer {token}"}

    )

    data \= response.json()\["data"\]

    now \= datetime.now(timezone.utc)

    threshold \= now \- timedelta(hours=24)

    for name, status in data.items():

        if status\["last\_failure"\]:

            failure\_time \= datetime.strptime(

                status\["last\_failure"\], "%Y-%m-%d %H:%M:%S"

            ).replace(tzinfo=timezone.utc)

            if failure\_time \> threshold:

                send\_alert(f"Integration {name} failed at {status\['last\_failure'\]}")

### Dashboard Summary

def get\_integration\_summary(token):

    """Get a summary for admin dashboard."""

    response \= requests.post(

        "https://YOUR\_DOMAIN/api/v2/third-party-integration-status",

        headers={"Authorization": f"Bearer {token}"}

    )

    data \= response.json()\["data"\]

    total \= len(data)

    configured \= sum(1 for s in data.values() if s\["configured"\])

    healthy \= sum(

        1 for s in data.values()

        if s\["configured"\] and s\["last\_failure"\] \== ""

    )

    return {

        "total\_integrations": total,

        "configured": configured,

        "healthy": healthy,

        "needs\_attention": configured \- healthy,

        "not\_configured": total \- configured

    }

---

## | `12-integration-guides.md` | Complete integration flow examples |

# Get Relationships API

> Understand how modules are connected. This API reveals the "family tree" of your CRM — which modules link to which, and through what fields.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Anatomy](#response-anatomy)  
4. [Relationship Types](#relationship-types)  
5. [Full Relationship Reference](#full-relationship-reference)  
6. [How to Use Relationships in Practice](#how-to-use-relationships-in-practice)  
7. [Practical Examples](#practical-examples)

---

## Overview

### Endpoint

POST /api/v2/get-relationships

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Returns all relationship definitions between CRM modules. This tells you:

- Which modules are connected  
- The relationship type (One To Many, Many To Many)  
- The relationship name (used in queries)  
- Foreign key field names (used in create/update)

### When to Use

- **Building related record views:** "Show all Tickets for this Account"  
- **Creating linked records:** "Create a Ticket linked to this Contact"  
- **Navigating between modules:** "From this Lead, go to the related Account"  
- **Building reports:** "All Opportunities for Contacts in the Technology industry"

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

### Request Body

No body required — send an empty POST with the auth header.

### Request Example

**curl:**

curl \--location \--request POST 'https://YOUR\_DOMAIN/api/v2/get-relationships' \\

  \--header 'Accept-Encoding: gzip, deflate, br' \\

  \--header 'Accept: application/json' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN' \\

  \--header 'Content-Type: application/json'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v2/get-relationships"

headers \= {

    "Accept": "application/json",

    "Accept-Encoding": "gzip, deflate, br",

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, headers=headers)

data \= response.json()

relationships \= data\["data"\]

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v2/get-relationships', {

  method: 'POST',

  headers: {

    'Accept': 'application/json',

    'Accept-Encoding': 'gzip, deflate, br',

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${token}\`

  }

});

const data \= await response.json();

const relationships \= data.data;

---

## Response Anatomy

### Response Example

{

    "status": 200,

    "data": \[

        {

            "id": "00db03db-ef85-4b8b-b9c0-31a0059bb32b",

            "parent\_module": "Contact",

            "related\_module": "Lead",

            "relationship\_name": "leads",

            "reverse\_relationship\_name": "contacts",

            "relationship\_type": "One To Many",

            "parent\_display\_name": "LBL\_CONTACT\_LEAD",

            "related\_display\_name": "LBL\_SUBPNLCONTACT\_LEAD",

            "relation\_config": "contact\_lead",

            "parent\_id\_name": "contact\_id",

            "related\_id\_name": "lead\_id"

        },

        {

            "id": "11db03db-ef85-4b8b-b9c0-31a0059bb32c",

            "parent\_module": "Account",

            "related\_module": "Contact",

            "relationship\_name": "contacts",

            "reverse\_relationship\_name": "accounts",

            "relationship\_type": "One To Many",

            "parent\_display\_name": "LBL\_ACCOUNT\_CONTACT",

            "related\_display\_name": "LBL\_SUBPNLACCOUNT\_CONTACT",

            "relation\_config": "account\_contact",

            "parent\_id\_name": "account\_id",

            "related\_id\_name": "contact\_id"

        }

    \]

}

### Response Fields Explained

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `data` | array | List of all relationship definitions |
| `data[].id` | string | UUID of the relationship definition |
| `data[].parent_module` | string | The primary/parent module name |
| `data[].related_module` | string | The connected/child module name |
| `data[].relationship_name` | string | **Use this name in queries** to find related records |
| `data[].reverse_relationship_name` | string | Name for the reverse direction lookup |
| `data[].relationship_type` | string | `One To Many` or `Many To Many` |
| `data[].parent_display_name` | string | Internal label for the parent side |
| `data[].related_display_name` | string | Internal label for the related side |
| `data[].relation_config` | string | Internal configuration key |
| `data[].parent_id_name` | string | **Foreign key field** in the parent table |
| `data[].related_id_name` | string | **Foreign key field** in the related table |

---

## Relationship Types

### One To Many

One parent record can be linked to many related records.

**Example:** One Contact → Many Leads

- A contact "John Doe" can have 5 different leads  
- Each lead belongs to only one contact

Contact (1) ──────\< Lead (many)

         contact\_id

### Many To Many

Multiple records on both sides can be linked.

**Example:** Many Users ↔ Many Tickets (team assignment)

- A user can be assigned to many tickets  
- A ticket can have multiple users assigned

User (many) \>────\< Ticket (many)

         via pivot table

---

## Full Relationship Reference

### Common Relationships

| Parent Module | Related Module | Relationship Name | Type | Foreign Keys |
| :---- | :---- | :---- | :---- | :---- |
| Account | Contact | contacts | One To Many | account\_id → contact\_id |
| Account | Lead | leads | One To Many | account\_id → lead\_id |
| Account | Opportunity | opportunities | One To Many | account\_id → opportunity\_id |
| Account | Ticket | tickets | One To Many | account\_id → ticket\_id |
| Account | Quotation | quotations | One To Many | account\_id → quotation\_id |
| Contact | Lead | leads | One To Many | contact\_id → lead\_id |
| Contact | Opportunity | opportunities | One To Many | contact\_id → opportunity\_id |
| Contact | Ticket | tickets | One To Many | contact\_id → ticket\_id |
| Lead | Opportunity | opportunities | One To Many | lead\_id → opportunity\_id |
| Opportunity | Quotation | quotations | One To Many | opportunity\_id → quotation\_id |
| Ticket | Task | tasks | One To Many | ticket\_id → parent\_id |
| User | Ticket | tickets | One To Many | assigned\_user\_id → user\_id |
| User | Lead | leads | One To Many | assigned\_user\_id → lead\_id |
| Product | QuotationLineItem | quotation\_line\_items | One To Many | product\_id → product\_id |

---

## How to Use Relationships in Practice

### Finding Related Records

If you know the parent module and related module, use the `related_id_name` as the query filter:

**Find all Leads for a specific Contact:**

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "leads.contact\_id \= 'contact-uuid-here'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "email\_primary", "phone\_primary"\]

        }

    }

}

**Find all Tickets for a specific Account:**

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.account\_id \= 'account-uuid-here'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "priority"\]

        }

    }

}

**Find all Opportunities for a Contact:**

{

    "rest\_data": {

        "module\_name": "Opportunity",

        "max\_result": 50,

        "sort": "amount",

        "order\_by": "DESC",

        "query": "opportunities.contact\_id \= 'contact-uuid-here'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "amount", "sales\_stage", "expected\_closed\_date"\]

        }

    }

}

### Creating Linked Records

When creating a new record, use `related_modules` to link it to an existing record:

**Create a Ticket linked to an Account:**

{

    "rest\_data": {

        "module\_name": "Ticket",

        "name\_value\_list": {

            "name": "Login Issue",

            "status": "New",

            "priority": "High",

            "related\_modules": \[

                {

                    "account\_id": {

                        "id": "account-uuid-here",

                        "module\_name": "Account",

                        "table\_name": "account\_ticket",

                        "current\_module": "Ticket"

                    }

                }

            \]

        }

    }

}

**Create a Lead linked to a Contact:**

{

    "rest\_data": {

        "module\_name": "Lead",

        "name\_value\_list": {

            "name": "New Lead from Contact",

            "status": "New",

            "related\_modules": \[

                {

                    "contact\_id": {

                        "id": "contact-uuid-here",

                        "module\_name": "Contact",

                        "table\_name": "contact\_lead",

                        "current\_module": "Lead"

                    }

                }

            \]

        }

    }

}

---

## Practical Examples

### Example 1: Build a "Related Records" Panel

def get\_related\_records(token, parent\_module, parent\_id, related\_module):

    """Fetch related records for a parent record."""

    \# First, find the relationship

    rels \= requests.post(

        "https://YOUR\_DOMAIN/api/v2/get-relationships",

        headers={"Authorization": f"Bearer {token}"}

    ).json()\["data"\]

    \# Find the relationship between parent and related module

    relationship \= next(

        (r for r in rels

         if r\["parent\_module"\] \== parent\_module

         and r\["related\_module"\] \== related\_module),

        None

    )

    if not relationship:

        return \[\]

    \# Query related records using the foreign key

    query \= f"{related\_module.lower()}s.{relationship\['related\_id\_name'\]} \= '{parent\_id}'"

    \# Note: Adjust table name pluralization based on module

    response \= requests.post(

        "https://YOUR\_DOMAIN/api/v2/get-listview-data",

        json={

            "rest\_data": {

                "module\_name": related\_module,

                "max\_result": 50,

                "query": query,

                "name\_value\_list": {

                    "select\_fields": \["id", "name", "status"\]

                }

            }

        },

        headers={"Authorization": f"Bearer {token}"}

    )

    return response.json().get("data", \[\])

### Example 2: Map All Module Connections

def build\_module\_graph(token):

    """Build a graph of all module relationships."""

    rels \= requests.post(

        "https://YOUR\_DOMAIN/api/v2/get-relationships",

        headers={"Authorization": f"Bearer {token}"}

    ).json()\["data"\]

    graph \= {}

    for rel in rels:

        parent \= rel\["parent\_module"\]

        related \= rel\["related\_module"\]

        if parent not in graph:

            graph\[parent\] \= \[\]

        graph\[parent\].append({

            "module": related,

            "relationship\_name": rel\["relationship\_name"\],

            "foreign\_key": rel\["related\_id\_name"\]

        })

    return graph

\# Example output:

\# {

\#     "Account": \[

\#         {"module": "Contact", "relationship\_name": "contacts", "foreign\_key": "contact\_id"},

\#         {"module": "Ticket", "relationship\_name": "tickets", "foreign\_key": "ticket\_id"}

\#     \],

\#     "Contact": \[

\#         {"module": "Lead", "relationship\_name": "leads", "foreign\_key": "lead\_id"},

\#         {"module": "Opportunity", "relationship\_name": "opportunities", "foreign\_key": "opportunity\_id"}

\#     \]

\# }

### Example 3: Navigate From Record to Related

def navigate\_to\_related(token, source\_module, source\_id, target\_module):

    """Navigate from a source record to its related records."""

    rels \= requests.post(

        "https://YOUR\_DOMAIN/api/v2/get-relationships",

        headers={"Authorization": f"Bearer {token}"}

    ).json()\["data"\]

    \# Find relationship

    rel \= next(

        (r for r in rels

         if r\["parent\_module"\] \== source\_module

         and r\["related\_module"\] \== target\_module),

        None

    )

    if not rel:

        return {"error": f"No relationship between {source\_module} and {target\_module}"}

    \# Get source record to find the foreign key value

    source\_detail \= requests.post(

        "https://YOUR\_DOMAIN/api/v1/getentry-detail",

        json={

            "rest\_data": {

                "action": "show",

                "module\_name": source\_module,

                "id": source\_id,

                "select\_fields": \[rel\["parent\_id\_name"\]\],

                "select\_relate\_fields": \[\]

            }

        },

        headers={"Authorization": f"Bearer {token}"}

    ).json()

    foreign\_key\_value \= source\_detail\["entry\_list"\]\["name\_value\_list"\]\[rel\["parent\_id\_name"\]\]\["value"\]

    if not foreign\_key\_value:

        return {"data": \[\], "message": "No related record linked"}

    \# Get related record detail

    related\_detail \= requests.post(

        "https://YOUR\_DOMAIN/api/v1/getentry-detail",

        json={

            "rest\_data": {

                "action": "show",

                "module\_name": target\_module,

                "id": foreign\_key\_value,

                "select\_fields": \["id", "name", "status"\],

                "select\_relate\_fields": \[\]

            }

        },

        headers={"Authorization": f"Bearer {token}"}

    ).json()

    return related\_detail

---

---

# Create Record API

> Add new records to any CRM module — Leads, Contacts, Tickets, Opportunities, and more.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Anatomy](#response-anatomy)  
4. [Creating Linked Records](#creating-linked-records)  
5. [Examples by Module](#examples-by-module)  
6. [Common Errors](#common-errors)

---

## Overview

### Endpoint

POST /api/v1/setentry-create

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Creates a brand-new record in any CRM module. Returns the UUID of the new entry.

### When to Use

- **Web form submissions:** Capture leads from a website form  
- **Mobile app:** Create tickets from a field technician app  
- **Integration sync:** Push data from external systems into CRM  
- **Automation:** Auto-create records based on triggers

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

### Request Body

| Parameter | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| `rest_data` | object | Yes | Wrapper object for all parameters |
| `rest_data.module_name` | string | Yes | Module to create record in (e.g., "Ticket", "Lead", "Contact") |
| `rest_data.name_value_list` | object | Yes | Field name-value pairs for the new record |
| `rest_data.name_value_list.name` | string | Yes\* | Record title (\*required for most modules) |
| `rest_data.name_value_list.related_modules` | array | No | Links to related records |
| `rest_data.name_value_list.assigned_user_id` | string | No | UUID or numeric ID of user to assign |
| `rest_data.name_value_list.teamsSet` | string | No | Team ID for assignment |
| `rest_data.name_value_list.status` | string | No | Initial status (dropdown value from dom\_list) |
| `rest_data.name_value_list.priority` | string | No | Priority level (dropdown value) |
| `rest_data.name_value_list.*_c` | string | No | Any custom field (ends with `_c`) |

### Request Example — Basic

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v1/setentry-create' \\

  \--header 'Content-Type: application/json' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN' \\

  \--data '{

    "rest\_data": {

      "module\_name": "Lead",

      "name\_value\_list": {

        "name": "John Doe",

        "status": "New",

        "phone\_primary": "9825012345",

        "email\_primary": "john@example.com"

      }

    }

  }'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v1/setentry-create"

payload \= {

    "rest\_data": {

        "module\_name": "Lead",

        "name\_value\_list": {

            "name": "John Doe",

            "status": "New",

            "phone\_primary": "9825012345",

            "email\_primary": "john@example.com"

        }

    }

}

headers \= {

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, json=payload, headers=headers)

data \= response.json()

new\_record\_id \= data\["id"\]

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v1/setentry-create', {

  method: 'POST',

  headers: {

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${token}\`

  },

  body: JSON.stringify({

    rest\_data: {

      module\_name: 'Lead',

      name\_value\_list: {

        name: 'John Doe',

        status: 'New',

        phone\_primary: '9825012345',

        email\_primary: 'john@example.com'

      }

    }

  })

});

const data \= await response.json();

const newRecordId \= data.id;

### Request Example — With Related Modules

**Create a Ticket linked to an Account:**

{

    "rest\_data": {

        "module\_name": "Ticket",

        "name\_value\_list": {

            "name": "Login Issue",

            "status": "New",

            "priority": "High",

            "related\_modules": \[

                {

                    "account\_id": {

                        "id": "a80e3f08-aafa-4526-871d-1996ea09bfc2",

                        "module\_name": "Account",

                        "table\_name": "account\_ticket",

                        "current\_module": "Ticket"

                    }

                }

            \]

        }

    }

}

### Request Example — With Custom Fields

**Create a Ticket with custom fields:**

{

    "rest\_data": {

        "module\_name": "Ticket",

        "name\_value\_list": {

            "name": "PM Visit Scheduled",

            "status": "New",

            "priority": "Normal",

            "ticket\_type": "pm\_call",

            "equipment\_sl\_no\_c": "EQ-12345",

            "pm\_type\_c": "Quarterly",

            "business\_impact\_level\_c": "Medium",

            "assigned\_user\_id": "user-uuid-here",

            "teamsSet": "1"

        }

    }

}

---

## Response Anatomy

### Response Example

{

    "status": 200,

    "id": "c41fb7f0-1564-4f70-81c5-90efaa4d7bae",

    "entry\_list": {

        "name": "John Doe",

        "status": "New",

        "priority": "High",

        "due\_date": "",

        "problem\_observed": "",

        "ticket\_source": "",

        "ticket\_type": "",

        "assigned\_user\_id": "2",

        "phone\_json": "\[\]",

        "email\_json": "\[\]",

        "id": "c41fb7f0-1564-4f70-81c5-90efaa4d7bae",

        "how\_old\_days": "",

        "how\_old": "",

        "untouched\_since\_days": "",

        "untouched\_since": "",

        "updated\_by": "1",

        "updated\_at": "2026-08-03 17:48:32",

        "created\_by": "1",

        "team\_id": "1",

        "team\_set\_id": "459c8301-8cff-404b-81c6-e96605feecab",

        "created\_at": "2026-08-03 17:48:35"

    }

}

### Response Fields Explained

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `id` | string | **UUID of the newly created record.** Save this for future updates/detail calls. |
| `entry_list` | object | All fields of the created record |
| `entry_list.id` | string | Same UUID as top-level `id` |
| `entry_list.name` | string | Record title |
| `entry_list.status` | string | Current status value |
| `entry_list.assigned_user_id` | string | User ID the record is assigned to |
| `entry_list.created_by` | string | User ID of the creator |
| `entry_list.updated_by` | string | User ID of last updater |
| `entry_list.team_id` | string | Team assignment |
| `entry_list.created_at` | string | Creation timestamp (UTC) |
| `entry_list.updated_at` | string | Last update timestamp (UTC) |
| `entry_list.how_old_days` | string | Auto-calculated age in days |
| `entry_list.how_old` | string | Human-readable age (e.g., "3 Days, 5 Hours") |
| `entry_list.untouched_since_days` | string | Days since last update |
| `entry_list.untouched_since` | string | Human-readable untouched duration |
| `entry_list.phone_json` | string | Phone numbers as JSON array |
| `entry_list.email_json` | string | Email addresses as JSON array |

---

## Creating Linked Records

### linked\_modules Structure

| Field | Type | Description |
| :---- | :---- | :---- |
| `[foreign_key]` | object | The foreign key field name as the key |
| `[foreign_key].id` | string | UUID of the related record |
| `[foreign_key].module_name` | string | Module name of the related record |
| `[foreign_key].table_name` | string | Pivot/junction table name |
| `[foreign_key].current_module` | string | The module you're creating in |

### Common Linking Examples

**Link Ticket to Account:**

"related\_modules": \[

    {

        "account\_id": {

            "id": "account-uuid",

            "module\_name": "Account",

            "table\_name": "account\_ticket",

            "current\_module": "Ticket"

        }

    }

\]

**Link Ticket to Contact:**

"related\_modules": \[

    {

        "contact\_id": {

            "id": "contact-uuid",

            "module\_name": "Contact",

            "table\_name": "contact\_ticket",

            "current\_module": "Ticket"

        }

    }

\]

**Link Lead to Account:**

"related\_modules": \[

    {

        "account\_id": {

            "id": "account-uuid",

            "module\_name": "Account",

            "table\_name": "account\_lead",

            "current\_module": "Lead"

        }

    }

\]

**Link Opportunity to Contact:**

"related\_modules": \[

    {

        "contact\_id": {

            "id": "contact-uuid",

            "module\_name": "Contact",

            "table\_name": "contact\_opportunity",

            "current\_module": "Opportunity"

        }

    }

\]

---

## Examples by Module

### Create a Lead

{

    "rest\_data": {

        "module\_name": "Lead",

        "name\_value\_list": {

            "name": "Acme Corporation",

            "status": "New",

            "phone\_primary": "9825012345",

            "email\_primary": "contact@acme.com",

            "assigned\_user\_id": "sales-user-uuid"

        }

    }

}

### Create a Contact

{

    "rest\_data": {

        "module\_name": "Contact",

        "name\_value\_list": {

            "first\_name": "Rajesh",

            "last\_name": "Kumar",

            "email\_primary": "rajesh@example.com",

            "phone\_primary": "9876543210",

            "designation": "Manager",

            "department": "Sales"

        }

    }

}

### Create an Account

{

    "rest\_data": {

        "module\_name": "Account",

        "name\_value\_list": {

            "name": "Tech Solutions Pvt Ltd",

            "account\_status": "Active",

            "industry": "Technology",

            "billing\_address\_city": "Mumbai",

            "billing\_address\_state": "Maharashtra",

            "billing\_address\_country": "India"

        }

    }

}

### Create a Ticket

{

    "rest\_data": {

        "module\_name": "Ticket",

        "name\_value\_list": {

            "name": "Printer Not Working",

            "status": "New",

            "priority": "High",

            "ticket\_type": "Break Fix",

            "problem\_observed": "Printer showing paper jam error",

            "assigned\_user\_id": "technician-uuid",

            "related\_modules": \[

                {

                    "account\_id": {

                        "id": "account-uuid",

                        "module\_name": "Account",

                        "table\_name": "account\_ticket",

                        "current\_module": "Ticket"

                    }

                }

            \]

        }

    }

}

### Create an Opportunity

{

    "rest\_data": {

        "module\_name": "Opportunity",

        "name\_value\_list": {

            "name": "Enterprise License Deal",

            "amount": "500000",

            "sales\_stage": "Prospecting",

            "probability": "30",

            "expected\_closed\_date": "2026-12-31",

            "related\_modules": \[

                {

                    "account\_id": {

                        "id": "account-uuid",

                        "module\_name": "Account",

                        "table\_name": "account\_opportunity",

                        "current\_module": "Opportunity"

                    }

                },

                {

                    "contact\_id": {

                        "id": "contact-uuid",

                        "module\_name": "Contact",

                        "table\_name": "contact\_opportunity",

                        "current\_module": "Opportunity"

                    }

                }

            \]

        }

    }

}

### Create a Quotation

{

    "rest\_data": {

        "module\_name": "Quotation",

        "name\_value\_list": {

            "name": "Q-2026-001",

            "status": "Draft",

            "valid\_until": "2026-09-30",

            "related\_modules": \[

                {

                    "account\_id": {

                        "id": "account-uuid",

                        "module\_name": "Account",

                        "table\_name": "account\_quotation",

                        "current\_module": "Quotation"

                    }

                }

            \]

        }

    }

}

### Create a Task/Activity

{

    "rest\_data": {

        "module\_name": "Task",

        "name\_value\_list": {

            "name": "Follow up with client",

            "status": "Not Started",

            "priority": "High",

            "date\_start": "2026-08-07 10:00:00",

            "date\_due": "2026-08-07 12:00:00",

            "assigned\_user\_id": "user-uuid"

        }

    }

}

---

## Common Errors

### Missing Required Field

{

    "status": 400,

    "message": "Validation failed",

    "errors": {

        "name": \["The name field is required."\]

    }

}

### Invalid Module Name

{

    "status": 400,

    "message": "Invalid module name"

}

### Invalid Related Module UUID

{

    "status": 400,

    "message": "Related record not found"

}

### Unauthorized

{

    "status": 401,

    "message": "Unauthorized access"

}

---

## Tips

1. **Get field names from Metadata API** — call `POST /api/v2/mobile-layout` first  
2. **Use `module_name`** not `module_label` — "Ticket" not "Case"  
3. **Check `fielddefs` for required fields** — look for `"required": "1"`  
4. **Use dom\_list for dropdown values** — don't guess, look up valid values  
5. **Custom fields end with `_c`** — e.g., `equipment_sl_no_c`  
6. **Save the returned UUID** — you'll need it for updates and detail calls

---

---

# Update Record API

> Modify existing records in any CRM module. You must provide the record UUID and the fields to change.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Anatomy](#response-anatomy)  
4. [Update Examples by Module](#update-examples-by-module)  
5. [Common Errors](#common-errors)

---

## Overview

### Endpoint

POST /api/v1/setentry-update

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Modifies an existing record in any CRM module. You must provide the record UUID and only the fields you want to change.

### When to Use

- **Status changes:** Move a ticket from "New" to "In Process"  
- **Assignment:** Assign a lead to a sales rep  
- **Field updates:** Update resolution notes, priority, or custom fields  
- **Workflow automation:** Auto-update records based on triggers

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

### Request Body

| Parameter | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| `rest_data` | object | Yes | Wrapper object for all parameters |
| `rest_data.module_name` | string | Yes | Module name (e.g., "Ticket", "Lead") |
| `rest_data.id` | string | Yes | **UUID of the record to update** |
| `rest_data.name_value_list` | object | Yes | Field name-value pairs to update |
| `rest_data.maping_records_upadate` | boolean | No | Usually `false` |
| `rest_data.mapping_parent_fields` | array | No | Usually `[]` |

### Request Example — Basic Update

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v1/setentry-update' \\

  \--header 'Content-Type: application/json' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN' \\

  \--data '{

    "rest\_data": {

      "module\_name": "Ticket",

      "id": "c41fb7f0-1564-4f70-81c5-90efaa4d7bae",

      "maping\_records\_upadate": false,

      "mapping\_parent\_fields": \[\],

      "name\_value\_list": {

        "status": "In Process",

        "priority": "High"

      }

    }

  }'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v1/setentry-update"

payload \= {

    "rest\_data": {

        "module\_name": "Ticket",

        "id": "c41fb7f0-1564-4f70-81c5-90efaa4d7bae",

        "maping\_records\_upadate": False,

        "mapping\_parent\_fields": \[\],

        "name\_value\_list": {

            "status": "In Process",

            "priority": "High"

        }

    }

}

headers \= {

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, json=payload, headers=headers)

data \= response.json()

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v1/setentry-update', {

  method: 'POST',

  headers: {

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${token}\`

  },

  body: JSON.stringify({

    rest\_data: {

      module\_name: 'Ticket',

      id: 'c41fb7f0-1564-4f70-81c5-90efaa4d7bae',

      maping\_records\_upadate: false,

      mapping\_parent\_fields: \[\],

      name\_value\_list: {

        status: 'In Process',

        priority: 'High'

      }

    }

  })

});

const data \= await response.json();

### Request Example — Update with Custom Fields

{

    "rest\_data": {

        "module\_name": "Ticket",

        "id": "ticket-uuid-here",

        "maping\_records\_upadate": false,

        "mapping\_parent\_fields": \[\],

        "name\_value\_list": {

            "status": "Closed",

            "resolution": "Issue resolved by replacing toner cartridge",

            "equipment\_sl\_no\_c": "EQ-12345",

            "pm\_type\_c": "Quarterly",

            "closed\_date": "2026-08-06"

        }

    }

}

### Request Example — Reassign User

{

    "rest\_data": {

        "module\_name": "Lead",

        "id": "lead-uuid-here",

        "maping\_records\_upadate": false,

        "mapping\_parent\_fields": \[\],

        "name\_value\_list": {

            "assigned\_user\_id": "new-user-uuid",

            "status": "Assigned"

        }

    }

}

---

## Response Anatomy

### Response Example

{

    "status": 200,

    "id": "c41fb7f0-1564-4f70-81c5-90efaa4d7bae",

    "entry\_list": {

        "id": "c41fb7f0-1564-4f70-81c5-90efaa4d7bae",

        "name": "Login Issue",

        "description": "",

        "assigned\_user\_id": "2",

        "team\_id": "1",

        "team\_set\_id": "459c8301-8cff-404b-81c6-e96605feecab",

        "created\_by": "1",

        "updated\_by": "1",

        "email\_primary": "",

        "email\_json": "\[\]",

        "phone\_primary": "",

        "phone\_json": "\[\]",

        "ticket\_number": "6",

        "status": "In Process",

        "priority": "High",

        "ticket\_type": "",

        "ticket\_source": "",

        "support\_mode": "",

        "closed\_date": "",

        "problem\_observed": "",

        "root\_cause": "",

        "resolution": "",

        "due\_date": "",

        "feedback\_response": "",

        "feedback\_suggestion": "",

        "warranty\_end\_date": "",

        "customer\_type": "",

        "contract\_end\_date": "",

        "ticket\_charges": "",

        "payment\_status": "",

        "total\_activity": "0",

        "total\_duration": "",

        "employee\_cost": "",

        "spare\_cost": "",

        "other\_cost": "",

        "total\_cost": "",

        "first\_response\_done": "0",

        "first\_response\_date": "",

        "response\_ip": "",

        "response\_country": "",

        "area": "",

        "address\_type": "",

        "street": "",

        "city": "",

        "state": "",

        "country": "",

        "postal\_code": "",

        "how\_old\_days": "0",

        "untouched\_since\_days": "0",

        "geofence\_radius": "",

        "geofence\_latitude": "",

        "geofence\_longitude": "",

        "contract\_automation": "",

        "how\_old": "0 Days, 0 Hours, 2 Minutes",

        "untouched\_since": "0 Days, 0 Hours, 2 Minutes",

        "inbound\_mailfolder": "",

        "inbound\_mailbox": "",

        "created\_at": "2026-08-03 17:48:35",

        "updated\_at": "2026-08-03 17:50:46",

        "deleted\_at": "",

        "auto\_updated\_at": "",

        "auto\_updated\_by": "",

        "latest\_comment": "",

        "pms\_from\_product": "",

        "phone\_verification\_status": "not verified",

        "latitude": "",

        "longitude": "",

        "id\_c": "c41fb7f0-1564-4f70-81c5-90efaa4d7bae",

        "business\_impact\_level\_c": "",

        "urgency\_c": "",

        "risk\_level\_c": "",

        "users\_impact\_c": "",

        "regulatory\_requirement\_c": "",

        "total\_score\_c": "",

        "business\_score\_c": "",

        "urgency\_score\_c": "",

        "risk\_level\_score\_c": "",

        "requlatory\_score\_c": ""

    }

}

### Response Fields Explained

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `id` | string | UUID of the updated record |
| `entry_list` | object | Complete record after update (all fields) |
| `entry_list.updated_at` | string | New update timestamp |
| `entry_list.updated_by` | string | User who made the update |
| `entry_list.how_old` | string | Age since creation |
| `entry_list.untouched_since` | string | Time since last modification |

### Key Difference from Create Response

- **Create** returns only the fields you set \+ system fields  
- **Update** returns the COMPLETE record with ALL fields (including empty ones)

---

## Update Examples by Module

### Update Lead Status

{

    "rest\_data": {

        "module\_name": "Lead",

        "id": "lead-uuid",

        "name\_value\_list": {

            "status": "Converted"

        }

    }

}

### Update Opportunity Amount and Stage

{

    "rest\_data": {

        "module\_name": "Opportunity",

        "id": "opportunity-uuid",

        "name\_value\_list": {

            "amount": "750000",

            "sales\_stage": "Negotiation",

            "probability": "70"

        }

    }

}

### Update Contact Information

{

    "rest\_data": {

        "module\_name": "Contact",

        "id": "contact-uuid",

        "name\_value\_list": {

            "first\_name": "Rajesh",

            "last\_name": "Kumar Updated",

            "designation": "Senior Manager",

            "department": "Operations"

        }

    }

}

### Update Account Details

{

    "rest\_data": {

        "module\_name": "Account",

        "id": "account-uuid",

        "name\_value\_list": {

            "account\_status": "Active",

            "industry": "Manufacturing",

            "rating": "Hot"

        }

    }

}

### Close a Ticket

{

    "rest\_data": {

        "module\_name": "Ticket",

        "id": "ticket-uuid",

        "name\_value\_list": {

            "status": "Closed",

            "resolution": "Replaced faulty hardware component",

            "closed\_date": "2026-08-06",

            "ticket\_charges": "5000",

            "payment\_status": "Paid"

        }

    }

}

### Update Task Completion

{

    "rest\_data": {

        "module\_name": "Task",

        "id": "task-uuid",

        "name\_value\_list": {

            "status": "Completed",

            "description": "Called client, confirmed requirements"

        }

    }

}

---

## Common Errors

### Record Not Found

{

    "status": 400,

    "message": "Record not found"

}

### Invalid UUID Format

{

    "status": 400,

    "message": "Invalid ID format"

}

### Read-Only Field Attempt

{

    "status": 400,

    "message": "Field is read-only"

}

### Unauthorized

{

    "status": 401,

    "message": "Unauthorized access"

}

---

## Tips

1. **Only send fields you want to change** — omitting a field leaves it unchanged  
2. **Get the UUID first** — use List View or Detail API to find the record  
3. **Check fielddefs** — some fields are `readonly: "1"` and cannot be updated  
4. **Use dom\_list values** — dropdown fields must use valid option values  
5. **Custom fields use `_c` suffix** — e.g., `equipment_sl_no_c`

---

## | `10-audit.md` | Tracking changes made by updates |

\# Record Detail API

> Fetch the complete details of a single record by UUID. Specify exactly which fields to return.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Anatomy](#response-anatomy)  
4. [Response Structure Deep-Dive](#response-structure-deep-dive)  
5. [Examples by Module](#examples-by-module)  
6. [Common Errors](#common-errors)

---

## Overview

### Endpoint

POST /api/v1/getentry-detail

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Retrieves the full details of a single record by UUID. You specify which fields to retrieve using `select_fields`.

### When to Use

- **Detail page:** Load all fields for a record's detail view  
- **Edit form:** Pre-populate an edit form with current values  
- **Verification:** Confirm a record exists and check its current state  
- **Related data:** Fetch phone/email JSON arrays and SLA details

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

### Request Body

| Parameter | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| `rest_data` | object | Yes | Wrapper object for all parameters |
| `rest_data.action` | string | Yes | Must be `"show"` |
| `rest_data.module_name` | string | Yes | Module name (e.g., "Ticket", "Lead") |
| `rest_data.id` | string | Yes | **UUID of the record to fetch** |
| `rest_data.select_fields` | array | Yes | **Array of field names to return** |
| `rest_data.select_relate_fields` | array | No | Related record fields to include |

### Request Example — Basic

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v1/getentry-detail' \\

  \--header 'Content-Type: application/json' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN' \\

  \--data '{

    "rest\_data": {

      "action": "show",

      "module\_name": "Ticket",

      "id": "84046c05-c37a-40df-98f4-ca1fad373f68",

      "select\_fields": \[

        "id", "ticket\_number", "name", "status", "priority",

        "assigned\_user\_id", "created\_at", "updated\_at"

      \],

      "select\_relate\_fields": \[\]

    }

  }'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v1/getentry-detail"

payload \= {

    "rest\_data": {

        "action": "show",

        "module\_name": "Ticket",

        "id": "84046c05-c37a-40df-98f4-ca1fad373f68",

        "select\_fields": \[

            "id", "ticket\_number", "name", "status", "priority",

            "assigned\_user\_id", "created\_at", "updated\_at"

        \],

        "select\_relate\_fields": \[\]

    }

}

headers \= {

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, json=payload, headers=headers)

data \= response.json()

\# Access field values

ticket\_name \= data\["entry\_list"\]\["name\_value\_list"\]\["name"\]\["value"\]

ticket\_status \= data\["entry\_list"\]\["name\_value\_list"\]\["status"\]\["value"\]

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v1/getentry-detail', {

  method: 'POST',

  headers: {

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${token}\`

  },

  body: JSON.stringify({

    rest\_data: {

      action: 'show',

      module\_name: 'Ticket',

      id: '84046c05-c37a-40df-98f4-ca1fad373f68',

      select\_fields: \[

        'id', 'ticket\_number', 'name', 'status', 'priority',

        'assigned\_user\_id', 'created\_at', 'updated\_at'

      \],

      select\_relate\_fields: \[\]

    }

  })

});

const data \= await response.json();

const ticketName \= data.entry\_list.name\_value\_list.name.value;

### Request Example — Full Detail with Phone/Email

{

    "rest\_data": {

        "action": "show",

        "module\_name": "Ticket",

        "id": "84046c05-c37a-40df-98f4-ca1fad373f68",

        "select\_fields": \[

            "id", "ticket\_number", "name", "created\_at",

            "status", "support\_mode", "assigned\_user\_id",

            "product\_id", "priority", "address",

            "problem\_observed", "root\_cause",

            "phone", "email", "resolution",

            "updated\_at", "latest\_comment", "created\_by",

            "eta\_id", "eta\_end\_time", "eta\_status",

            "designation", "department",

            "first\_name", "last\_name",

            "phone\_json", "email\_json"

        \],

        "select\_relate\_fields": \[\]

    }

}

### Request Example — Custom Fields

{

    "rest\_data": {

        "action": "show",

        "module\_name": "Ticket",

        "id": "ticket-uuid",

        "select\_fields": \[

            "id", "name", "status",

            "equipment\_sl\_no\_c", "pm\_type\_c",

            "business\_impact\_level\_c", "risk\_level\_c"

        \],

        "select\_relate\_fields": \[\]

    }

}

---

## Response Anatomy

### Response Example

{

    "status": 200,

    "entry\_list": {

        "id": "84046c05-c37a-40df-98f4-ca1fad373f68",

        "module\_name": "Ticket",

        "name\_value\_list": {

            "id": { "name": "id", "value": "84046c05-c37a-40df-98f4-ca1fad373f68" },

            "isfavorite": { "name": "isfavorite", "value": "false" },

            "ticket\_number": { "name": "ticket\_number", "value": "11613" },

            "name": { "name": "name", "value": "Tips for getting started" },

            "created\_at": { "name": "created\_at", "value": "2025-07-18 10:07:15" },

            "resolution\_end\_date\_time": { "name": "resolution\_end\_date\_time", "value": "" },

            "status": { "name": "status", "value": "New" },

            "assigned\_user\_id": { "name": "assigned\_user\_id", "value": "6bcf001b-d8fe-466b-ae67-ca05a6f2131a" },

            "assigned\_user\_id\_name": { "name": "assigned\_user\_id\_name", "value": "" },

            "product\_id": { "name": "product\_id", "value": "" },

            "product\_id\_name": { "name": "product\_id\_name", "value": "" },

            "address": { "name": "address", "value": "" },

            "problem\_observed": { "name": "problem\_observed", "value": "" },

            "root\_cause": { "name": "root\_cause", "value": "" },

            "phone": { "name": "phone", "value": "" },

            "email": { "name": "email", "value": "" },

            "resolution": { "name": "resolution", "value": "" },

            "latest\_comment": { "name": "latest\_comment", "value": "" },

            "created\_by": { "name": "created\_by", "value": "2" },

            "created\_by\_name": { "name": "created\_by\_name", "value": "Automation Test" },

            "eta\_id": { "name": "eta\_id", "value": "" },

            "eta\_end\_time": { "name": "eta\_end\_time", "value": "" },

            "eta\_status": { "name": "eta\_status", "value": "" },

            "designation": { "name": "designation", "value": "" },

            "department": { "name": "department", "value": "" },

            "first\_name": { "name": "first\_name", "value": "" },

            "last\_name": { "name": "last\_name", "value": "" },

            "phone\_json": { "name": "phone\_json", "value": "" },

            "email\_json": {

                "name": "email\_json",

                "value": "\[{\\"id\\": \\"519e6b69-8460-441f-88e5-36cffb74e7f5\\", \\"status\\": \\"invalid\\", \\"primary\\": true, \\"email\_address\\": \\"updates@mail.quillbot.com\\"}\]"

            }

        },

        "relationship\_list": \[\],

        "multi\_fields": {

            "hiddenEmail": \[

                {

                    "id": "519e6b69-8460-441f-88e5-36cffb74e7f5",

                    "email\_address": "updates@mail.quillbot.com",

                    "status": "invalid",

                    "suppression": "",

                    "verified\_at": "2025-12-01 12:27:25",

                    "relation\_id": "ee1d4618-3cb6-4137-89b5-cafe2422253f",

                    "primary": "1",

                    "reply\_to": "0",

                    "module\_id": "84046c05-c37a-40df-98f4-ca1fad373f68",

                    "module\_name": "Ticket"

                }

            \],

            "hiddenPhone": \[\],

            "hiddenAddress": \[\]

        },

        "lock\_record": {

            "exists": false,

            "restriction\_id": \[\],

            "actions": \[\]

        },

        "sla\_details": \[

            {

                "FRT": {

                    "label": "EXPIRED",

                    "end\_date": "2026-08-03 11:38:46",

                    "duration": 0,

                    "display": true

                },

                "RIT": {

                    "label": "EXPIRED",

                    "end\_date": "2026-08-03 11:38:46",

                    "duration": 0,

                    "display": true

                },

                "ESC": {

                    "label": "EXPIRED",

                    "end\_date": "2026-08-03 11:38:46",

                    "duration": 0,

                    "display": false

                },

                "Business\_Hour": \[\],

                "sla\_status": true

            }

        \]

    }

}

---

## Response Structure Deep-Dive

### Top-Level Fields

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `entry_list` | object | Complete record data |
| `entry_list.id` | string | UUID of the record |
| `entry_list.module_name` | string | Module this record belongs to |

### name\_value\_list — Field Values

Each field is returned as a key-value pair:

{

    "field\_name": {

        "name": "field\_name",

        "value": "field\_value"

    }

}

**How to extract values:**

\# Get value of a field

status \= data\["entry\_list"\]\["name\_value\_list"\]\["status"\]\["value"\]

\# Returns: "New"

\# Get value of a custom field

equipment \= data\["entry\_list"\]\["name\_value\_list"\]\["equipment\_sl\_no\_c"\]\["value"\]

\# Returns: "EQ-12345"

### multi\_fields — Phone, Email, Address

Multi-value fields are returned separately:

"multi\_fields": {

    "hiddenEmail": \[

        {

            "id": "email-uuid",

            "email\_address": "user@example.com",

            "status": "valid",

            "primary": "1",

            "module\_id": "record-uuid",

            "module\_name": "Ticket"

        }

    \],

    "hiddenPhone": \[

        {

            "id": "phone-uuid",

            "phone\_number": "+919879815299",

            "primary": "1"

        }

    \],

    "hiddenAddress": \[

        {

            "id": "address-uuid",

            "street": "123 Main St",

            "city": "Mumbai",

            "state": "Maharashtra",

            "country": "India",

            "postal\_code": "400001"

        }

    \]

}

### lock\_record — Record Locking

"lock\_record": {

    "exists": false,           // Is record locked by another user?

    "restriction\_id": \[\],      // Lock restriction IDs

    "actions": \[\]              // Allowed actions while locked

}

If `exists: true`, the record is being edited by another user. Your app should show a read-only view or warn the user.

### sla\_details — SLA Tracking (Tickets only)

"sla\_details": \[

    {

        "FRT": {                           // First Response Time

            "label": "EXPIRED",            // EXPIRED, ACTIVE, or remaining time

            "end\_date": "2026-08-03 11:38:46",

            "duration": 0,                 // Duration in minutes

            "display": true                // Show in UI?

        },

        "RIT": {                           // Resolution Idle Time

            "label": "EXPIRED",

            "end\_date": "...",

            "duration": 0,

            "display": true

        },

        "ESC": {                           // Escalation

            "label": "EXPIRED",

            "end\_date": "...",

            "duration": 0,

            "display": false

        },

        "Business\_Hour": \[\],               // Business hours config

        "sla\_status": true                 // Is SLA tracking active?

    }

\]

---

## Examples by Module

### Get Lead Detail

{

    "rest\_data": {

        "action": "show",

        "module\_name": "Lead",

        "id": "lead-uuid",

        "select\_fields": \[

            "id", "name", "status", "phone\_primary", "email\_primary",

            "assigned\_user\_id", "next\_followup\_date", "amount",

            "created\_at", "updated\_at"

        \],

        "select\_relate\_fields": \[\]

    }

}

### Get Contact Detail

{

    "rest\_data": {

        "action": "show",

        "module\_name": "Contact",

        "id": "contact-uuid",

        "select\_fields": \[

            "id", "first\_name", "last\_name", "email\_primary",

            "phone\_primary", "designation", "department",

            "phone\_json", "email\_json"

        \],

        "select\_relate\_fields": \[\]

    }

}

### Get Opportunity Detail

{

    "rest\_data": {

        "action": "show",

        "module\_name": "Opportunity",

        "id": "opportunity-uuid",

        "select\_fields": \[

            "id", "name", "amount", "sales\_stage", "probability",

            "expected\_closed\_date", "account\_id", "contact\_id",

            "assigned\_user\_id", "created\_at"

        \],

        "select\_relate\_fields": \[\]

    }

}

### Get Account Detail

{

    "rest\_data": {

        "action": "show",

        "module\_name": "Account",

        "id": "account-uuid",

        "select\_fields": \[

            "id", "name", "account\_status", "industry", "rating",

            "billing\_address\_city", "billing\_address\_state",

            "phone\_primary", "email\_primary", "created\_at"

        \],

        "select\_relate\_fields": \[\]

    }

}

---

## Common Errors

### Record Not Found

{

    "status": 400,

    "message": "Record not found"

}

### Invalid UUID

{

    "status": 400,

    "message": "Invalid ID format"

}

### Unauthorized

{

    "status": 401,

    "message": "Unauthorized access"

}

---

## Tips

1. **Always specify `select_fields`** — don't leave it empty or you may get limited data  
2. **Include `phone_json` and `email_json`** — for multi-value contact data  
3. **Check `lock_record.exists`** — before allowing edits  
4. **Use the returned UUID** — for subsequent update calls  
5. **Custom fields end with `_c`** — include them in `select_fields` if needed

---

---

# List View API

> The most versatile API — query, filter, sort, and paginate records from any module. This is where you'll spend most of your API calls.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Anatomy](#response-anatomy)  
4. [Query Syntax Deep-Dive](#query-syntax-deep-dive)  
5. [Module Query Aliases](#module-query-aliases)  
6. [12+ Filter Patterns](#12-filter-patterns)  
7. [Relationship Field Types & Query Examples](#relationship-field-types--query-examples)  
8. [Advanced Search](#advanced-search)  
9. [Common Errors](#common-errors)

---

## Overview

### Endpoint

POST /api/v2/get-listview-data

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Fetches a paginated, filterable, sortable list of records from any CRM module. Supports:

- **Filtering** with MySQL-style WHERE clauses  
- **Sorting** by any field  
- **Pagination** with configurable page size  
- **Search** across multiple fields  
- **Favorites** filtering

### When to Use

- **Dashboard lists:** Show all leads, tickets, or opportunities  
- **Search results:** Find records matching criteria  
- **Reports:** Pull filtered data for analysis  
- **Sync:** Pull records changed since last sync  
- **Alerts:** Find stale, unassigned, or high-priority records

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

### Request Body

| Parameter | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| `rest_data` | object | Yes | Wrapper object for all parameters |
| `rest_data.module_name` | string | Yes | Module to query (e.g., "Lead", "Ticket") |
| `rest_data.max_result` | number | Yes | Maximum records to return (page size) |
| `rest_data.sort` | string | No | Field name to sort by (e.g., "created\_at") |
| `rest_data.order_by` | string | No | `"DESC"` (newest first) or `"ASC"` (oldest first) |
| `rest_data.query` | string | Yes | MySQL-style WHERE clause for filtering |
| `rest_data.favorite` | boolean | No | Filter by favorite status |
| `rest_data.name_value_list` | object | Yes | Wrapper for select\_fields and search\_term |
| `rest_data.name_value_list.select_fields` | array | Yes | Field names to return in response |
| `rest_data.name_value_list.search_term` | string | No | Full-text search across fields |
| `rest_data.advance_search` | boolean | No | Enable advanced search |
| `rest_data.advance_search_json` | string | No | Advanced search JSON config |
| `rest_data.save_search` | boolean | No | Save search criteria |

### Request Example — Basic List

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v2/get-listview-data' \\

  \--header 'Content-Type: application/json' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN' \\

  \--data '{

    "rest\_data": {

      "module\_name": "Lead",

      "max\_result": 10,

      "sort": "created\_at",

      "order\_by": "DESC",

      "query": "",

      "name\_value\_list": {

        "select\_fields": \["id", "name", "status", "phone\_primary", "email\_primary"\]

      }

    }

  }'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v2/get-listview-data"

payload \= {

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 10,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "phone\_primary", "email\_primary"\]

        }

    }

}

headers \= {

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, json=payload, headers=headers)

data \= response.json()

print(f"Total records: {data\['total\_count'\]}")

for record in data\["data"\]:

    print(f"{record\['name'\]} \- {record\['status'\]}")

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v2/get-listview-data', {

  method: 'POST',

  headers: {

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${token}\`

  },

  body: JSON.stringify({

    rest\_data: {

      module\_name: 'Lead',

      max\_result: 10,

      sort: 'created\_at',

      order\_by: 'DESC',

      query: '',

      name\_value\_list: {

        select\_fields: \['id', 'name', 'status', 'phone\_primary', 'email\_primary'\]

      }

    }

  })

});

const data \= await response.json();

console.log(\`Total: ${data.total\_count}\`);

data.data.forEach(record \=\> {

  console.log(\`${record.name} \- ${record.status}\`);

});

---

## Response Anatomy

### Response Example

{

    "status": 200,

    "total\_count": 42,

    "data": \[

        {

            "id": "6d2a9f10-33bb-4c21-8e77-1a2b3c4d5e6f",

            "name": "Ramesh Patel",

            "status": "Assigned",

            "phone\_primary": "9825012345",

            "email\_primary": "ramesh.patel@example.com",

            "assigned\_user\_id": "813950f2-a806-46c6-86a7-3f69809c1c06",

            "created\_at": "2023-03-28 09:12:44",

            "updated\_at": "2023-03-29 14:02:10"

        },

        {

            "id": "7e3b4f21-44cc-5d32-9f88-2b3c4d5e6f7a",

            "name": "Suresh Mehta",

            "status": "New",

            "phone\_primary": "9998887776",

            "email\_primary": "suresh.mehta@example.com",

            "assigned\_user\_id": "813950f2-a806-46c6-86a7-3f69809c1c06",

            "created\_at": "2026-06-30 11:05:00",

            "updated\_at": "2026-06-30 11:05:00"

        }

    \]

}

### Response Fields Explained

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `total_count` | number | **Total matching records** (before pagination). Use this to calculate total pages. |
| `data` | array | Array of record objects (up to `max_result` records) |
| `data[].id` | string | UUID of each record |
| `data[].*` | string | Only the fields you requested in `select_fields` |

### How Pagination Works

total\_count \= 100 (total matching records)

max\_result \= 10 (records per page)

Page 1: records 1-10

Page 2: records 11-20

...

Page 10: records 91-100

To get page 2, you'd need to adjust the query (e.g., add `ORDER BY` and `LIMIT` in SQL terms, but here you use `sort` and adjust `max_result`).

---

## Query Syntax Deep-Dive

The `query` parameter accepts a MySQL-style WHERE clause.

### Basic Operators

| Operator | Description | Example |
| :---- | :---- | :---- |
| `=` | Exact match | `leads.status = 'New'` |
| `!=` | Not equal | `leads.status != 'Converted'` |
| `>` | Greater than | `opportunities.amount > 50000` |
| `<` | Less than | `leads.created_at < '2024-06-01'` |
| `>=` | Greater or equal | `tickets.created_at >= '2026-01-01 00:00:00'` |
| `<=` | Less or equal | `leads.untouched_since_days <= 30` |

### Range Operators

| Operator | Description | Example |
| :---- | :---- | :---- |
| `BETWEEN` | Range (inclusive) | `leads.created_at BETWEEN '2024-01-01' AND '2024-12-31'` |

### Text Operators

| Operator | Description | Example |
| :---- | :---- | :---- |
| `LIKE` | Partial match (% \= wildcard) | `accounts.name LIKE '%Reliance%'` |
| `NOT LIKE` | Exclude partial match | `leads.email NOT LIKE '%test%'` |

### List Operators

| Operator | Description | Example |
| :---- | :---- | :---- |
| `IN` | Match any in list | `leads.status IN ('New', 'Assigned', 'In Process')` |
| `NOT IN` | Exclude any in list | `leads.status NOT IN ('Dead', 'Converted')` |

### Null Operators

| Operator | Description | Example |
| :---- | :---- | :---- |
| `IS NULL` | Field is empty | `leads.assigned_user_id IS NULL` |
| `IS NOT NULL` | Field has value | `contacts.phone_mobile IS NOT NULL` |

### Logical Operators

| Operator | Description | Example |
| :---- | :---- | :---- |
| `AND` | Both conditions true | `status = 'New' AND amount > 1000` |
| `OR` | Either condition true | `status = 'New' OR status = 'Assigned'` |
| `()` | Group conditions | `(status = 'New' OR status = 'Assigned') AND amount > 5000` |

### Unsupported Features

| Feature | Not Supported | Use Instead |
| :---- | :---- | :---- |
| Aggregate functions | `SUM()`, `COUNT()`, `AVG()` | CRM Reports |
| Grouping | `GROUP BY`, `HAVING` | CRM Reports |
| Joins | `JOIN`, `UNION` | API handles relationships |
| SQL ordering | `ORDER BY` | Use `sort` and `order_by` params |
| SQL limits | `LIMIT`, `OFFSET` | Use `max_result` param |
| Complex subqueries | Nested subqueries | Use simple `IN` clauses |

---

## Module Query Aliases

Every module has a query alias (lowercase table name). You MUST prefix field names with this alias.

| module\_name | Query Alias | Common Fields |
| :---- | :---- | :---- |
| Lead | `leads` | first\_name, last\_name, email\_primary, phone\_mobile, status, created\_at, untouched\_since\_days, assigned\_user\_id, next\_followup\_date |
| Account | `accounts` | name, account\_status, industry, rating, billing\_address\_city, billing\_address\_state, created\_at, assigned\_user\_id |
| Contact | `contacts` | first\_name, last\_name, email\_primary, phone\_mobile, designation, department, created\_at, assigned\_user\_id |
| Opportunity | `opportunities` | name, amount, sales\_stage, probability, expected\_closed\_date, created\_at, assigned\_user\_id |
| Ticket | `tickets` | name, status, priority, ticket\_type, ticket\_source, created\_at, assigned\_user\_id, due\_date |
| Call | `calls` | name, status, date\_start, duration\_hours, parent\_type, created\_at, assigned\_user\_id |
| Quotation | `quotations` | name, status, total\_amount, valid\_until, created\_at, assigned\_user\_id |
| Contract | `contracts` | name, status, start\_date, end\_date, contract\_value, created\_at, assigned\_user\_id |
| Product | `products` | name, product\_number, product\_type, unit\_price, created\_at |
| Vendor | `vendors` | name, vendor\_status, vendor\_type, phone, created\_at |
| Campaign | `campaigns` | name, status, campaign\_type, start\_date, end\_date, created\_at |
| Task | `tasks` | name, status, priority, date\_start, date\_due, parent\_type, assigned\_user\_id |

---

## 12+ Filter Patterns

### Pattern 1: All Records (No Filter)

Get the first 10 records from any module:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 10,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status"\]

        }

    }

}

### Pattern 2: Date Range Filter

Get records created within a specific date range:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 100,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "leads.created\_at BETWEEN '2024-01-01' AND '2024-12-31'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "created\_at"\]

        }

    }

}

### Pattern 3: Exact Status Match

Get all records with a specific status:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.status \= 'New'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "priority"\]

        }

    }

}

### Pattern 4: Multiple Status Filter

Get records matching any of several statuses:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 100,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "leads.status IN ('New', 'Assigned', 'In Process')",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "phone\_primary"\]

        }

    }

}

### Pattern 5: Exclude Statuses

Get records excluding certain statuses:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 100,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "leads.status NOT IN ('Dead', 'Converted')",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "phone\_primary"\]

        }

    }

}

### Pattern 6: Partial Text Search (LIKE)

Search for records containing specific text:

{

    "rest\_data": {

        "module\_name": "Account",

        "max\_result": 50,

        "sort": "name",

        "order\_by": "ASC",

        "query": "accounts.name LIKE '%Reliance%'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "industry", "billing\_address\_city"\]

        }

    }

}

### Pattern 7: Unassigned Records (IS NULL)

Find records with no user assigned:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 100,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "leads.assigned\_user\_id IS NULL",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "phone\_primary", "created\_at"\]

        }

    }

}

### Pattern 8: Assigned to Specific User

Find records assigned to a specific user:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "leads.assigned\_user\_id \= '813950f2-a806-46c6-86a7-3f69809c1c06'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "phone\_primary", "next\_followup\_date"\]

        }

    }

}

### Pattern 9: Combined Conditions (AND/OR)

Combine multiple filters with logic:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "(leads.status \= 'New' OR leads.status \= 'Assigned') AND leads.created\_at \>= '2024-01-01'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "created\_at", "assigned\_user\_id"\]

        }

    }

}

### Pattern 10: Stale/Untouched Leads

Find leads not updated in the last 30/60/90 days:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 100,

        "sort": "untouched\_since\_days",

        "order\_by": "DESC",

        "query": "leads.untouched\_since\_days \>= 30 AND leads.status NOT IN ('Dead', 'Converted')",

        "name\_value\_list": {

            "select\_fields": \[

                "id", "name", "status", "phone\_primary", "email\_primary",

                "assigned\_user\_id", "next\_followup\_date",

                "untouched\_since\_days", "updated\_at"

            \]

        }

    }

}

### Pattern 11: High-Value Opportunities

Find top opportunities by amount:

{

    "rest\_data": {

        "module\_name": "Opportunity",

        "max\_result": 10,

        "sort": "amount",

        "order\_by": "DESC",

        "query": "opportunities.sales\_stage \= 'Closed Won'",

        "name\_value\_list": {

            "select\_fields": \[

                "id", "name", "amount", "sales\_stage", "account\_id",

                "assigned\_user\_id", "expected\_closed\_date"

            \]

        }

    }

}

### Pattern 12: Favorites Only

Get only records marked as favorites:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 50,

        "sort": "updated\_at",

        "order\_by": "DESC",

        "query": "",

        "favorite": true,

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "phone\_primary"\]

        }

    }

}

### Pattern 13: Full-Text Search

Search across multiple fields:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 25,

        "sort": "updated\_at",

        "order\_by": "DESC",

        "query": "",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "phone\_primary", "email\_primary"\],

            "search\_term": "Reliance"

        }

    }

}

### Pattern 14: Custom Fields Filter

Filter by custom field values:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.equipment\_sl\_no\_c \= 'EQ-12345' AND tickets.pm\_type\_c \= 'Quarterly'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "equipment\_sl\_no\_c", "pm\_type\_c"\]

        }

    }

}

### Pattern 15: Null Check on Custom Field

Find records where a custom field is empty:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.equipment\_sl\_no\_c IS NULL AND tickets.status \= 'New'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status"\]

        }

    }

}

### Pattern 16: Assigned User \+ Status \+ Date Range

Complex combined filter:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 25,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.assigned\_user\_id \= 'user-uuid' AND tickets.status IN ('New', 'In Process') AND tickets.created\_at \>= '2026-01-01'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "priority", "due\_date"\]

        }

    }

}

---

## Relationship Field Types & Query Examples

Sangam CRM has several relationship field types. Each works differently in queries.

### Relationship Field Types Overview

| Field Type | Description | Value Format | Query Format |
| :---- | :---- | :---- | :---- |
| `relate` | Standard relationship to a specific module | UUID string | `field_name = 'uuid'` |
| `flex-relate` | Flexible relationship (can link to multiple modules) | JSON or UUID | `field_name = 'uuid'` |
| `multi-phone` | Multiple phone numbers (JSON array) | JSON array | `JSON_CONTAINS()` or direct |
| `multi-email` | Multiple email addresses (JSON array) | JSON array | `JSON_CONTAINS()` or direct |
| `text` | Text-based relationship fields | String | Direct string match |

---

### Relate Field Queries

Relate fields store a UUID linking to another module. Common relate fields include `account_id`, `contact_id`, `lead_id`, `contract_id`, `product_id`, etc.

#### Query: Filter by Related Account

Find all tickets linked to a specific account:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.account\_id \= 'c41fb7f0-1564-4f70-81c5-90efaa4d7bae'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "account\_id", "contact\_id"\]

        }

    }

}

#### Query: Filter by Related Contact

Find all opportunities linked to a specific contact:

{

    "rest\_data": {

        "module\_name": "Opportunity",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "opportunities.contact\_id \= 'a80e3f08-aafa-4526-871d-1996ea09bfc2'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "amount", "sales\_stage", "contact\_id", "account\_id"\]

        }

    }

}

#### Query: Filter by Related Product

Find all tickets for a specific product:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.product\_id \= 'b7d8e9f0-1234-5678-9abc-def012345678'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "product\_id", "equipment\_sl\_no\_c"\]

        }

    }

}

#### Query: Filter by Related Contract

Find all tickets linked to a specific contract (AMC/CMC):

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.contract\_id \= 'd9e0f1a2-3456-789a-bcde-f01234567890'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "contract\_id", "priority"\]

        }

    }

}

#### Query: Relate Field IS NULL (Unlinked Records)

Find tickets with no account linked:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.account\_id IS NULL",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status"\]

        }

    }

}

#### Query: Relate Field IS NOT NULL (Linked Records)

Find opportunities that have a contact linked:

{

    "rest\_data": {

        "module\_name": "Opportunity",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "opportunities.contact\_id IS NOT NULL",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "amount", "contact\_id"\]

        }

    }

}

#### Query: Combined Relate \+ Status \+ Date

Find all tickets for a specific account with status and date range:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.account\_id \= 'c41fb7f0-1564-4f70-81c5-90efaa4d7bae' AND tickets.status IN ('New', 'In Process') AND tickets.created\_at \>= '2026-01-01'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "priority", "due\_date"\]

        }

    }

}

---

### Flex-Relate Field Queries

Flex-relate fields can link to multiple module types. They typically store the related module name and UUID. Common flex-relate fields include `parent_id` (in Task/Call modules) which can link to Lead, Contact, Account, etc.

#### Query: Filter by Flex-Relate (Parent ID)

Find all tasks where parent is a specific contact:

{

    "rest\_data": {

        "module\_name": "Task",

        "max\_result": 50,

        "sort": "date\_start",

        "order\_by": "DESC",

        "query": "tasks.parent\_id \= 'a80e3f08-aafa-4526-871d-1996ea09bfc2'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "priority", "parent\_id", "parent\_type", "date\_start"\]

        }

    }

}

#### Query: Filter by Flex-Relate \+ Parent Type

Find all calls where parent is a Lead:

{

    "rest\_data": {

        "module\_name": "Call",

        "max\_result": 50,

        "sort": "date\_start",

        "order\_by": "DESC",

        "query": "calls.parent\_type \= 'Lead'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "parent\_id", "parent\_type", "date\_start", "duration\_hours"\]

        }

    }

}

#### Query: Flex-Relate IS NULL

Find tasks with no parent linked:

{

    "rest\_data": {

        "module\_name": "Task",

        "max\_result": 50,

        "sort": "date\_start",

        "order\_by": "DESC",

        "query": "tasks.parent\_id IS NULL",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "priority", "date\_start"\]

        }

    }

}

---

### Multi-Phone Field Queries

Multi-phone fields store JSON arrays of phone numbers. Each entry has `phone_number`, `primary` (boolean), and other metadata.

#### Response Format (Multi-Phone)

{

    "phone": \[

        {"phone\_number": "+919879815299", "primary": true},

        {"phone\_number": "+919825012345", "primary": false}

    \],

    "phone\_primary": "+919879815299"

}

#### Query: Filter by Primary Phone

Use the `phone_primary` field for simple phone filtering:

{

    "rest\_data": {

        "module\_name": "Contact",

        "max\_result": 10,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "contacts.phone\_primary \= '+919879815299'",

        "name\_value\_list": {

            "select\_fields": \["id", "first\_name", "last\_name", "phone", "phone\_primary"\]

        }

    }

}

#### Query: Phone IS NOT NULL

Find contacts with phone numbers:

{

    "rest\_data": {

        "module\_name": "Contact",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "contacts.phone\_primary IS NOT NULL",

        "name\_value\_list": {

            "select\_fields": \["id", "first\_name", "last\_name", "phone\_primary"\]

        }

    }

}

---

### Multi-Email Field Queries

Multi-email fields store JSON arrays of email addresses. Each entry has `email_address`, `status`, `primary`, and `module_id`.

#### Response Format (Multi-Email)

{

    "email": \[

        {

            "id": "519e6b69-8460-441f-88e5-36cffb74e7f5",

            "email\_address": "user@example.com",

            "status": "valid",

            "primary": true,

            "module\_id": "record-uuid",

            "module\_name": "Contact"

        }

    \],

    "email\_primary": "user@example.com"

}

#### Query: Filter by Primary Email

Use the `email_primary` field for simple email filtering:

{

    "rest\_data": {

        "module\_name": "Contact",

        "max\_result": 10,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "contacts.email\_primary \= 'user@example.com'",

        "name\_value\_list": {

            "select\_fields": \["id", "first\_name", "last\_name", "email", "email\_primary"\]

        }

    }

}

#### Query: Email IS NOT NULL

Find leads with email addresses:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "leads.email\_primary IS NOT NULL",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "email\_primary", "status"\]

        }

    }

}

#### Query: Email LIKE (Partial Match)

Find contacts with specific email domain:

{

    "rest\_data": {

        "module\_name": "Contact",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "contacts.email\_primary LIKE '%@example.com'",

        "name\_value\_list": {

            "select\_fields": \["id", "first\_name", "last\_name", "email\_primary"\]

        }

    }

}

---

### Text Relationship Fields

Text relationship fields store plain text values that may reference other records. These are not UUID-based relationships but text identifiers.

#### Query: Text Field Exact Match

Find tickets with specific text-based ID:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets\_cstm.id\_c \= 'CUSTOM-ID-12345'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "id\_c"\]

        }

    }

}

#### Query: Text Field LIKE (Partial Match)

Find tickets with problem description containing specific text:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets\_cstm.problem\_reported\_c LIKE '%server%down%'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "problem\_reported\_c"\]

        }

    }

}

#### Query: Text Field with Custom Field

Find tickets with equipment serial number and location:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets\_cstm.equipment\_sl\_no\_c \= 'EQ-12345' AND tickets\_cstm.location\_c \= 'Mumbai'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "equipment\_sl\_no\_c", "location\_c"\]

        }

    }

}

---

### Combined Relationship Queries

#### Query: Multiple Relate Fields

Find tickets with specific account AND contact:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.account\_id \= 'c41fb7f0-1564-4f70-81c5-90efaa4d7bae' AND tickets.contact\_id \= 'a80e3f08-aafa-4526-871d-1996ea09bfc2'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "account\_id", "contact\_id"\]

        }

    }

}

#### Query: Relate \+ Custom Fields \+ Status

Find tickets with account, custom equipment, and specific status:

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 50,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "tickets.account\_id \= 'c41fb7f0-1564-4f70-81c5-90efaa4d7bae' AND tickets\_cstm.equipment\_sl\_no\_c \= 'EQ-12345' AND tickets.status \= 'New'",

        "name\_value\_list": {

            "select\_fields": \["id", "ticket\_number", "name", "status", "account\_id", "equipment\_sl\_no\_c"\]

        }

    }

}

#### Query: Flex-Relate \+ Status \+ Date Range

Find calls for a specific parent with status and date range:

{

    "rest\_data": {

        "module\_name": "Call",

        "max\_result": 50,

        "sort": "date\_start",

        "order\_by": "DESC",

        "query": "calls.parent\_id \= 'a80e3f08-aafa-4526-871d-1996ea09bfc2' AND calls.status \= 'Held' AND calls.date\_start \>= '2026-01-01'",

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status", "parent\_id", "parent\_type", "date\_start", "duration\_hours"\]

        }

    }

}

---

## Advanced Search

When `advance_search: true`, you can use structured search:

{

    "rest\_data": {

        "module\_name": "Lead",

        "max\_result": 25,

        "sort": "created\_at",

        "order\_by": "DESC",

        "query": "",

        "advance\_search": true,

        "advance\_search\_json": "...",

        "save\_search": false,

        "name\_value\_list": {

            "select\_fields": \["id", "name", "status"\]

        }

    }

}

---

## Common Errors

### Invalid Module Name

{

    "status": 400,

    "message": "Invalid module name"

}

### Invalid Query Syntax

{

    "status": 400,

    "message": "SQL syntax error"

}

### Missing Required Fields

{

    "status": 400,

    "message": "module\_name and max\_result are required"

}

### Unauthorized

{

    "status": 401,

    "message": "Unauthorized access"

}

---

## Tips

1. **Always use query aliases** — `leads.status` not `Lead.status`  
2. **Use `BETWEEN` for date ranges** — most efficient for date filtering  
3. **Use `IN` for multiple values** — better than multiple `OR` conditions  
4. **Check `total_count`** — for pagination and knowing total matching records  
5. **Request only needed fields** — faster responses, less data transfer  
6. **Use `untouched_since_days`** — for finding stale records (auto-calculated)  
7. **Custom fields use `_c` suffix** — e.g., `tickets.equipment_sl_no_c`  
8. **Custom field queries use `_cstm` suffix** — e.g., `tickets_cstm.equipment_sl_no_c`  
9. **Relate fields store UUIDs** — query with `field_name = 'uuid'`  
10. **Use `phone_primary` and `email_primary`** for simple phone/email filtering  
11. **Flex-relate fields may need `parent_type`** — to specify which module to link to

---

## | `10-audit.md` | Tracking changes to records | | `11-module-usage.md` | Module analytics |

# Search by Contact API

> Find records across multiple modules by phone number or email address. Perfect for caller ID integration, contact deduplication, and quick lookups.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Anatomy](#response-anatomy)  
4. [Search Behavior](#search-behavior)  
5. [Examples](#examples)  
6. [Common Errors](#common-errors)

---

## Overview

### Endpoint

POST /api/v2/search-by-contact

### Authentication Required

**Yes — but uses a special token.**

This endpoint uses the **WordPress Plugin Token** (Website Connector Token), not the regular Bearer Token from login.

**How to get this token:**

1. Go to Admin → search "API" → Sangam API Integration  
2. Click the "Website Connector" tab  
3. Copy the "Token Key"

>   
> If the key is regenerated, update it everywhere it's used.

### Purpose

Searches across multiple CRM modules by phone number or email address. Returns matching records from all specified modules.

### When to Use

- **Caller ID integration:** Incoming call → lookup caller in CRM  
- **Contact deduplication:** Check if a contact already exists before creating  
- **Quick lookup:** Find a record by phone or email without knowing the module  
- **Web form validation:** Check if a lead already exists

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_WORDPRESS_PLUGIN_TOKEN` | Yes |

### Request Body

| Parameter | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| `phone` | string | Conditional | Phone number to search. At least one of phone/email required. |
| `email` | string | Conditional | Email address to search. At least one of phone/email required. |
| `modules` | object | Yes | Modules to search and fields to return from each |

### modules Object Structure

"modules": {

    "ModuleName": \["field1", "field2", "field3"\],

    "AnotherModule": \["field1", "field2"\]

}

| Key | Value |
| :---- | :---- |
| Key | Module name (e.g., "Lead", "Account", "Contact") |
| Value | Array of field names to return from that module |

### Request Example — Search by Phone

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v2/search-by-contact' \\

  \--header 'Content-Type: application/json' \\

  \--header 'Authorization: Bearer YOUR\_WORDPRESS\_PLUGIN\_TOKEN' \\

  \--data '{

    "phone": "9879815299",

    "email": "",

    "modules": {

        "Lead": \["name", "account\_name", "product", "next\_followup\_date", "amount"\],

        "Account": \["name", "city", "industry"\],

        "Contact": \["id", "first\_name", "last\_name", "phone\_json", "email\_json"\]

    }

}'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v2/search-by-contact"

payload \= {

    "phone": "9879815299",

    "email": "",

    "modules": {

        "Lead": \["name", "account\_name", "product", "next\_followup\_date", "amount"\],

        "Account": \["name", "city", "industry"\],

        "Contact": \["id", "first\_name", "last\_name", "phone\_json", "email\_json"\]

    }

}

headers \= {

    "Content-Type": "application/json",

    "Authorization": f"Bearer {WORDPRESS\_PLUGIN\_TOKEN}"

}

response \= requests.post(url, json=payload, headers=headers)

data \= response.json()

print(f"Total matches: {data\['total'\]}")

for record in data\["data"\]:

    print(f"{record\['module\_name'\]}: {record.get('name', record.get('first\_name', 'N/A'))}")

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v2/search-by-contact', {

  method: 'POST',

  headers: {

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${WORDPRESS\_PLUGIN\_TOKEN}\`

  },

  body: JSON.stringify({

    phone: '9879815299',

    email: '',

    modules: {

      Lead: \['name', 'account\_name', 'product', 'next\_followup\_date', 'amount'\],

      Account: \['name', 'city', 'industry'\],

      Contact: \['id', 'first\_name', 'last\_name', 'phone\_json', 'email\_json'\]

    }

  })

});

const data \= await response.json();

console.log(\`Found ${data.total} matches\`);

### Request Example — Search by Email

{

    "phone": "",

    "email": "john@example.com",

    "modules": {

        "Lead": \["name", "status", "phone\_primary"\],

        "Contact": \["id", "first\_name", "last\_name", "email\_primary"\]

    }

}

### Request Example — Search by Both

{

    "phone": "9879815299",

    "email": "john@example.com",

    "modules": {

        "Lead": \["name", "status"\],

        "Contact": \["id", "first\_name", "last\_name"\],

        "Account": \["name", "industry"\]

    }

}

---

## Response Anatomy

### Response Example

{

    "status": 200,

    "message": "Records fetched successfully",

    "total": 2,

    "data": \[

        {

            "record\_id": "1b12eddb-2bf6-441d-9401-a381c870ac6e",

            "module\_name": "Contact",

            "matched\_by": "phone",

            "first\_name": "Vishal",

            "last\_name": "Dake",

            "phone\_json": "\[{\\"phone\_number\\":\\"+919879815299\\",\\"primary\\":true}\]",

            "email\_json": "\[\]"

        },

        {

            "record\_id": "2ca5ab4c-ace3-45f1-a513-88407b67d34c",

            "module\_name": "Lead",

            "matched\_by": "phone",

            "name": "Pqr Enterprises",

            "account\_name": "Shah Textiles",

            "product": "Sangam CRM",

            "next\_followup\_date": "2026-08-05",

            "amount": "420000"

        }

    \]

}

### Response Fields Explained

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `message` | string | Human-readable status message |
| `total` | number | Total matching records found |
| `data` | array | Array of matching records |
| `data[].record_id` | string | UUID of the matched record |
| `data[].module_name` | string | Module where the match was found |
| `data[].matched_by` | string | `"phone"` or `"email"` — which field matched |
| `data[].*` | string | Only the fields you requested in `modules` |

---

## Search Behavior

### Phone Number Matching

- Phone numbers match **irrespective of country-code prefix**  
- `+919879815299` matches `9879815299`  
- `919879815299` matches `9879815299`

### Email Matching

- Email matching is **exact** (case-insensitive)  
- `John@Example.COM` matches `john@example.com`

### Search Logic

| Input | Behavior |
| :---- | :---- |
| Phone only | Matches on phone fields across all specified modules |
| Email only | Matches on email fields across all specified modules |
| Both | Returns records matching **either** phone OR email |

### Fields to Search

The API automatically searches these fields per module:

| Module | Phone Fields | Email Fields |
| :---- | :---- | :---- |
| Lead | phone\_mobile, phone\_primary | email\_primary |
| Contact | phone\_mobile, phone\_primary | email\_primary |
| Account | phone | email\_primary |

---

## Examples

### Example 1: Caller ID Integration

def lookup\_caller(token, phone\_number):

    """Lookup caller by phone number for caller ID display."""

    response \= requests.post(

        "https://YOUR\_DOMAIN/api/v2/search-by-contact",

        json={

            "phone": phone\_number,

            "email": "",

            "modules": {

                "Contact": \["id", "first\_name", "last\_name", "phone\_json", "email\_json"\],

                "Lead": \["name", "status", "next\_followup\_date"\],

                "Account": \["name", "industry"\]

            }

        },

        headers={"Authorization": f"Bearer {token}"}

    )

    data \= response.json()

    if data\["total"\] \== 0:

        return {"caller": "Unknown", "is\_new": True}

    \# Return first match

    first\_match \= data\["data"\]\[0\]

    return {

        "caller": first\_match.get("first\_name", first\_match.get("name", "Unknown")),

        "module": first\_match\["module\_name"\],

        "record\_id": first\_match\["record\_id"\],

        "is\_new": False

    }

### Example 2: Deduplication Check Before Creating

def check\_duplicate(token, phone, email):

    """Check if a contact already exists before creating."""

    response \= requests.post(

        "https://YOUR\_DOMAIN/api/v2/search-by-contact",

        json={

            "phone": phone,

            "email": email,

            "modules": {

                "Lead": \["id", "name", "status"\],

                "Contact": \["id", "first\_name", "last\_name"\]

            }

        },

        headers={"Authorization": f"Bearer {token}"}

    )

    data \= response.json()

    if data\["total"\] \> 0:

        return {

            "duplicate\_found": True,

            "matches": data\["data"\]

        }

    return {"duplicate\_found": False}

### Example 3: Web Form Lead Capture

def create\_lead\_from\_form(token, form\_data):

    """Create a lead from a web form, checking for duplicates first."""

    \# Check for existing lead

    existing \= check\_duplicate(token, form\_data\["phone"\], form\_data\["email"\])

    if existing\["duplicate\_found"\]:

        return {

            "status": "duplicate",

            "existing\_records": existing\["matches"\]

        }

    \# Create new lead

    response \= requests.post(

        "https://YOUR\_DOMAIN/api/v1/setentry-create",

        json={

            "rest\_data": {

                "module\_name": "Lead",

                "name\_value\_list": {

                    "name": form\_data\["company\_name"\],

                    "phone\_primary": form\_data\["phone"\],

                    "email\_primary": form\_data\["email"\],

                    "status": "New"

                }

            }

        },

        headers={"Authorization": f"Bearer {token}"}

    )

    return {

        "status": "created",

        "lead\_id": response.json()\["id"\]

    }

---

## Common Errors

### No Phone or Email Provided

{

    "status": 400,

    "message": "At least one of phone or email is required"

}

### Invalid Token

{

    "status": 401,

    "message": "Unauthorized access"

}

### No Matches Found

{

    "status": 200,

    "message": "No records found",

    "total": 0,

    "data": \[\]

}

---

## Tips

1. **Use the WordPress Plugin Token** — not the regular login token  
2. **Phone matching ignores country codes** — \+91 prefix is optional  
3. **Request only needed fields** — faster responses  
4. **Handle empty results gracefully** — not every lookup will find a match  
5. **Check `matched_by`** — know whether phone or email matched

---

---

# Audit List API

> Track every change made to a record — who changed what field, when, and the old vs new values. Essential for compliance and debugging.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Anatomy](#response-anatomy)  
4. [Pagination](#pagination)  
5. [Examples](#examples)  
6. [Common Errors](#common-errors)

---

## Overview

### Endpoint

POST /api/v1/audit-list

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Returns the change history (audit trail) for a specific record. Shows:

- Which field was changed  
- The old value before the change  
- The new value after the change  
- Who made the change (user ID)  
- When the change was made (timestamp)

### When to Use

- **Compliance:** Track who modified sensitive data  
- **Debugging:** Find out when and why a record changed  
- **History view:** Show change history on a detail page  
- **Alerting:** Detect unexpected changes to records  
- **Reporting:** Generate change reports for management

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

### Request Body

| Parameter | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| `rest_data` | object | Yes | Wrapper object for all parameters |
| `rest_data.module_name` | string | Yes | Module name (e.g., "Ticket") |
| `rest_data.sort` | string | No | Field to sort by (e.g., "updated\_at") |
| `rest_data.max_result` | number | Yes | Records per page |
| `rest_data.order_by` | string | No | `"DESC"` or `"ASC"` |
| `rest_data.query` | string | Yes | MySQL WHERE clause (filter by parent\_id) |
| `rest_data.name_value_list` | object | Yes | Wrapper for select\_fields |
| `rest_data.name_value_list.select_fields` | array | Yes | Fields to return |

### Request Example

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v1/audit-list' \\

  \--header 'Content-Type: application/json' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN' \\

  \--data '{

    "rest\_data": {

      "module\_name": "Ticket",

      "sort": "updated\_at",

      "max\_result": 10,

      "order\_by": "DESC",

      "query": "\`parent\_id\` \= '\\''84046c05-c37a-40df-98f4-ca1fad373f68'\\''",

      "name\_value\_list": {

        "select\_fields": \[

          "id", "parent\_id", "field\_name",

          "old\_value", "new\_value",

          "updated\_by", "updated\_at"

        \]

      }

    }

  }'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v1/audit-list"

payload \= {

    "rest\_data": {

        "module\_name": "Ticket",

        "sort": "updated\_at",

        "max\_result": 10,

        "order\_by": "DESC",

        "query": "\`parent\_id\` \= '84046c05-c37a-40df-98f4-ca1fad373f68'",

        "name\_value\_list": {

            "select\_fields": \[

                "id", "parent\_id", "field\_name",

                "old\_value", "new\_value",

                "updated\_by", "updated\_at"

            \]

        }

    }

}

headers \= {

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, json=payload, headers=headers)

data \= response.json()

print(f"Total audit entries: {data\['total'\]}")

for entry in data\["data"\]:

    print(f"{entry\['updated\_at'\]}: {entry\['field\_name'\]} changed from '{entry\['old\_value'\]}' to '{entry\['new\_value'\]}'")

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v1/audit-list', {

  method: 'POST',

  headers: {

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${token}\`

  },

  body: JSON.stringify({

    rest\_data: {

      module\_name: 'Ticket',

      sort: 'updated\_at',

      max\_result: 10,

      order\_by: 'DESC',

      query: "\`parent\_id\` \= '84046c05-c37a-40df-98f4-ca1fad373f68'",

      name\_value\_list: {

        select\_fields: \[

          'id', 'parent\_id', 'field\_name',

          'old\_value', 'new\_value',

          'updated\_by', 'updated\_at'

        \]

      }

    }

  })

});

const data \= await response.json();

data.data.forEach(entry \=\> {

  console.log(\`${entry.updated\_at}: ${entry.field\_name} changed\`);

});

---

## Response Anatomy

### Response Example

{

    "status": 200,

    "data": \[

        {

            "id": "11e146ae-beda-49de-9b5f-1188fcfbf625",

            "parent\_id": "84046c05-c37a-40df-98f4-ca1fad373f68",

            "field\_name": "linked",

            "old\_value": "Asdasd",

            "new\_value": "Quotations",

            "updated\_by": "2",

            "updated\_at": "2026-07-10 09:42:00"

        },

        {

            "id": "6bb88a06-503c-4a36-a79e-8e0afc0fed0a",

            "parent\_id": "84046c05-c37a-40df-98f4-ca1fad373f68",

            "field\_name": "status",

            "old\_value": "New",

            "new\_value": "In Process",

            "updated\_by": "1",

            "updated\_at": "2026-07-10 09:07:42"

        },

        {

            "id": "66c67c43-7a4d-4ac8-b77e-b117a0c82cad",

            "parent\_id": "84046c05-c37a-40df-98f4-ca1fad373f68",

            "field\_name": "assigned\_user\_id",

            "old\_value": "",

            "new\_value": "2",

            "updated\_by": "1",

            "updated\_at": "2026-07-10 09:05:32"

        }

    \],

    "current\_page": "1",

    "first\_page\_url": "https://Your\_domain/api/v1/audit-list?page=1",

    "from": "1",

    "last\_page": "8",

    "last\_page\_url": "https://Your\_domain/api/v1/audit-list?page=8",

    "links": \[

        {

            "url": "",

            "label": "pagination.previous",

            "active": false

        },

        {

            "url": "https://Your\_domain/api/v1/audit-list?page=1",

            "label": "1",

            "active": true

        },

        {

            "url": "https://Your\_domain/api/v1/audit-list?page=2",

            "label": "2",

            "active": false

        },

        {

            "url": "https://Your\_domain/api/v1/audit-list?page=2",

            "label": "pagination.next",

            "active": false

        }

    \],

    "next\_page\_url": "https://Your\_domain/api/v1/audit-list?page=2",

    "path": "https://Your\_domain/api/v1/audit-list",

    "per\_page": "10",

    "prev\_page\_url": "",

    "to": "10",

    "total": "40"

}

### Response Fields Explained

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `data` | array | Array of audit entries |
| `data[].id` | string | UUID of the audit entry |
| `data[].parent_id` | string | UUID of the record that was changed |
| `data[].field_name` | string | Which field was modified |
| `data[].old_value` | string | Value before the change |
| `data[].new_value` | string | Value after the change |
| `data[].updated_by` | string | User ID who made the change |
| `data[].updated_at` | string | When the change was made (UTC) |
| `current_page` | string | Current page number |
| `last_page` | string | Total number of pages |
| `per_page` | string | Records per page |
| `total` | string | Total audit entries |
| `next_page_url` | string | URL for next page (null if last page) |
| `prev_page_url` | string | URL for previous page (null if first page) |

---

## Pagination

The audit API uses Laravel's standard paginator format.

### How to Page Through Results

**Page 1:**

{

    "rest\_data": {

        "module\_name": "Ticket",

        "max\_result": 10,

        "query": "\`parent\_id\` \= 'record-uuid'"

    }

}

**Page 2:** Append `?page=2` to the URL, or adjust the query with additional filters.

### Pagination Fields

| Field | Description |
| :---- | :---- |
| `current_page` | Which page you're viewing |
| `last_page` | Total pages available |
| `per_page` | Records per page (your `max_result`) |
| `total` | Total audit entries |
| `from` | Record number start on current page |
| `to` | Record number end on current page |
| `next_page_url` | URL to fetch next page |
| `prev_page_url` | URL to fetch previous page |
| `links` | Array of page links |

---

## Examples

### Example 1: Get Full Audit Trail for a Record

def get\_full\_audit\_trail(token, module\_name, record\_id):

    """Get all audit entries for a record, handling pagination."""

    all\_entries \= \[\]

    page \= 1

    while True:

        response \= requests.post(

            "https://YOUR\_DOMAIN/api/v1/audit-list",

            json={

                "rest\_data": {

                    "module\_name": module\_name,

                    "sort": "updated\_at",

                    "max\_result": 50,

                    "order\_by": "DESC",

                    "query": f"\`parent\_id\` \= '{record\_id}'",

                    "name\_value\_list": {

                        "select\_fields": \[

                            "id", "parent\_id", "field\_name",

                            "old\_value", "new\_value",

                            "updated\_by", "updated\_at"

                        \]

                    }

                }

            },

            headers={"Authorization": f"Bearer {token}"}

        )

        data \= response.json()

        all\_entries.extend(data\["data"\])

        if data\["next\_page\_url"\]:

            page \+= 1

        else:

            break

    return all\_entries

### Example 2: Detect Who Changed a Specific Field

def find\_field\_changes(token, module\_name, record\_id, field\_name):

    """Find all changes to a specific field."""

    entries \= get\_full\_audit\_trail(token, module\_name, record\_id)

    changes \= \[

        e for e in entries

        if e\["field\_name"\] \== field\_name

    \]

    return changes

### Example 3: Generate Change Report

def generate\_change\_report(token, module\_name, record\_id):

    """Generate a human-readable change report."""

    entries \= get\_full\_audit\_trail(token, module\_name, record\_id)

    report \= \[\]

    for entry in entries:

        report.append({

            "timestamp": entry\["updated\_at"\],

            "user": entry\["updated\_by"\],

            "field": entry\["field\_name"\],

            "change": f"'{entry\['old\_value'\]}' → '{entry\['new\_value'\]}'"

        })

    return report

---

## Common Errors

### Record Not Found

{

    "status": 200,

    "data": \[\],

    "total": "0"

}

### Invalid Query Syntax

{

    "status": 400,

    "message": "SQL syntax error"

}

### Unauthorized

{

    "status": 401,

    "message": "Unauthorized access"

}

---

## Tips

1. **Use backticks for field names** in query — `` `parent_id` = 'uuid' ``  
2. **Always filter by `parent_id`** — to get audit trail for a specific record  
3. **Handle pagination** — use `next_page_url` to fetch all entries  
4. **User IDs in `updated_by`** — look up user details separately if needed  
5. **Timestamps are UTC** — convert to local time for display

---

---

# Module Usage Stats API

> Get analytics on how your CRM data is being used — web vs mobile access, field population rates, and dropdown distribution. Essential for measuring adoption and data quality.

---

## Table of Contents

1. [Overview](#overview)  
2. [Request Anatomy](#request-anatomy)  
3. [Response Anatomy](#response-anatomy)  
4. [Response Fields Deep-Dive](#response-fields-deep-dive)  
5. [Multiple Examples](#multiple-examples)  
6. [Interpreting the Data](#interpreting-the-data)  
7. [Common Errors](#common-errors)

---

## Overview

### Endpoint

POST /api/v2/module-usage-stats

### Authentication Required

Yes — Bearer Token in header.

### Purpose

Provides a strategic overview of CRM data utilization:

- **Web vs. Mobile access counts** — measure field team adoption  
- **Field-level data population** — identify data quality gaps  
- **Dropdown distribution** — understand which options are most used

### When to Use

- **Adoption tracking:** Are sales reps using the mobile app?  
- **Data quality audit:** Which fields are being skipped?  
- **Lead source analysis:** Which channels are driving leads?  
- **Feature adoption:** Are teams using all CRM features?  
- **Reporting:** Generate usage reports for management

---

## Request Anatomy

### Headers

| Header | Value | Required |
| :---- | :---- | :---- |
| `Accept` | `application/json` | Yes |
| `Accept-Encoding` | `gzip, deflate, br` | Yes |
| `Content-Type` | `application/json` | Yes |
| `Authorization` | `Bearer YOUR_TOKEN` | Yes |

### Request Body

| Parameter | Type | Required | Description |
| :---- | :---- | :---- | :---- |
| `module` | string | Yes | Module to analyze (e.g., "Contact", "Lead", "Ticket") |
| `assigned_id` | string | No | Filter by assigned user UUID. Empty string \= all users. |
| `query` | string | No | MySQL-style WHERE clause for custom filtering. Empty string \= no filter. |

### Request Example — Basic

**curl:**

curl \--location 'https://YOUR\_DOMAIN/api/v2/module-usage-stats' \\

  \--header 'Authorization: Bearer YOUR\_TOKEN' \\

  \--header 'Content-Type: application/json' \\

  \--data '{

    "module": "Account",

    "assigned\_id": "",

    "query": ""

  }'

**Python:**

import requests

url \= "https://YOUR\_DOMAIN/api/v2/module-usage-stats"

payload \= {

    "module": "Account",

    "assigned\_id": "",

    "query": ""

}

headers \= {

    "Content-Type": "application/json",

    "Authorization": f"Bearer {token}"

}

response \= requests.post(url, json=payload, headers=headers)

data \= response.json()

**JavaScript (fetch):**

const response \= await fetch('https://YOUR\_DOMAIN/api/v2/module-usage-stats', {

  method: 'POST',

  headers: {

    'Content-Type': 'application/json',

    'Authorization': \`Bearer ${token}\`

  },

  body: JSON.stringify({

    module: 'Account',

    assigned\_id: '',

    query: ''

  })

});

const data \= await response.json();

---

## Response Anatomy

### Response Example

{

    "status": 200,

    "message": "Module usage stats retrieved successfully.",

    "data": \[

        {

            "module\_name": "Contact",

            "web": 1250,

            "mobile": 890,

            "total\_records": 2140,

            "fields": \[

                {

                    "front\_field\_name": "Industry",

                    "back\_field\_name": "industry",

                    "record\_count": 1800,

                    "dom\_name": "industry\_list",

                    "dom\_wise\_count": \[

                        { "key": "Manufacturing", "label": "Manufacturing", "count": 1200 },

                        { "key": "Technology", "label": "Technology", "count": 600 }

                    \]

                },

                {

                    "front\_field\_name": "Lead Source",

                    "back\_field\_name": "lead\_source",

                    "record\_count": 1500,

                    "dom\_name": "lead\_source\_list",

                    "dom\_wise\_count": \[

                        { "key": "Website", "label": "Website", "count": 500 },

                        { "key": "Referral", "label": "Referral", "count": 400 },

                        { "key": "IndiaMART", "label": "IndiaMART", "count": 350 },

                        { "key": "Cold Call", "label": "Cold Call", "count": 250 }

                    \]

                },

                {

                    "front\_field\_name": "Rating",

                    "back\_field\_name": "rating",

                    "record\_count": 900,

                    "dom\_name": "rating\_list",

                    "dom\_wise\_count": \[

                        { "key": "Hot", "label": "Hot", "count": 200 },

                        { "key": "Warm", "label": "Warm", "count": 450 },

                        { "key": "Cold", "label": "Cold", "count": 250 }

                    \]

                }

            \]

        }

    \]

}

---

## Response Fields Deep-Dive

### Top-Level Fields

| Field | Type | Description |
| :---- | :---- | :---- |
| `status` | number | HTTP status code. `200` \= success. |
| `message` | string | Human-readable status message |
| `data` | array | Array of module statistics (usually one entry) |

### Module Statistics

| Field | Type | Description |
| :---- | :---- | :---- |
| `data[].module_name` | string | Module analyzed |
| `data[].web` | number | Records accessed via **web browser** |
| `data[].mobile` | number | Records accessed via **mobile app** |
| `data[].total_records` | number | Total records in the module |
| `data[].fields` | array | Field-level analytics |

### How to Interpret Web vs Mobile

Web:   1250 records accessed via desktop browser

Mobile: 890 records accessed via mobile app

Total:  2140 records in module

Mobile adoption rate \= mobile / (web \+ mobile) \= 890 / 2140 \= 41.6%

**Use this to:**

- Measure field team adoption of mobile app  
- Identify if office staff are using web more than field staff  
- Track changes in mobile usage over time

### Field-Level Analytics

| Field | Type | Description |
| :---- | :---- | :---- |
| `fields[].front_field_name` | string | Human-readable label (e.g., "Industry") |
| `fields[].back_field_name` | string | Backend field name (e.g., "industry") |
| `fields[].record_count` | number | How many records have this field **filled** |
| `fields[].dom_name` | string | Dropdown list key in `dom_list` |
| `fields[].dom_wise_count` | array | Distribution of values |

### How to Calculate Data Completeness

Field: Industry

record\_count: 1800 (records with this field filled)

total\_records: 2140 (total records in module)

Completeness \= record\_count / total\_records \= 1800 / 2140 \= 84.1%

**Use this to:**

- Identify fields that are being skipped  
- Measure data quality across the team  
- Prioritize training on important fields

### Dropdown Distribution (dom\_wise\_count)

| Field | Type | Description |
| :---- | :---- | :---- |
| `dom_wise_count[].key` | string | Internal value |
| `dom_wise_count[].label` | string | Display label |
| `dom_wise_count[].count` | number | Records with this value |

**Use this to:**

- See which lead sources are most effective  
- Understand industry distribution of contacts  
- Identify which products are most popular

---

## Multiple Examples

### Example 1: Basic Stats for Account Module

{

  "module": "Account",

  "assigned\_id": "",

  "query": ""

}

**Response interpretation:**

- `web: 1250` → 1250 accounts accessed via web  
- `mobile: 890` → 890 accounts accessed via mobile  
- `total_records: 2140` → 2140 total accounts

### Example 2: Stats for Contact Module

{

  "module": "Contact",

  "assigned\_id": "",

  "query": ""

}

**Use case:** Analyze contact data quality and mobile adoption.

### Example 3: Stats for Lead Module

{

  "module": "Lead",

  "assigned\_id": "",

  "query": ""

}

**Use case:** Analyze lead capture channels and mobile adoption for sales team.

### Example 4: Stats for Ticket Module

{

  "module": "Ticket",

  "assigned\_id": "",

  "query": ""

}

**Use case:** Measure support team efficiency — web vs mobile usage for ticket resolution.

### Example 5: Stats for Opportunity Module

{

  "module": "Opportunity",

  "assigned\_id": "",

  "query": ""

}

**Use case:** Analyze sales pipeline — which stages are most common, data completeness.

### Example 6: Filter by Assigned User

{

  "module": "Account",

  "assigned\_id": "813950f2-a806-46c6-86a7-3f69809c1c06",

  "query": ""

}

**Use case:** Get usage stats for accounts assigned to a specific sales rep.

### Example 7: Filter by Query

{

  "module": "Account",

  "assigned\_id": "",

  "query": "accounts.industry \= 'Technology'"

}

**Use case:** Get usage stats for accounts in a specific industry.

### Example 8: Combined Assigned User \+ Query Filter

{

  "module": "Account",

  "assigned\_id": "813950f2-a806-46c6-86a7-3f69809c1c06",

  "query": "accounts.city \= 'Mumbai'"

}

**Use case:** Get usage stats for accounts assigned to a specific user in a specific city.

---

## Interpreting the Data

### Adoption Metrics

| Metric | Calculation | Target |
| :---- | :---- | :---- |
| Mobile Adoption Rate | `mobile / (web + mobile) * 100` | \> 50% for field teams |
| Web Usage Rate | `web / (web + mobile) * 100` | \> 70% for office staff |
| Total Records | `total_records` | Growing over time |

### Data Quality Metrics

| Metric | Calculation | Target |
| :---- | :---- | :---- |
| Field Completeness | `record_count / total_records * 100` | \> 80% for critical fields |
| Dropdown Distribution | `dom_wise_count[].count / record_count * 100` | Balanced distribution |

### Example Analysis

def analyze\_usage(data):

    """Analyze module usage data and generate insights."""

    module \= data\["data"\]\[0\]

    \# Adoption analysis

    total\_access \= module\["web"\] \+ module\["mobile"\]

    mobile\_rate \= (module\["mobile"\] / total\_access \* 100\) if total\_access \> 0 else 0

    insights \= {

        "module": module\["module\_name"\],

        "total\_records": module\["total\_records"\],

        "mobile\_adoption\_rate": f"{mobile\_rate:.1f}%",

        "field\_completeness": {}

    }

    \# Field completeness analysis

    for field in module\["fields"\]:

        completeness \= (field\["record\_count"\] / module\["total\_records"\] \* 100

                       if module\["total\_records"\] \> 0 else 0\)

        insights\["field\_completeness"\]\[field\["back\_field\_name"\]\] \= {

            "completeness": f"{completeness:.1f}%",

            "record\_count": field\["record\_count"\]

        }

    return insights

---

## Common Errors

### Invalid Module Name

{

    "status": 400,

    "message": "Invalid module name"

}

### Unauthorized

{

    "status": 401,

    "message": "Unauthorized access"

}

### Module Not Found

{

    "status": 404,

    "message": "Module not found"

}

---

## Tips

1. **Start with Account module** — comprehensive business data  
2. **Use assigned\_id** — filter stats by specific sales rep or support agent  
3. **Use query** — filter by industry, city, status, or any field  
4. **Compare web vs mobile** — measure field team adoption  
5. **Check field completeness** — identify data quality gaps  
6. **Analyze dropdown distribution** — understand business patterns  
7. **Track over time** — compare stats weekly/monthly  
8. **Combine filters** — use both assigned\_id and query for precise analysis

---

---

# Integration Guides

> Common patterns for building products that connect to Sangam CRM. Each guide includes step-by-step flows, code snippets, and error handling.

---

## Table of Contents

1. [Lead Capture Form](#1-lead-capture-form)  
2. [Contact Sync Pattern](#2-contact-sync-pattern)  
3. [Ticket Automation](#3-ticket-automation)  
4. [Caller ID Lookup](#4-caller-id-lookup)  
5. [Stale Lead Alert](#5-stale-lead-alert)  
6. [Audit Trail Monitor](#6-audit-trail-monitor)  
7. [Full Integration Flow](#7-full-integration-flow)

---

## 1\. Lead Capture Form

**Use Case:** Capture leads from a website form and push them into CRM.

### Flow

User fills form → Validate input → Check duplicate → Create lead → Link to account (if exists)

### Implementation

import requests

from datetime import datetime, timezone

class SangamCRM:

    def \_\_init\_\_(self, domain, token):

        self.base\_url \= f"https://{domain}/api"

        self.token \= token

        self.headers \= {

            "Content-Type": "application/json",

            "Authorization": f"Bearer {token}"

        }

    def check\_duplicate(self, phone, email):

        """Check if lead already exists."""

        response \= requests.post(

            f"{self.base\_url}/v2/search-by-contact",

            json={

                "phone": phone,

                "email": email,

                "modules": {

                    "Lead": \["id", "name", "status"\],

                    "Contact": \["id", "first\_name", "last\_name"\]

                }

            },

            headers=self.headers

        )

        data \= response.json()

        return data\["total"\] \> 0, data.get("data", \[\])

    def create\_lead(self, form\_data):

        """Create a new lead from form data."""

        \# Check for duplicate first

        is\_duplicate, existing \= self.check\_duplicate(

            form\_data\["phone"\],

            form\_data\["email"\]

        )

        if is\_duplicate:

            return {

                "status": "duplicate",

                "existing\_records": existing

            }

        \# Create new lead

        response \= requests.post(

            f"{self.base\_url}/v1/setentry-create",

            json={

                "rest\_data": {

                    "module\_name": "Lead",

                    "name\_value\_list": {

                        "name": form\_data\["company\_name"\],

                        "phone\_primary": form\_data\["phone"\],

                        "email\_primary": form\_data\["email"\],

                        "status": "New",

                        "assigned\_user\_id": form\_data.get("assign\_to", "")

                    }

                }

            },

            headers=self.headers

        )

        result \= response.json()

        return {

            "status": "created",

            "lead\_id": result\["id"\]

        }

\# Usage

crm \= SangamCRM("demo.sangamcrm.com", "YOUR\_TOKEN")

form\_data \= {

    "company\_name": "Acme Corporation",

    "phone": "9825012345",

    "email": "contact@acme.com",

    "assign\_to": "sales-user-uuid"

}

result \= crm.create\_lead(form\_data)

print(result)

### Error Handling

def create\_lead\_safe(crm, form\_data):

    """Create lead with comprehensive error handling."""

    try:

        result \= crm.create\_lead(form\_data)

        if result\["status"\] \== "duplicate":

            print(f"Duplicate found: {result\['existing\_records'\]}")

            return result

        if result\["status"\] \== "created":

            print(f"Lead created: {result\['lead\_id'\]}")

            return result

    except requests.exceptions.ConnectionError:

        print("Error: Cannot connect to CRM")

        return {"status": "error", "message": "Connection failed"}

    except requests.exceptions.Timeout:

        print("Error: Request timed out")

        return {"status": "error", "message": "Timeout"}

    except KeyError as e:

        print(f"Error: Missing field in response: {e}")

        return {"status": "error", "message": f"Missing field: {e}"}

    except Exception as e:

        print(f"Error: {e}")

        return {"status": "error", "message": str(e)}

---

## 2\. Contact Sync Pattern

**Use Case:** Sync contacts from an external database to CRM.

### Flow

Fetch external contacts → For each contact: check duplicate → Create or update → Log results

### Implementation

def sync\_contacts(crm, external\_contacts):

    """Sync contacts from external database."""

    results \= {

        "created": 0,

        "updated": 0,

        "skipped": 0,

        "errors": 0

    }

    for contact in external\_contacts:

        try:

            \# Check if exists

            is\_duplicate, existing \= crm.check\_duplicate(

                contact\["phone"\],

                contact\["email"\]

            )

            if is\_duplicate:

                \# Update existing contact

                existing\_id \= existing\[0\]\["record\_id"\]

                crm.update\_contact(existing\_id, contact)

                results\["updated"\] \+= 1

            else:

                \# Create new contact

                crm.create\_contact(contact)

                results\["created"\] \+= 1

        except Exception as e:

            print(f"Error syncing {contact\['name'\]}: {e}")

            results\["errors"\] \+= 1

    return results

def create\_contact(self, contact\_data):

    """Create a new contact."""

    response \= requests.post(

        f"{self.base\_url}/v1/setentry-create",

        json={

            "rest\_data": {

                "module\_name": "Contact",

                "name\_value\_list": {

                    "first\_name": contact\_data\["first\_name"\],

                    "last\_name": contact\_data\["last\_name"\],

                    "phone\_primary": contact\_data\["phone"\],

                    "email\_primary": contact\_data\["email"\],

                    "designation": contact\_data.get("designation", ""),

                    "department": contact\_data.get("department", "")

                }

            }

        },

        headers=self.headers

    )

    return response.json()

def update\_contact(self, contact\_id, contact\_data):

    """Update an existing contact."""

    response \= requests.post(

        f"{self.base\_url}/v1/setentry-update",

        json={

            "rest\_data": {

                "module\_name": "Contact",

                "id": contact\_id,

                "name\_value\_list": {

                    "phone\_primary": contact\_data\["phone"\],

                    "email\_primary": contact\_data\["email"\],

                    "designation": contact\_data.get("designation", ""),

                    "department": contact\_data.get("department", "")

                }

            }

        },

        headers=self.headers

    )

    return response.json()

---

## 3\. Ticket Automation

**Use Case:** Auto-create tickets from webhook triggers (e.g., monitoring alerts).

### Flow

Webhook received → Parse alert data → Create ticket → Assign to team → Notify user

### Implementation

def create\_ticket\_from\_alert(crm, alert\_data):

    """Create a ticket from a monitoring alert."""

    \# Map alert priority to CRM priority

    priority\_map \= {

        "critical": "Critical",

        "high": "High",

        "medium": "Normal",

        "low": "Normal"

    }

    \# Create ticket

    response \= requests.post(

        f"{crm.base\_url}/v1/setentry-create",

        json={

            "rest\_data": {

                "module\_name": "Ticket",

                "name\_value\_list": {

                    "name": f"Alert: {alert\_data\['alert\_name'\]}",

                    "status": "New",

                    "priority": priority\_map.get(alert\_data\["severity"\], "Normal"),

                    "problem\_observed": alert\_data\["description"\],

                    "ticket\_source": "Automated Alert",

                    "assigned\_user\_id": alert\_data.get("assign\_to", ""),

                    "teamsSet": alert\_data.get("team\_id", "1")

                }

            }

        },

        headers=crm.headers

    )

    result \= response.json()

    if result\["status"\] \== 200:

        \# Update with additional fields

        ticket\_id \= result\["id"\]

        update\_ticket\_details(crm, ticket\_id, alert\_data)

    return result

def update\_ticket\_details(crm, ticket\_id, alert\_data):

    """Update ticket with additional alert details."""

    requests.post(

        f"{crm.base\_url}/v1/setentry-update",

        json={

            "rest\_data": {

                "module\_name": "Ticket",

                "id": ticket\_id,

                "name\_value\_list": {

                    "equipment\_sl\_no\_c": alert\_data.get("device\_id", ""),

                    "business\_impact\_level\_c": alert\_data.get("impact", "Medium")

                }

            }

        },

        headers=crm.headers

    )

---

## 4\. Caller ID Lookup

**Use Case:** When a call comes in, lookup the caller in CRM and display their info.

### Flow

Incoming call → Extract phone number → Search CRM → Display caller info → Show related records

### Implementation

def lookup\_caller(crm, phone\_number):

    """Lookup caller by phone number."""

    \# Search across modules

    response \= requests.post(

        f"{crm.base\_url}/v2/search-by-contact",

        json={

            "phone": phone\_number,

            "email": "",

            "modules": {

                "Contact": \["id", "first\_name", "last\_name", "phone\_json", "email\_json"\],

                "Lead": \["name", "status", "next\_followup\_date"\],

                "Account": \["name", "industry"\]

            }

        },

        headers=crm.headers

    )

    data \= response.json()

    if data\["total"\] \== 0:

        return {

            "status": "unknown",

            "caller": "Unknown Caller",

            "is\_new": True

        }

    \# Get first match

    first\_match \= data\["data"\]\[0\]

    \# Get full details if it's a contact

    if first\_match\["module\_name"\] \== "Contact":

        full\_detail \= get\_contact\_detail(crm, first\_match\["record\_id"\])

        return {

            "status": "found",

            "caller": f"{first\_match.get('first\_name', '')} {first\_match.get('last\_name', '')}",

            "module": "Contact",

            "record\_id": first\_match\["record\_id"\],

            "details": full\_detail,

            "is\_new": False

        }

    return {

        "status": "found",

        "caller": first\_match.get("name", "Unknown"),

        "module": first\_match\["module\_name"\],

        "record\_id": first\_match\["record\_id"\],

        "is\_new": False

    }

def get\_contact\_detail(crm, contact\_id):

    """Get full contact details."""

    response \= requests.post(

        f"{crm.base\_url}/v1/getentry-detail",

        json={

            "rest\_data": {

                "action": "show",

                "module\_name": "Contact",

                "id": contact\_id,

                "select\_fields": \[

                    "id", "first\_name", "last\_name", "email\_primary",

                    "phone\_primary", "designation", "department",

                    "phone\_json", "email\_json"

                \],

                "select\_relate\_fields": \[\]

            }

        },

        headers=crm.headers

    )

    return response.json()

---

## 5\. Stale Lead Alert

**Use Case:** Find leads that haven't been updated in 30/60/90 days and send alerts.

### Flow

Query stale leads → Group by age → Send email report → Optionally reassign

### Implementation

from datetime import datetime, timezone, timedelta

def find\_stale\_leads(crm, days=30):

    """Find leads not updated in specified days."""

    response \= requests.post(

        f"{crm.base\_url}/v2/get-listview-data",

        json={

            "rest\_data": {

                "module\_name": "Lead",

                "max\_result": 100,

                "sort": "untouched\_since\_days",

                "order\_by": "DESC",

                "query": f"leads.untouched\_since\_days \>= {days} AND leads.status NOT IN ('Dead', 'Converted')",

                "name\_value\_list": {

                    "select\_fields": \[

                        "id", "name", "status", "phone\_primary", "email\_primary",

                        "assigned\_user\_id", "next\_followup\_date",

                        "untouched\_since\_days", "updated\_at"

                    \]

                }

            }

        },

        headers=crm.headers

    )

    data \= response.json()

    return {

        "total\_stale": data\["total\_count"\],

        "leads": data\["data"\]

    }

def generate\_stale\_report(crm):

    """Generate a stale leads report."""

    stale\_30 \= find\_stale\_leads(crm, 30\)

    stale\_60 \= find\_stale\_leads(crm, 60\)

    stale\_90 \= find\_stale\_leads(crm, 90\)

    report \= {

        "generated\_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),

        "stale\_30\_days": stale\_30\["total\_stale"\],

        "stale\_60\_days": stale\_60\["total\_stale"\],

        "stale\_90\_days": stale\_90\["total\_stale"\],

        "leads": stale\_90\["leads"\]  \# Most critical

    }

    return report

---

## 6\. Audit Trail Monitor

**Use Case:** Monitor record changes and alert on suspicious activity.

### Flow

Periodically poll audit list → Detect changes → Alert on suspicious changes → Log activity

### Implementation

def monitor\_audit\_trail(crm, module\_name, record\_id, last\_check\_time):

    """Monitor audit trail for changes since last check."""

    \# Get audit entries since last check

    response \= requests.post(

        f"{crm.base\_url}/v1/audit-list",

        json={

            "rest\_data": {

                "module\_name": module\_name,

                "sort": "updated\_at",

                "max\_result": 50,

                "order\_by": "DESC",

                "query": f"\`parent\_id\` \= '{record\_id}' AND \`updated\_at\` \>= '{last\_check\_time}'",

                "name\_value\_list": {

                    "select\_fields": \[

                        "id", "parent\_id", "field\_name",

                        "old\_value", "new\_value",

                        "updated\_by", "updated\_at"

                    \]

                }

            }

        },

        headers=crm.headers

    )

    data \= response.json()

    changes \= \[\]

    for entry in data\["data"\]:

        changes.append({

            "field": entry\["field\_name"\],

            "old\_value": entry\["old\_value"\],

            "new\_value": entry\["new\_value"\],

            "changed\_by": entry\["updated\_by"\],

            "changed\_at": entry\["updated\_at"\]

        })

    return {

        "record\_id": record\_id,

        "changes\_count": len(changes),

        "changes": changes

    }

---

## 7\. Full Integration Flow

**Use Case:** Complete end-to-end integration with all APIs.

### Implementation

class SangamCRMIntegration:

    """Complete integration with Sangam CRM."""

    def \_\_init\_\_(self, domain, username, password):

        self.domain \= domain

        self.base\_url \= f"https://{domain}/api"

        self.token \= None

        self.headers \= {

            "Content-Type": "application/json",

            "Accept": "application/json"

        }

    def login(self):

        """Step 1: Login and get token."""

        response \= requests.post(

            f"{self.base\_url}/v2/login",

            json={

                "user\_name": self.username,

                "password": self.password

            },

            headers=self.headers

        )

        data \= response.json()

        if data\["status"\] \== 200:

            self.token \= data\["data"\]\["token"\]

            self.headers\["Authorization"\] \= f"Bearer {self.token}"

            return True

        return False

    def get\_metadata(self):

        """Step 2: Get module metadata."""

        response \= requests.post(

            f"{self.base\_url}/v2/mobile-layout",

            json={"rest\_data": {"type": "all"}},

            headers=self.headers

        )

        return response.json()

    def create\_lead(self, lead\_data):

        """Step 3: Create a lead."""

        response \= requests.post(

            f"{self.base\_url}/v1/setentry-create",

            json={

                "rest\_data": {

                    "module\_name": "Lead",

                    "name\_value\_list": lead\_data

                }

            },

            headers=self.headers

        )

        return response.json()

    def list\_leads(self, query="", max\_result=10):

        """Step 4: List leads with filters."""

        response \= requests.post(

            f"{self.base\_url}/v2/get-listview-data",

            json={

                "rest\_data": {

                    "module\_name": "Lead",

                    "max\_result": max\_result,

                    "sort": "created\_at",

                    "order\_by": "DESC",

                    "query": query,

                    "name\_value\_list": {

                        "select\_fields": \["id", "name", "status", "phone\_primary"\]

                    }

                }

            },

            headers=self.headers

        )

        return response.json()

    def get\_lead\_detail(self, lead\_id):

        """Step 5: Get lead detail."""

        response \= requests.post(

            f"{self.base\_url}/v1/getentry-detail",

            json={

                "rest\_data": {

                    "action": "show",

                    "module\_name": "Lead",

                    "id": lead\_id,

                    "select\_fields": \["id", "name", "status", "phone\_primary", "email\_primary"\],

                    "select\_relate\_fields": \[\]

                }

            },

            headers=self.headers

        )

        return response.json()

    def update\_lead(self, lead\_id, update\_data):

        """Step 6: Update a lead."""

        response \= requests.post(

            f"{self.base\_url}/v1/setentry-update",

            json={

                "rest\_data": {

                    "module\_name": "Lead",

                    "id": lead\_id,

                    "name\_value\_list": update\_data

                }

            },

            headers=self.headers

        )

        return response.json()

    def search\_by\_phone(self, phone):

        """Step 7: Search by phone number."""

        response \= requests.post(

            f"{self.base\_url}/v2/search-by-contact",

            json={

                "phone": phone,

                "email": "",

                "modules": {

                    "Lead": \["id", "name", "status"\],

                    "Contact": \["id", "first\_name", "last\_name"\]

                }

            },

            headers=self.headers

        )

        return response.json()

    def get\_audit\_trail(self, module\_name, record\_id):

        """Step 8: Get audit trail."""

        response \= requests.post(

            f"{self.base\_url}/v1/audit-list",

            json={

                "rest\_data": {

                    "module\_name": module\_name,

                    "sort": "updated\_at",

                    "max\_result": 50,

                    "order\_by": "DESC",

                    "query": f"\`parent\_id\` \= '{record\_id}'",

                    "name\_value\_list": {

                        "select\_fields": \[

                            "id", "field\_name", "old\_value", "new\_value",

                            "updated\_by", "updated\_at"

                        \]

                    }

                }

            },

            headers=self.headers

        )

        return response.json()

    def get\_usage\_stats(self, module\_name):

        """Step 9: Get module usage stats."""

        response \= requests.post(

            f"{self.base\_url}/v2/module-usage-stats",

            json={"module": module\_name},

            headers=self.headers

        )

        return response.json()

    def logout(self):

        """Step 10: Logout."""

        response \= requests.post(

            f"{self.base\_url}/v1/logout",

            headers=self.headers

        )

        return response.json()

\# Usage Example

integration \= SangamCRMIntegration(

    domain="demo.sangamcrm.com",

    username="Admin",

    password="Admin@123"

)

\# Login

if integration.login():

    \# Get metadata

    metadata \= integration.get\_metadata()

    \# Create a lead

    lead \= integration.create\_lead({

        "name": "New Lead",

        "status": "New",

        "phone\_primary": "9825012345"

    })

    \# List leads

    leads \= integration.list\_leads(

        query="leads.status \= 'New'",

        max\_result=10

    )

    \# Get audit trail

    audit \= integration.get\_audit\_trail("Lead", lead\["id"\])

    \# Logout

    integration.logout()

---

## Error Handling Best Practices

### Retry Logic

import time

from requests.adapters import HTTPAdapter

from urllib3.util.retry import Retry

def create\_session\_with\_retries():

    """Create a requests session with retry logic."""

    session \= requests.Session()

    retries \= Retry(

        total=3,

        backoff\_factor=1,

        status\_forcelist=\[500, 502, 503, 504\]

    )

    adapter \= HTTPAdapter(max\_retries=retries)

    session.mount("https://", adapter)

    return session

### Rate Limiting

import time

from functools import wraps

def rate\_limit(calls\_per\_minute=60):

    """Decorator to rate limit API calls."""

    min\_interval \= 60.0 / calls\_per\_minute

    last\_called \= \[0.0\]

    def decorator(func):

        @wraps(func)

        def wrapper(\*args, \*\*kwargs):

            elapsed \= time.time() \- last\_called\[0\]

            left\_to\_wait \= min\_interval \- elapsed

            if left\_to\_wait \> 0:

                time.sleep(left\_to\_wait)

            ret \= func(\*args, \*\*kwargs)

            last\_called\[0\] \= time.time()

            return ret

        return wrapper

    return decorator

@rate\_limit(calls\_per\_minute=60)

def api\_call(crm, endpoint, payload):

    """Make an API call with rate limiting."""

    return requests.post(

        f"{crm.base\_url}{endpoint}",

        json=payload,

        headers=crm.headers

    )

---

## | `10-audit.md` | Change tracking | | `11-module-usage.md` | Usage analytics |

# Client Use Cases

## Leads Not Active / Updated

Identify leads that have not been touched in the last 30, 60, or 90 days using the untouched\_since\_days field on the Lead module. It stores the number of days since a lead was last updated or interacted with.

**Example Request — 30-day untouched leads:**

{

  "rest\_data": {

    "module\_name": "Lead",

    "max\_result": 100,

    "sort": "untouched\_since\_days",

    "order\_by": "DESC",

    "query": "leads.untouched\_since\_days \>= 30",

    "favorite": false,

    "name\_value\_list": {

      "select\_fields": \[

        "id", "name", "status", "phone\_primary", "email\_primary",

        "assigned\_user\_id", "next\_followup\_date",

        "untouched\_since\_days", "updated\_at"

      \]

    }

  }

}

**Example Response (200 OK):**

{

  "status": 200,

  "total\_count": 42,

  "data": \[

    {

      "id": "1a2b3c4d-5e6f-4711-8899-aabbccddeeff",

      "name": "Suresh Mehta",

      "status": "New",

      "phone\_primary": "9998887776",

      "email\_primary": "suresh.mehta@example.com",

      "assigned\_user\_id": "813950f2-a806-46c6-86a7-3f69809c1c06",

      "untouched\_since\_days": 34,

      "updated\_at": "2026-06-30 11:05:00"

    }

  \]

}

60 and 90 day variants use the same request shape with query values `leads.untouched_since_days >= 60` and `leads.untouched_since_days >= 90` respectively. Combine with a status exclusion to focus on still-active leads:

"query": "leads.untouched\_since\_days \>= 30 AND leads.status NOT IN ('Dead', 'Converted')"

## Top Customers by Opportunity Amount

Identify the highest-value customers by sorting Opportunity records on amount descending. Use max\_result to control Top 10 vs. Top 50\.

**Example Request — Top 10 Closed Won opportunities:**

{

  "rest\_data": {

    "module\_name": "Opportunity",

    "max\_result": 10,

    "sort": "amount",

    "order\_by": "DESC",

    "query": "opportunities.sales\_stage \= 'Closed Won'",

    "favorite": false,

    "name\_value\_list": {

      "select\_fields": \[

        "id", "name", "amount", "sales\_stage", "account\_id",

        "assigned\_user\_id", "expected\_closed\_date"

      \]

    }

  }

}

**Example Response (200 OK):**

{

  "status": 200,

  "total\_count": 10,

  "data": \[

    {

      "id": "f0e1d2c3-b4a5-4968-9abc-def012345678",

      "name": "INC200 Fleet Order – City Hospital",

      "amount": "1845000.00",

      "sales\_stage": "Closed Won",

      "account\_id": "4c9b2a10-88aa-4e21-9e77-3af9d2c40012",

      "assigned\_user\_id": "813950f2-a806-46c6-86a7-3f69809c1c06",

      "expected\_closed\_date": "2026-05-15"

    }

  \]

}

| Use Case | max\_result | sort | order\_by | query |
| :---- | :---- | :---- | :---- | :---- |
| Top 10 all opportunities | 10 | amount | DESC | (empty) |
| Top 50 all opportunities | 50 | amount | DESC | (empty) |
| Top 10 Closed Won only | 10 | amount | DESC | opportunities.sales\_stage \= 'Closed Won' |
| Top 10 open deals | 10 | amount | DESC | opportunities.sales\_stage NOT IN ('Closed Won','Closed Lost') |
| Top 10 this year | 10 | amount | DESC | opportunities.created\_at \>= '2025-01-01 00:00:00' |

---

# Contact & Support

**Sangam CRM** Powering Your Customer Relationships

[support@enjayworld.com](mailto:support@enjayworld.com) | [www.sangamcrm.com](http://www.sangamcrm.com)

© 2026 Sangam CRM. All rights reserved.  
