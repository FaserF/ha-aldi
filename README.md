> [!WARNING]
> **DEPRECATED & CONSOLIDATED:** This integration has been merged into **[FaserF/ha-grocery-hub](https://github.com/FaserF/ha-grocery-hub)** (unified Grocery Hub & simulated digital *Bl�tterkatalog* for REWE, EDEKA/Netto, Lidl + Lidl Plus, ALDI Nord/S�d, Norma & PENNY).
> Existing configuration entries are **automatically migrated and disabled** on startup by `grocery_hub`. Please install **Grocery Hub** instead.

<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=03a9f4&height=200&section=header&text=ALDI/Hofer%20Weekly%20Offers&fontSize=44&fontColor=ffffff&fontAlignY=40&desc=Home%20Assistant%20custom%20component%20to%20track%20weekly%20offers%2C%20upcoming%20deals%2C%20and%20preview%20fly...&descAlignY=68&descSize=18" alt="ALDI/Hofer Weekly Offers Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# ALDI/Hofer Weekly Offers

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/ha-aldi/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/ha-aldi/actions/workflows/ci.yml)
[![Downloads (Current release)](https://img.shields.io/github/downloads/FaserF/ha-aldi/latest/aldi.zip?label=Downloads%20(Current%20release)&style=flat-square)](https://github.com/FaserF/ha-aldi/releases)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/ha-aldi?style=flat-square)](https://github.com/FaserF/ha-aldi/releases)
[![License](https://img.shields.io/github/license/FaserF/ha-aldi.svg?style=flat-square)](LICENSE)
[![Home Assistant Marketplace (fka HACS)](https://img.shields.io/badge/HA-Marketplace-blue.svg?style=flat-square)](https://my.home-assistant.io/redirect/marketplace_repository/?repository=FaserF/ha-aldi&category=integration)
[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aldi)
[![Documentation](https://img.shields.io/badge/docs-Astro_Starlight-blue.svg?style=flat-square)](https://faserf.github.io/ha-aldi/)
<!-- ha-marketplace:exclude-end -->

Home Assistant custom component to track weekly offers, upcoming deals, and preview flyers from Hofer, ALDI SÜD & ALDI NORD without web scraping.

## 🧭 Quick Links

| | | | |
| :--- | :--- | :--- | :--- |
| [📖 Docs](https://faserf.github.io/ha-aldi/) | [✨ Features](#-features) | [📦 Installation](#-installation) | [🐛 Issues](https://github.com/FaserF/ha-aldi/issues) |
| [🏠 All HA Projects](https://fabiseitz.de/ha) | [🤝 Contributing](#-contributing) | [❤️ Support](#-support-this-project) | [📄 License](#-license) |
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Documentation & Guides

> Browse the interactive documentation UI at **[https://faserf.github.io/ha-aldi/](https://faserf.github.io/ha-aldi/)** — featuring full-text search, dark/light mode, configuration guides, and FAQ.

[🛡️ Security](https://faserf.github.io/ha-aldi/security/)
<!-- readme:docs-end -->

<!-- readme:custom-start -->
---

## 🧭 Quick Links

| | | | |
| :--- | :--- | :--- | :--- |
| [✨ Features](#-features) | [🌍 Supported Countries](#-supported-countries) | [📦 Installation](#-installation) | [⚙️ Configuration](#-configuration) |
| [🛠️ Options](#-options-flow) | [❌ Unsupported Stores](#-unsupported-stores-aldi-us--trader-joes) | [🧑‍💻 Development](#-development) | [📄 License](#-license) |

### Why use this integration?

Instead of brittle web scraping, this integration uses ALDI's and HOFER's official leaflet backend structures (Publitas for ALDI SÜD, iPaper/Next.js-API for ALDI NORD, AEM/Nuxt for international countries) to fetch high-fidelity weekly offers as structured data.

---

### 🛒 Supermarket Family & Deals Hub

Check out our full collection of Home Assistant supermarket integrations and the multi-store aggregator:

| Repository | Description |
| :--- | :--- |
| 🏷️ [**Grocery Deals (ha-grocery-deals)**](https://github.com/FaserF/ha-grocery-deals) | **Smart multi-store price comparison hub (aggregates all integrations)** |
| 🔴 [**ha-rewe**](https://github.com/FaserF/ha-rewe) | REWE weekly offers, bonus points, coupons & product filters |
| 🟡 [**ha-edeka**](https://github.com/FaserF/ha-edeka) | EDEKA weekly offers, discounts & PAYBACK card |
| 🔵 [**ha-lidl**](https://github.com/FaserF/ha-lidl) | Lidl Plus weekly offers, coupons & digital receipts |
| 🔴 [**ha-norma**](https://github.com/FaserF/ha-norma) | Norma weekly store discounts & flyer offers |
| 🔴 [**ha-penny**](https://github.com/FaserF/ha-penny) | Penny weekly store discounts, coupons & flyer offers |

---

It groups all sensors under a single branded device entity per country, and implements advanced security rules (locks, random jitters, failure backoff) to prevent blocking and keep your connection secure.

---

## ✨ Features

- **🛒 Multi-Week Offers Tracking**:
  - **Offers**: Current week's discounted items count, with attributes containing titles, prices, descriptions, image links, and categories.
  - **Offers Next**: Next week's upcoming deals.
  - **Offers Preview**: Preview week's upcoming deals (2 weeks in advance).

> [!NOTE]
> **Offers Next** and **Offers Preview** count may be `0` or contain very few items (like recipes) during the week. This is because ALDI only publishes/populates the interactive product hotspots on their servers a few days before the respective brochure goes live.

- **🌍 Multi-Country Support**: Supports ALDI and HOFER stores across 6 European countries (see [Supported Countries](#-supported-countries)).
- **🛡️ Rate-Limiting & Anti-Ban Protections**:
  - **First-Fetch Optimisation**: Skips jitter sleep on initial setup so the first refresh completes instantly.
  - **Lock Queueing**: A domain-wide lock ensures concurrent updates run sequentially.
  - **Random Jitter**: Introduces a 5–15 second delay between requests.
  - **Restart-Resistance**: Saves parsed data to HA storage cache to survive reboots without hitting the API.
  - **Dynamic Backoff**: Backs off for up to 24 hours on 403 or 429 errors, and minutes on network failures.
- **⚙️ Device-Based Grouping**:
  - All sensors and buttons are grouped under a main branded ALDI/Hofer device.
  - **Visit Flyer Button**: The device registry provides a dynamic configuration URL that takes you straight to your specific week's online brochure page.
- **🎛️ Manual Force Update**:
  - A **Force Update** button entity allows manually triggering an API update on demand (disabled by default to avoid accidental triggers).
- **🔍 Diagnostic Downloads**:
  - Full support for Home Assistant UI Diagnostics. Download complete configurations with identifiers and session details automatically redacted.

---

## 🌍 Supported Countries

| Country | Brand | Data Source |
| :--- | :--- | :--- |
| 🇩🇪 Germany (ALDI SÜD) | ALDI SÜD | Publitas flipbook API |
| 🇩🇪 Germany (ALDI NORD) | ALDI NORD | iPaper / Next.js API |
| 🇦🇹 Austria | HOFER | Publitas + Nuxt SSR API |
| 🇨🇭 Switzerland | ALDI Suisse | Publitas flipbook API |
| 🇭🇺 Hungary | ALDI Hungary | Publitas + Nuxt SSR API |
| 🇮🇹 Italy | ALDI Italy | Publitas flipbook API |
| 🇸🇮 Slovenia | HOFER Slovenia | Publitas flipbook API |
| 🇺🇸 United States | ALDI US | Instacart Storefront Pro SSR (ZIP code based) |

> [!NOTE]
> For **Austria** and **Hungary**, the integration additionally fetches the full product list from the respective store's Nuxt-rendered web page (e.g. `hofer.at/angebote`), which contains structured price, brand, and product image data not present in the Publitas flipbook.
>
> For the **United States**, the weekly specials and circulars are provided via ALDI US's Instacart Storefront architecture. You will be asked for your 5-digit ZIP code during configuration to load the correct local weekly ad.

---

## ❤️ Support This Project

> I maintain this integration in my **free time alongside my regular job**.
>
> **This project is and will always remain 100% free.**
>
> Donations are completely voluntary — but they help me stay motivated and dedicate more time to maintaining open-source tools!

<div align="center">


</div>

---

## 🔌 Recommended Hardware & Ecosystem Links

| Device / Service | Integration Use Case | Link |
| :--- | :--- | :--- |
| **Home Assistant Green & Official Hardware** | Recommended hardware foundation for local Home Assistant integrations | [Official Device Page →](https://fabiseitz.de/go/ha-hardware) |
| **Home Assistant Connect ZBT-1 (Zigbee / Thread)** | Local Zigbee2MQTT, ZHA & Matter-over-Thread wireless mesh | [Official Device Page →](https://fabiseitz.de/go/ha-zigbee) |

---

<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

This integration is available via the official Home Assistant **Marketplace** (HA 2026.11+) or as a custom repository.

1. Open Marketplace in Home Assistant.
2. Click on the three dots in the top right corner and select **Custom repositories**.
3. Add `FaserF/ha-aldi` with category **Integration**.
4. Search for **"ALDI/Hofer Weekly Offers"**.
5. Install and restart Home Assistant.


### Manual Installation

1. Download the latest release zip file.
2. Extract the `custom_components/aldi` folder into your Home Assistant's `custom_components` directory.
3. Restart Home Assistant.

---
<!-- ha-marketplace:exclude-end -->

## ⚙️ Configuration

1. Navigate to **Settings > Devices & Services** in Home Assistant.
2. Click **Add Integration** and search for **ALDI/Hofer Weekly Offers**.


3. **Step 1 – Select your country / region**:
   - Choose one of the supported countries: Germany, Austria, Switzerland, Hungary, Italy, Slovenia, or United States.
4. **Step 2**:
   - **Germany**: Select region (**ALDI SÜD**, **ALDI NORD**, or **Both**).
   - **United States**: Enter your 5-digit **ZIP Code** (e.g. `60174`).
   - **Other European Countries**: Automatically configured for the national catalog.
5. Submit to create the device and entities.

---

## 🛠️ Options Flow

You can customise integration settings at any time:

1. Go to **Settings > Devices & Services**.
2. Find **ALDI/Hofer Weekly Offers** and click **Configure**.
3. Configure the available options:
   - **Update Interval**: Set the update interval in hours (default is 24 hours, minimum is 1 hour).
   - **Product Filters**: Add keywords to monitor specific products (e.g. `Kaffee`, `Butter`, `Milch`, `Brot`).

### 🔍 Product Filter Sensors

When product filter keywords are configured in the Options Flow, the integration automatically creates dedicated filter sensor entities (`sensor.aldi_<region>_filter_<keyword>`):

- **State**: Displays the best offer price found or `Nicht im Angebot` if no match exists.
- **Attributes**: Includes `on_sale` (boolean), `match_count`, `best_price`, `base_price`, `product_title`, `category`, `valid_until`, `picture_link`, and the list of all matching items (`matches`).
- **Dynamic Cleanup**: Removing a keyword from the options automatically cleans up its sensor entity from the entity registry.

## 🃏 Lovelace Cards

The community has built dedicated cards to display Aldi discounts beautifully in your dashboard.

### Custom Discounts Card

A dedicated Lovelace card maintained by the community:


---

## ℹ️ Technical Differences & Maintenance Scope

> [!IMPORTANT]
> **Primary Maintainer Scope**: The core focus and primary maintenance of this repository is for **ALDI EU (Germany, Austria, Switzerland, Hungary, Italy, Slovenia)**. Support for ALDI US is provided on a best-effort basis for the international community.

### Technical Architecture Comparison:

- **ALDI EU (DE, AT, CH, HU, IT, SI)**: European ALDI & HOFER entities rely on Publitas digital flipbook APIs, Next.js embedded data, and Adobe Experience Manager (AEM) EMEA endpoints (`publish.prod.emea.cms.aldi.cx`). Offers are organized weekly by calendar week (`KW`).
- **ALDI US**: ALDI US operates on an Instacart Storefront Pro infrastructure. Offers are location- and ZIP-dependent, extracted from server-side rendered state (`DocumentCache`).

### Unsupported: Trader Joe's

Although owned by ALDI Nord's owner family, **Trader Joe's** operates independently and uses an "Everyday Low Prices" model. They **do not publish weekly sales or discounts** and do not offer coupons or circular ads.

---

## 🧑‍💻 Development

### Ruff Linter

Ensure formatting and import order matches:

```bash
ruff check . --fix
ruff format .
```

### Type Checking

Ensure all files pass strict type checking:

```bash
mypy .
```

### Testing

To run the automated test suite:

```bash
pytest
```

---

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
<!-- readme:custom-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **ha-aldi** (or add `https://github.com/FaserF/ha-aldi` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`aldi`).

> 💡 **Browse all FaserF Home Assistant integrations & add-ons:** [https://fabiseitz.de/ha](https://fabiseitz.de/ha)

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>

More sponsorship options: [https://fabiseitz.de/sponsor.html](https://fabiseitz.de/sponsor.html)
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤖 Autonomous Agent Commands

Interact with `faserf-hermes-agent[bot]` in issues and pull requests:

- `@faserf-hermes-agent review` — Request an on-demand automated code review.
- `@faserf-hermes-agent resolve` — Request autonomous investigation and bugfix PR generation.
- `@faserf-hermes-agent help` — Display supported commands and capabilities.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/ha-aldi/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
