# Pricing bug register

| Ticket | Side | Cause | Fix | Proving test |
|---|---|---|---|---|
| T1 | Client/API contract | Browser sent `start` while the endpoint contract requires `start_hour`. | `buildQuoteUrl()` now sends `start_hour`; endpoint reads the same key. | `test_buildQuoteUrl_follows_the_API_start_hour_contract` |
| T2 | Client | Quote helper read `total_amount`, but API returns `total`. | `quoteSummary()` now reads `quote.total`. | `test_quoteSummary_reads_total_not_an_undefined_property` |
| T3 | Server | Peak predicate used `hour > 18`, excluding 18:00. | Changed to `hour >= 18`. | `test_pricing_peak_hour_starts_at_six` |
| T4 | Server | Closing check used `start_hour + hours >= 22`, rejecting a booking that ends exactly at 22:00. | Changed to `> 22`; valid latest one-hour slot is 21:00–22:00. | `test_pricing_nine_pm_one_hour_is_valid` |
| T5 | Server | GST conversion truncated decimal values instead of rounding .5 up. | Use Decimal with `ROUND_HALF_UP`. | `test_pricing_gst_rounds_half_up` |
| T6 | Client | `toISOString()` formats UTC date, which can be yesterday/tomorrow relative to India. | Format date parts explicitly in `Asia/Kolkata`. | `test_todayISO_uses_Indian_calendar_date_across_UTC_midnight` |

The API contract remains the source of truth; the client and server were aligned to it.
