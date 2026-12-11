# Google Trends export list (launch sentiment)

For each row: open trends.google.com/trends/explore, set **Worldwide**, **Web Search**, **All categories**, choose **Custom time range** with the From and To dates, enter the terms (one per box, as written), then use the download arrow on the **Interest over time** chart. Save as `data/private/launch_sentiment/trends/<file name>`. Google gives weekly values for ranges like these.

`warhammer` is in every set as a common anchor, so the exports can be put on one scale.

| File name | Terms | From | To |
|---|---|---|---|
| leviathan_2023.csv | warhammer 40k leviathan, 10th edition, warhammer | 2022-10-15 | 2023-09-16 |
| skaventide_2024.csv | skaventide, age of sigmar 4th edition, warhammer | 2023-11-04 | 2024-10-05 |
| saturnine_2025.csv | horus heresy saturnine, horus heresy 3rd edition, warhammer | 2024-11-16 | 2025-10-18 |
| armageddon_2026.csv | warhammer 40k armageddon, 11th edition, warhammer | 2025-10-11 | 2026-09-12 |
| codex_orks_2026.csv | ork codex, warhammer | 2025-12-27 | 2026-11-28 |
| codex_sm_2026.csv | space marine codex, warhammer | 2026-01-24 | 2026-12-09 |
| codex_custodes_2026.csv | custodes codex, warhammer | 2026-02-07 | 2026-12-09 |
| tone_pro_2026.csv | tone pro, citadel paint, warhammer | 2026-02-14 | 2026-12-09 |
| kt_armageddon_2026.csv | kill team armageddon, kill team, warhammer | 2026-04-11 | 2026-12-09 |
| contrast_2019.csv | contrast paint, citadel contrast, warhammer | 2018-10-13 | 2019-09-07 |
| space_marine_2_2024.csv | space marine 2, warhammer | 2024-01-11 | 2024-12-02 |

From starts 6 months before the BEFORE window, so each export has its own baseline. The 2026 sets end on 9 Dec 2026, because their AFTER windows aren't over yet.
