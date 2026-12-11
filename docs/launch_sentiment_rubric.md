# Launch sentiment rubric

`scripts/launch_sentiment_classify.py` sends the model this rubric word for word, along with the launch name and each item. Change the rubric only here. The script records a version string with every label, so labels made under different rubric versions are never mixed without anyone noticing.

Rubric version: v1 (2026-12-10)

## Task
Each item is one Reddit post or comment, or one YouTube comment, picked because it mentions a Games Workshop launch. You are told which launch. Label how the writer feels **about that launch**, not about other things in the item.

## Tone (choose exactly one)
- **positive**: the writer likes the launch, is excited by it, praises the models, rules or value, says they bought or will buy it and is happy about that, or defends it against criticism.
- **negative**: the writer dislikes the launch, complains about price, quality, rules or availability, regrets buying, says they are quitting or skipping it, or mocks it.
- **neutral**: questions, news, logistics ("does anyone know when pre-orders open?"), mixed views with no clear lean, jokes with no clear view, or text that is not about the launch.
- Sarcasm counts as what the writer means, not what the words say.
- Complaints about scalpers or stock **with** clear wanting ("sold out in 10 minutes, so annoyed I missed it") are **negative** in tone and also get the availability and intent_to_buy tags.
- When unsure between positive or negative and neutral, choose neutral.

## Topic tags (choose zero or more)
- **price_value**: price, value for money, cost per model, "too expensive", "great deal".
- **model_quality**: how the miniatures, paint or game look, sculpts, detail, paint finish or coverage, video game graphics.
- **rules_game**: rules, balance, points, gameplay, codex content, the edition's mechanics; for the video game, gameplay.
- **availability**: sold out, out of stock, allocation, delays, pre-order problems, website crashes, shipping.
- **intent_to_buy**: says they plan to buy, pre-order or get it ("day one for me", "ordering two").
- **already_bought**: says they have bought, received or used it.
- **regret_quitting**: buyer's remorse, quitting the hobby or game, selling an army, skipping the edition.
- **edition_comparison**: compares with the previous edition, range or product ("better than 9th", "Contrast was better").
- **resale_scalpers**: eBay, resale prices, scalpers, flipping.

## Reason
One short line (under 20 words) saying why, in your own words. Do not copy the item's text.
