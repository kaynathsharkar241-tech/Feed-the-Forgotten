# Feed the Forgotten
### A Food Donation & Rescue Platform

**Feed the Forgotten** is a social-impact, web-based platform designed to reduce food waste by connecting food donors with individuals and organizations in need of food assistance.

Restaurants, households, bakeries, shops, and event organizers can donate surplus edible food instead of throwing it away. The platform provides an organized system for food donation, requesting, collection, and distribution. It encourages community participation, promotes responsible food management, and helps reduce food insecurity.

## Purpose

The primary purpose of Feed the Forgotten is to minimize food waste and make surplus food accessible to people who need it.

The project aims to:

- Establish a centralized platform where donors can share available surplus food.
- Allow receivers to browse and request available food donations.
- Connect volunteers and charitable organizations with donors and receivers.
- Improve coordination during food collection and distribution.
- Promote social responsibility and community participation.
- Create a more efficient and transparent food donation process.

**Overall Goal:** To ensure that edible surplus food reaches people in need instead of going to waste.

## Main Participants

- **Donors:** Restaurants, households, bakeries, shops, and event organizers that have surplus edible food.
- **Receivers:** Individuals or organizations seeking food assistance.
- **Volunteers:** Community members who can help coordinate food collection and distribution.
- **Charitable Organizations:** Organizations that support food collection and delivery to people in need.

## Project Information

| Item | Details |
|---|---|
| Project Name | Feed the Forgotten |
| Project Type | Food Donation & Rescue Platform |
| Course | CSE327 — Software Engineering |
| Section | 6 |
| Instructor | Mr. AKM Iqtidar Newaz [IqN] |
| Institution | North South University |

## Submitted By

| No. | Name | Student ID |
|---:|---|---|
| 1 | Apurba Karmaker | 2311865042 |
| 2 | Kaynath Sharkar | 2412453642 |
| 3 | Mubasshir Rahaman Siddique Swachcha | 2411397642 |
| 4 | Jasika Howlader | 2421249642 |

## Project Vision

Feed the Forgotten aims to build a community where surplus edible food is shared responsibly and reaches people who need it. By bringing donors, receivers, volunteers, and charitable organizations together on one platform, the project seeks to reduce avoidable food waste and support people experiencing food insecurity.

---

*This repository contains the CSE327 Section 6 Software Engineering project, Feed the Forgotten.*


---

## How to Run

1. Install and start MySQL (for example `brew install mysql` then `brew services start mysql`).
2. Open `config.py` and set your MySQL user and password (default: `root` with no password).
3. In this folder, run:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python init_db.py
python app.py
```

4. Open http://127.0.0.1:5000

Sample logins created by `init_db.py`:

| Role | Email | Password |
|---|---|---|
| Admin | admin@fff.com | admin123 |
| Donor | donor@fff.com | password123 |
| Receiver | receiver@fff.com | password123 |
| Volunteer | volunteer@fff.com | password123 |
| NGO | ngo@fff.com | password123 |

## Design Patterns Used

| Pattern | File | Where it is used |
|---|---|---|
| Singleton | `patterns/singleton_db.py` | `Database` — one shared MySQL connection for the whole app |
| Factory | `patterns/factory_user.py` | `UserFactory` — creates Donor, Receiver, Volunteer, NGO or Admin from the role |
| Builder | `patterns/builder_donation.py` | `DonationBuilder` — builds and checks a donation step by step |
| Facade | `patterns/facade_rescue.py` | `FoodRescueFacade` — the one entry point the pages use (e.g. `approve_request`) |
| Adapter | `patterns/adapter_notify.py` | `EmailAdapter` — lets an email service be used through the same `send()` as in-app notifications |
| Proxy | `patterns/proxy_admin.py` | `AdminServiceProxy` — checks the user is an admin and logs every admin action |
| Decorator | `patterns/decorator_badges.py` | `UrgentBadge`, `VegetarianBadge` — add badges to a donation without changing it |

## Project Structure

```
app.py              All web pages (routes)
config.py           MySQL settings
schema.sql          Database tables
init_db.py          Creates the database and sample data
services.py         Small services, one per table (used only by the Facade)
patterns/           The 7 design patterns
templates/          HTML pages (Bootstrap)
```
