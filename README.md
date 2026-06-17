# Bin Calendar

Custom Home Assistant integration for Telford & Wrekin bin collections.

This repository contains:

- `custom_components/bincalendar/` - the Home Assistant custom integration
- `assets/bin-icons/` - reference copies of Telford & Wrekin bin icon images
- `assets/guide-pages/` - reference images from the Telford & Wrekin collection guide

## Installation

This integration can be installed as a HACS custom repository.

1. Open HACS in Home Assistant.
2. Open the menu and choose **Custom repositories**.
3. Add this repository URL.
4. Select **Integration** as the category.
5. Download the integration and restart Home Assistant.

After restarting, add the integration from **Settings > Devices & services** and enter your Telford & Wrekin postcode.

## Entities

The integration creates:

- A next collection date sensor.
- A next collection bins sensor.
- Binary sensors for collection today and collection tomorrow.
- Per-bin next and last collection date sensors.

## Assets

The files in `assets/` are included as reference material for dashboards,
documentation, and future development. HACS installs the integration from
`custom_components/bincalendar/`; it does not copy these assets into
Home Assistant's `/config/www` directory.
