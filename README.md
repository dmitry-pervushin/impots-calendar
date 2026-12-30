# Impôts Calendar for Home Assistant

A read-only Home Assistant calendar of French personal tax deadlines from [impots.gouv.fr](https://www.impots.gouv.fr/calendrier-fiscal?filter=part).

All events last one whole day. Department-specific filing deadlines are filtered using the French postal code entered in settings. General deadlines (including paper filing and payment methods) remain visible; the integration cannot determine your personal tax liabilities.

## Install

In HACS → Custom repositories, add `https://github.com/dmitry-pervushin/impots-calendar` as **Integration**, then download Impôts Calendar and restart Home Assistant. This repository is not yet included in the default HACS catalog.

Alternatively copy `custom_components/impots_calendar` to `/config/custom_components/impots_calendar` and restart HA.

Open Settings → Devices & services → Add integration → **Impôts Calendar**. Enter:

| Setting | Default | Range |
| --- | --- | --- |
| French postal code | Required | Metropolitan France, Corsica, 971–974, 976 |
| Look ahead | 12 months | 1–36 months |
| Update every | 1 calendar month | 1–12 months, no longer than horizon |

Use Configure to change any setting. Changing settings reloads the integration and fetches fresh data. The postal code is used locally and is not sent to the site. Both Corsican departments use filing zone 20–54. Overseas collectivities outside the supported departments are rejected.

The snapshot covers today (inclusive) to today plus the configured horizon (exclusive). The first fetch is immediate; subsequent website fetches are due after the configured number of calendar months, checked hourly. Failed refreshes retry hourly without replacing stored data. HA marks the calendar unavailable until a refresh succeeds. A successful snapshot and its next refresh date survive restarts. Pages are fetched sequentially, with a 30-second timeout per request.

Only published events are imported. Empty future months remain empty and are checked again at the next refresh. Dates are never inferred from previous years. Event descriptions and titles remain in French. Unknown page structure or unrecognized department restrictions fail the refresh so that potentially incorrect deadlines are not published.

## Développement / Development

```sh
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-test.txt
.venv/bin/pytest
.venv/bin/ruff check .
```

CI runs parser and Home Assistant contract tests, Ruff, hassfest and HACS validation. Before requesting inclusion in the HACS default catalog, complete the [HACS publication requirements](https://www.hacs.xyz/docs/publish/start/), including integration branding and a release. This is an independent project, unaffiliated with DGFiP.

## По-русски

Установите через HACS как пользовательский репозиторий (тип Integration), перезапустите HA и добавьте **Impôts Calendar** в разделе «Устройства и службы». Укажите французский почтовый индекс. По умолчанию загружаются опубликованные события на 12 месяцев вперёд с обновлением раз в календарный месяц. Все события — на целый день. Индекс, горизонт и период обновления можно изменить через «Настроить».
