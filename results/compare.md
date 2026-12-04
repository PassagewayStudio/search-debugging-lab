# Vector vs keyword vs hybrid (top 3 titles each)

| Query | Vector only | Keyword only (BM25) | Hybrid (RRF) | Best top result | Why (one sentence) |
|---|---|---|---|---|---|
| why is the sky blue _(natural-language question)_ | 1. Sky<br>2. Blue<br>3. Rainbow | 1. Sky<br>2. Rainbow<br>3. Uranos | 1. Sky<br>2. Rainbow<br>3. Blue | Vector only | vector or hybrid, BM25 drifts to Uranos |
| largest desert on earth _(short factual)_ | 1. Atacama Desert<br>2. Great Barrier Reef<br>3. United Arab Emirates | 1. Atacama Desert<br>2. Western Sahara<br>3. Rajasthan | 1. Atacama Desert<br>2. Western Sahara<br>3. Rajasthan | BM25 or RRF | Both kept results on deserts, vector drifted off topic  |
| photosynthesis _(single exact keyword)_ | 1. Photosynthesis<br>2. Chlorophyll<br>3. Carbon dioxide | 1. Photosynthesis<br>2. Leaf<br>3. Chalk | 1. Photosynthesis<br>2. Chlorophyll<br>3. Leaf | RRF | tie on #1, BM25 adds chalk, hybrid avoids it|
| how do airplanes stay in the air _(paraphrase (words differ from the article))_ | 1. Helicopter<br>2. Airport<br>3. Fixed-wing aircraft | 1. Helicopter<br>2. Air space<br>3. Wright brothers | 1. Helicopter<br>2. Air space<br>3. Fixed-wing aircraft | Bm25 | no method got a good #1, suggests dataset may lack a lift or airplane article |
| Treaty of Versailles _(named entity)_ | 1. Treaty of Versailles<br>2. Allies of World War II<br>3. Nazi Germany | 1. Treaty of Versailles<br>2. Hague Convention<br>3. Geneva Conventions | 1. Treaty of Versailles<br>2. Hague Convention<br>3. Allies of World War II | Vector | same #1, vectors follow-ups are historically related |
