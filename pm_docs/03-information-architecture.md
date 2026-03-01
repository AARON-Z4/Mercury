# Information Architecture

## 1. Overview
This document outlines the hierarchical structure and navigation schema of the Vision-Driven Retail Behavior Analytics SaaS frontend (Next.js dashboard). The goal is to provide a seamless, intuitive experience that progressively reveals complexity, starting with high-level KPIs down to granular session traces and ML insights.

## 2. Sitemap / Navigation Tree

```text
[ Root: / ] Login & Authentication
   ├── [ Dashboard: /dashboard ] (Main Landing View)
   │     ├── Overview KPIs (Daily Footfall, Avg Dwell Time, Top Zone)
   │     ├── Live Trend Graph
   │     └── Zone Distribution Chart
   │
   ├── [ Zones Analytics: /zones ]
   │     ├── Zone Performance Grid
   │     ├── Zone Detail View (Dwell Time Histograms)
   │     └── Heatmap Visualization (Static Overlay Concept)
   │
   ├── [ Session Explorer: /sessions ]
   │     ├── Master Session List (Filterable Table)
   │     └── [ Session Detail Modal/Page: /sessions/{id} ]
   │           ├── Sequential Step-by-Step Path
   │           ├── Total Session Duration
   │           └── Appearance Token ID
   │
   ├── [ Insights & ML: /insights ]
   │     ├── Behavior Clusters (Scatter plot or Radar chart)
   │     ├── Archetype Breakdown ("Browsers" vs "Engaged")
   │     └── Anomaly Detection alerts
   │
   └── [ Settings: /settings ]
         ├── Camera/Stream Configurations
         ├── Zone Mapping Editor (future)
         └── API Keys & Integrations
```

## 3. Core Page Content Structures

### 3.1 Dashboard Layout (`/dashboard`)
- **Top Bar:** Date Range Selector, Export Button, Store Location Dropdown.
- **Hero Metrics Row:** 
  - Total Visitors (Big Number)
  - Avg Dwell Time Across Store
  - Most Active Zone
- **Main Content Area:**
  - Standard time-series chart showing footfall by hour.
  - Horizontal bar chart of Dwell Time per Zone.

### 3.2 Zones Page (`/zones`)
- **Filter Bar:** Date Range, Specific Zone multiselect.
- **Content:** Detailed breakdown matrix.
  - Columns: Zone Name | Total Visits | Average Dwell | Bounce Rate | Peak Time
- **Visualization:** A mockup overlay mapping zones against a store floorplan to contextualize spatial data.

### 3.3 Session Explorer (`/sessions`)
- **Search & Filters:** Filter by Min Dwell Time, Zone Visited, Time of Day.
- **Session Table:**
  - Session Hash (Anonymized) | Start Time | End Time | Zones Visited | Total Duration
- **Detail Flyout:**
  - A timeline vertical stepper showing exactly when they entered/exited each zone.

### 3.4 ML Insights (`/insights`)
- **Header:** "Behavioral Archetypes Discovered"
- **Visuals:** A 2D plot mapping `Total Duration` against `Unique Zones Visited` to visually show the K-Means clusters.
- **Text blocks:** Auto-generated summaries (e.g., "Cluster 1 represents 40% of users who only visit the entrance and leave under 2 minutes.")

## 4. User Flow Patterns

1. **The Executive Flow:**
   Log In ➝ View `/dashboard` ➝ Check Top KPIs ➝ Export PDF Report ➝ Log Out.
2. **The Analyst Flow:**
   Log In ➝ Navigate to `/zones` ➝ Identify underperforming zone ➝ Navigate to `/insights` to see if a specific shopper cluster is ignoring that zone.
3. **The Debugging Flow (Technical/Admin):**
   Open `/sessions` ➝ Filter by extremely short durations (< 2s) ➝ Check if tracking IDs are fragmenting unnecessarily.

## 5. UI/UX Principles
- **Clarity over Density:** Do not overwhelm the user with raw database rows; aggregate first, allow drill-downs.
- **Visual Mapping:** Relate tabular data (like zones) to spatial reality as much as possible.
- **Speed:** Ensure that loading aggregate analytics from Supabase returns in under a second; use skeleton loaders while fetching.
