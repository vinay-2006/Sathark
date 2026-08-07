# Sathark Civic Hub

IMPORTANT:

Read the below PRD Summary completely before generating any code.
======================================================== USER ROLES ======================================================== Implement three role-based interfaces: 1. Citizen (User) - Register complaints - Submit SOS requests - Track complaint status - View complaint history - Receive notifications - Manage profile 2. Officer - View assigned incidents - Update complaint status - View complaint details - View uploaded evidence - Access AI-generated summaries - View analytics - Manage assigned work 3. Administrator - Dashboard overview - Manage users - Manage officers - Manage departments - View reports - View analytics - System settings - Audit logs ======================================================== PAGES ======================================================== • Landing Page • Login • Register • Citizen Dashboard • Officer Dashboard • Administrator Dashboard • Complaint Registration • SOS Registration • Complaint Tracking • Complaint Details • Incident Management • Analytics Dashboard • Notifications • Reports • User Management • Officer Management • Department Management • Profile • Settings • Audit Logs • 404 Page ======================================================== LANDING PAGE ======================================================== Include: • Hero Section • Features • AI Features • Emergency Section • Statistics • About • Contact • Footer • Login Button • Register Button • SOS Button ======================================================== CITIZEN FEATURES ======================================================== Dashboard should include: • Welcome Card • Complaint Statistics • Recent Complaints • Notifications • Quick Actions • AI Suggestions Quick Actions: • Register Complaint • Register SOS • Track Complaint • Complaint History • View Profile ======================================================== COMPLAINT REGISTRATION ======================================================== Allow users to: • Enter complaint description • Upload images • Record voice • Select location on map • Choose language • Preview complaint before submission Complaint Categories: • Roads • Garbage • Drainage • Water Supply • Electricity • Streetlights • Public Safety • Disaster • Others ======================================================== SOS MODULE ======================================================== Emergency reporting interface: • Hold-to-confirm button • Voice recording • Image upload • Location picker • Emergency type selection Emergency Types: • Fire • Flood • Accident • Building Collapse • Electrical Hazard ======================================================== COMPLAINT TRACKING ======================================================== Display: • Complaint ID • Status • Priority • Assigned Department • Assigned Officer • Timeline • Uploaded Evidence • AI Summary Status Flow: New ↓ Under Review ↓ Assigned ↓ In Progress ↓ Resolved ↓ Closed ======================================================== OFFICER DASHBOARD ======================================================== Display: • Assigned Complaints • Emergency Queue • Recent Updates • Heat Map • Performance Metrics • Notifications Officer Actions: • View Complaint • Update Status • Add Remarks • View Evidence • View AI Summary ======================================================== ADMIN DASHBOARD ======================================================== Display: • Total Complaints • Open Complaints • Resolved Complaints • Emergency Incidents • Active Officers • Department Performance • Analytics Charts • Recent Activity ======================================================== MAP MODULE ======================================================== Use OpenStreetMap with Leaflet. Include: • Complaint markers • Emergency markers • Heatmap • Filters • Location picker ======================================================== ANALYTICS ======================================================== Display interactive charts: • Complaint Trends • Resolution Rate • Department Performance • Complaint Categories • Priority Distribution • Monthly Reports • Emergency Statistics ======================================================== NOTIFICATIONS ======================================================== Notification Center with: • Unread badge • Toast notifications • Notification history • Status updates ======================================================== REPORTS ======================================================== Reports page should support: • Date filters • Department filters • Priority filters • Status filters Export buttons: • PDF • CSV • Excel ======================================================== PROFILE ======================================================== Display: • Profile Photo • Name • Email • Phone • Role • Department Allow: • Edit profile • Change password • Change theme • Change language ======================================================== SEARCH ======================================================== Global search for: • Complaints • Incidents • Users • Departments ======================================================== AI FEATURES (Frontend UI) ======================================================== Create UI flows for: • AI Complaint Categorization • AI Priority Prediction • AI Complaint Summary • Duplicate Complaint Detection • AI Image Analysis • Speech-to-Text • Translation • Explainable AI Panel



Every module, workflow, feature, role, permission, dashboard, AI capability, and screen described in the PRD must be implemented.

Do not skip any functionality.

Use the attached logo everywhere instead of the default Lovable branding.

The final application should feel like a production-ready government SaaS platform rather than an AI-generated template.

BUILD A COMPLETE PRODUCTION-GRADE FULL-STACK WEB APPLICATION CALLED:

SATHARK

Tagline:
"Smarter Grievances. Smarter Governance"

========================================================
IMPORTANT BRANDING RULES
========================================================

1. Replace ALL Lovable branding.
2. Remove Lovable logo completely.
3. Use the uploaded logo image everywhere:
   - Favicon
   - Browser tab icon
   - Login page logo
   - Sidebar logo
   - Navbar logo
   - Splash screen
   - Loading screen
4. Application name everywhere:
   SATHARK
5. Subtitle everywhere:
   Smarter Grievances. Smarter Governance

========================================================
PROJECT DESCRIPTION
========================================================

Build a modern AI-powered Smart Civic Complaint & Emergency Incident Management Platform.

This should NOT look like an AI-generated website.

The website should look like a real production government SaaS platform similar to:

- Microsoft Admin
- Atlassian
- Linear
- Vercel Dashboard
- Modern Government Smart City Portal

Everything should be polished, premium, realistic, and production-ready.

========================================================
TECH STACK
========================================================

Frontend:
- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- React Router
- React Query
- Framer Motion
- Recharts
- Leaflet
- OpenStreetMap
- Lucide Icons

Backend Architecture:
- FastAPI compatible
- JWT Authentication
- REST APIs
- Modular architecture

Database:
- PostgreSQL
- pgvector support

========================================================
THEME
========================================================

Design Style:
- Glassmorphism
- Frosted Glass Cards
- Blur effects
- Soft shadows
- Premium gradients
- Smooth animations
- Rounded corners (18-22px)
- Micro interactions
- Hover effects

Primary Colors:
- Cyan
- Blue
- White
- Slate

Accent Colors:
- Emerald
- Orange
- Red for Emergency

Typography:
- Inter Font

Modes:
- Light Mode
- Dark Mode

Theme switcher required.

========================================================
AUTHENTICATION
========================================================

Implement JWT Authentication.

Implement Role Based Access Control (RBAC).

Three roles:

--------------------------------------------------------
1. USER (CITIZEN)
--------------------------------------------------------

Email:
user@sathark.in

Password:
User@123

Permissions:
✓ Submit complaints
✓ Submit SOS
✓ Track complaints
✓ Notifications
✓ View profile
✓ Complaint history

--------------------------------------------------------
2. OFFICER
--------------------------------------------------------

Email:
officer@sathark.in

Password:
Officer@123

Permissions:
✓ Officer dashboard
✓ Assigned incidents
✓ Incident management
✓ AI summaries
✓ Incident heatmaps
✓ Incident timeline
✓ Analytics
✓ Notifications
✓ Status updates
✓ Evidence review

--------------------------------------------------------
3. ADMINISTRATOR
--------------------------------------------------------

Email:
admin@sathark.in

Password:
Admin@123

Permissions:
✓ Full system access
✓ Manage users
✓ Manage officers
✓ Manage departments
✓ Analytics
✓ Reports
✓ Audit logs
✓ Settings
✓ System configuration
✓ Incident overrides

========================================================
LANDING PAGE
========================================================

Sections:

✓ Hero Section
✓ Animated Background
✓ Navbar
✓ Features
✓ How It Works
✓ AI Features
✓ Emergency Section
✓ Statistics
✓ Testimonials
✓ Contact
✓ Footer

Buttons:

✓ Login
✓ Register
✓ SOS

========================================================
LOGIN PAGE
========================================================

Design:

✓ Glassmorphism
✓ Logo
✓ Tagline
✓ Animation
✓ Remember Me
✓ Forgot Password

========================================================
REGISTER PAGE
========================================================

Fields:

✓ Name
✓ Email
✓ Password
✓ Phone
✓ Address

========================================================
USER DASHBOARD
========================================================

Sections:

✓ Welcome card
✓ Complaint summary
✓ Recent complaints
✓ Notifications
✓ Nearby incidents
✓ AI suggestions
✓ Statistics

Quick Actions:

✓ Register Complaint
✓ SOS
✓ Track Complaint
✓ History
✓ Profile

========================================================
COMPLAINT SUBMISSION MODULE
========================================================

Allow:

✓ Text input
✓ Voice input
✓ Image upload
✓ Multiple images
✓ Interactive map
✓ Location selection
✓ Language selection
✓ AI category prediction
✓ Preview before submit

Complaint Categories:

✓ Roads
✓ Garbage
✓ Drainage
✓ Electricity
✓ Water Leakage
✓ Streetlights
✓ Flood
✓ Fire
✓ Fallen Trees
✓ Public Safety

========================================================
VOICE INPUT
========================================================

Support:

✓ Speech to text
✓ Multiple languages
✓ Real-time transcript

========================================================
MULTILINGUAL SUPPORT
========================================================

Support:

✓ English
✓ Hindi
✓ Telugu
✓ Tamil
✓ Kannada
✓ Malayalam
✓ Marathi
✓ Bengali

Auto Translation to English.

========================================================
IMAGE EVIDENCE
========================================================

Allow:

✓ Upload images
✓ Preview images
✓ AI image analysis
✓ Object detection

Detected classes:

✓ Pothole
✓ Garbage
✓ Flood
✓ Fire
✓ Fallen Tree
✓ Waterlogging

========================================================
SOS MODULE
========================================================

Emergency reporting:

✓ Hold to confirm button (3 sec)
✓ Voice recording
✓ Image upload
✓ Map selection
✓ Emergency categories

Emergency Types:

✓ Flood
✓ Fire
✓ Building Collapse
✓ Accident
✓ Electrical Hazard

Show:

✓ Immediate confirmation
✓ CRITICAL priority badge

========================================================
COMPLAINT TRACKING
========================================================

Show:

✓ Timeline
✓ Current status
✓ Priority
✓ Department
✓ Assigned officer
✓ AI summary
✓ Evidence
✓ Notifications

Statuses:

NEW
UNDER_REVIEW
ASSIGNED
IN_PROGRESS
RESOLVED
CLOSED

========================================================
OFFICER DASHBOARD
========================================================

Sections:

✓ Assigned incidents
✓ Emergency queue
✓ Incident heatmap
✓ Analytics
✓ Incident cards
✓ Filters
✓ Search
✓ Notifications

Officer Functions:

✓ Update status
✓ View evidence
✓ View AI summary
✓ View AI explanation
✓ Merge incidents
✓ Timeline
✓ Assign tasks

========================================================
ADMIN DASHBOARD
========================================================

Sections:

✓ KPIs
✓ Charts
✓ Maps
✓ Reports
✓ Audit Logs
✓ User Management
✓ Department Management
✓ Officer Management
✓ System Health

========================================================
USER MANAGEMENT
========================================================

Admin can:

✓ Create users
✓ Edit users
✓ Disable users
✓ Assign officers
✓ Change roles

========================================================
DEPARTMENTS
========================================================

Seed departments:

✓ Roads
✓ Sanitation
✓ Drainage
✓ Electricity
✓ Disaster Management

========================================================
INCIDENT MANAGEMENT
========================================================

Views:

✓ Cards
✓ Tables
✓ Kanban

Show:

✓ Incident ID
✓ Category
✓ Priority
✓ Status
✓ Department
✓ Officer
✓ Timeline
✓ Evidence
✓ AI summary

========================================================
PRIORITY LEVELS
========================================================

LOW
MEDIUM
HIGH
CRITICAL

========================================================
AI FEATURES
========================================================

Implement UI placeholders and flows for:

✓ AI Translation
✓ AI Categorization
✓ Duplicate Detection
✓ Priority Prediction
✓ AI Summary
✓ Explainable AI
✓ Speech To Text
✓ Vision Analysis
✓ Emergency Detection

Explainable AI factors:

✓ Emergency indicator
✓ Complaint frequency
✓ Vision confidence
✓ Geographic density
✓ Time elapsed
✓ Severity score

========================================================
MAP MODULE
========================================================

Use:

Leaflet + OpenStreetMap

Features:

✓ Marker clusters
✓ Heatmap
✓ Incident markers
✓ Emergency markers
✓ Filters
✓ Location picker

========================================================
NOTIFICATIONS
========================================================

Notification Center:

✓ Real-time notifications
✓ Unread badges
✓ Toast alerts
✓ Notification history

========================================================
ANALYTICS
========================================================

Charts:

✓ Bar
✓ Line
✓ Area
✓ Pie
✓ Donut

Metrics:

✓ Open incidents
✓ Emergency incidents
✓ Resolution rate
✓ Response time
✓ Department workload
✓ Heatmap

========================================================
REPORTS
========================================================

Export:

✓ PDF
✓ CSV
✓ Excel

Filters:

✓ Date
✓ Department
✓ Priority
✓ Status

========================================================
AUDIT LOGS
========================================================

Track:

✓ Login
✓ Complaint submission
✓ Incident merge
✓ Status updates
✓ Assignments
✓ Resolution

========================================================
PROFILE PAGE
========================================================

Fields:

✓ Photo
✓ Name
✓ Email
✓ Phone
✓ Role
✓ Department

Settings:

✓ Password change
✓ Theme
✓ Language

========================================================
SEARCH
========================================================

Global Search:

✓ Complaints
✓ Incidents
✓ Users
✓ Departments
✓ Reports

========================================================
TABLES
========================================================

Features:

✓ Sorting
✓ Filtering
✓ Pagination
✓ Export
✓ Search
✓ Column visibility

========================================================
ANIMATIONS
========================================================

✓ Smooth transitions
✓ Loading skeletons
✓ Fade effects
✓ Hover effects
✓ Button animations
✓ Card animations

========================================================
RESPONSIVE DESIGN
========================================================

Support:

✓ Desktop
✓ Tablet
✓ Mobile

========================================================
SAMPLE DATA
========================================================

Generate:

✓ 100 complaints
✓ 40 incidents
✓ 15 officers
✓ 8 departments
✓ 200 notifications

Create realistic data


========================================================
FINAL REQUIREMENTS
========================================================

1. Every page must be functional.
2. No placeholders.
3. No empty pages.
4. Realistic dashboards.
5. Production quality.
6. Government-grade UI.
7. Premium glassmorphism.
8. Fully responsive.
9. Replace Lovable branding completely.
10. Use uploaded logo as favicon and branding.
11. Generate complete navigation.
12. Generate realistic charts.
13. Generate realistic maps.
14. Generate realistic incidents.
15. Generate role-specific dashboards.
16. Follow Smart City platform standards.
17. Create a real-world SaaS experience.
18. The application should feel ready for deployment and hackathon demonstration.

The application should be frontend-only using mock data.

Simulate authentication for the three roles (User, Officer, Administrator) using the provided sample credentials.

Organize the code so it is easy to connect to a real backend (REST API/FastAPI/Node.js) in the future without changing the UI.

UI Inspiration:

• Linear → Layout, sidebar, navigation, spacing, animations, cards.

• Stripe Dashboard → Analytics, statistics, tables, forms, reports.

• Microsoft Fabric → Enterprise dashboards, charts, data visualization.

• Atlassian Jira → Incident management, complaint workflow, timelines, status badges.

Use these only as design inspiration.

Do not copy their UI.

Create a unique identity for SATHARK with a premium glassmorphism design suitable for a modern Smart City and Government SaaS platform.

This project was built with [Lovable](https://lovable.dev).

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/23507e3c-5e9d-4415-b2d7-396f1a7b13c4).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```
