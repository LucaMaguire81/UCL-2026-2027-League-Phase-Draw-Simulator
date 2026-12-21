# Simulation statistics

Ran **1000** simulations in **982.4s** (seeds 0 to 7911081 in steps of 7919), about **0.98s** per run.

## Draw

- valid draws: **1000/1000**
- shape invariants (4 home, 4 away, 2 per pot for every club): **1000/1000**

## Calendar (Article 17.02)

- valid calendars: **1000/1000**
- derogations per run: min **21**, max **46**, mean **35.8**, stdev **3.7**

### Derogations by rule

- first-two: 10900 (10.9 per run)
- last-two: 10714 (10.7 per run)
- three-in-a-row: 14218 (14.2 per run)

### Derogations histogram

| derogations | runs |
|---|---|
| 21 | 2 |
| 23 | 1 |
| 26 | 2 |
| 27 | 5 |
| 28 | 14 |
| 29 | 24 |
| 30 | 39 |
| 31 | 38 |
| 32 | 59 |
| 33 | 77 |
| 34 | 82 |
| 35 | 103 |
| 36 | 116 |
| 37 | 95 |
| 38 | 102 |
| 39 | 83 |
| 40 | 51 |
| 41 | 55 |
| 42 | 29 |
| 43 | 13 |
| 44 | 7 |
| 46 | 3 |

### Clubs most often outside the rule

- Lille: 1053 (1.05 per run)
- Bayern Munich: 1043 (1.04 per run)
- Galatasaray: 1040 (1.04 per run)
- Fenerbahçe: 1039 (1.04 per run)
- Sporting CP: 1036 (1.04 per run)

## Pairings

- distinct pairings seen: **591/630**
- mean per pairing: **228.6**, stdev **71.2**, max **448**
- chi-square vs uniform: **13956.3** on **629** degrees of freedom (22.19 per degree)
- p-value (Wilson-Hilferty approximation): **0.000**, so the observed spread is unlikely under a uniform draw

### Coverage (how often each of the 630 possible pairs appeared)

| times drawn | pairs |
|---|---|
| 0 (never) | 39 |
| 1-4 | 0 |
| 5-9 | 0 |
| 10-14 | 0 |
| 15+ | 591 |

### Ten most frequent pairings

| pairing | times |
|---|---|
| Arsenal vs Atlético Madrid | 448 |
| Inter Milan vs Villarreal | 425 |
| Atlético Madrid vs Manchester City | 420 |
| Barcelona vs Liverpool | 412 |
| Atlético Madrid vs Liverpool | 402 |
| Bayern Munich vs Villarreal | 399 |
| Arsenal vs Barcelona | 398 |
| Aston Villa vs Bayern Munich | 398 |
| Barcelona vs Manchester City | 395 |
| Paris Saint-Germain vs Villarreal | 393 |

### Ten rarest pairings

| pairing | times |
|---|---|
| Real Madrid vs Villarreal | 0 |
| Real Betis vs Villarreal | 0 |
| Real Betis vs Real Madrid | 0 |
| RB Leipzig vs VfB Stuttgart | 0 |
| Porto vs Sporting CP | 0 |
| Napoli vs Roma | 0 |
| Manchester City vs Manchester United | 0 |
| Liverpool vs Manchester United | 0 |
| Liverpool vs Manchester City | 0 |
| Lille vs Paris Saint-Germain | 0 |

## Draw diversity

- distinct full draws: **1000/1000** (**0** repeats)
- pairings never drawn: **39/630**
- opponents each club actually met (out of the 35 other clubs): min **31**, mean **32.8**, max **35**

## Strength of schedule (mean opponent coefficient)

- spread across clubs: stdev **0.71** (the rules keep every schedule almost equally hard)
- correlation between a club's own coefficient and the mean of its opponents: **r = -0.14**

| club | avg opponent | home | away | opponents met |
|---|---|---|---|---|
| Villarreal | 74.8 | 4000 | 4000 | 31 |
| Real Betis | 74.6 | 4000 | 4000 | 31 |
| Barcelona | 74.5 | 4000 | 4000 | 31 |
| Manchester United | 74.5 | 4000 | 4000 | 31 |
| Aston Villa | 74.4 | 4000 | 4000 | 31 |
| Real Madrid | 74.3 | 4000 | 4000 | 31 |
| Atlético Madrid | 74.2 | 4000 | 4000 | 31 |
| Sabah | 74.1 | 4000 | 4000 | 35 |
| Fenerbahçe | 73.9 | 4000 | 4000 | 34 |
| LASK | 73.9 | 4000 | 4000 | 35 |
| Galatasaray | 73.9 | 4000 | 4000 | 34 |
| Viking | 73.9 | 4000 | 4000 | 34 |
| Bodø/Glimt | 73.8 | 4000 | 4000 | 34 |
| AEK Athens | 73.8 | 4000 | 4000 | 35 |
| Liverpool | 73.5 | 4000 | 4000 | 31 |
| Manchester City | 73.4 | 4000 | 4000 | 31 |
| Lens | 73.4 | 4000 | 4000 | 33 |
| Shakhtar Donetsk | 73.4 | 4000 | 4000 | 35 |
| Porto | 73.4 | 4000 | 4000 | 34 |
| Slovan Bratislava | 73.4 | 4000 | 4000 | 35 |
| Arsenal | 73.3 | 4000 | 4000 | 31 |
| Club Brugge | 73.3 | 4000 | 4000 | 35 |
| Como | 73.3 | 4000 | 4000 | 32 |
| Feyenoord | 73.2 | 4000 | 4000 | 34 |
| Lille | 73.2 | 4000 | 4000 | 33 |
| Sporting CP | 73.2 | 4000 | 4000 | 34 |
| PSV Eindhoven | 73.2 | 4000 | 4000 | 34 |
| Slavia Prague | 73.1 | 4000 | 4000 | 35 |
| Paris Saint-Germain | 73.1 | 4000 | 4000 | 33 |
| Napoli | 73.0 | 4000 | 4000 | 32 |
| Inter Milan | 72.7 | 4000 | 4000 | 32 |
| Roma | 72.6 | 4000 | 4000 | 32 |
| VfB Stuttgart | 72.4 | 4000 | 4000 | 32 |
| Bayern Munich | 72.1 | 4000 | 4000 | 32 |
| Borussia Dortmund | 72.1 | 4000 | 4000 | 32 |
| RB Leipzig | 72.0 | 4000 | 4000 | 32 |

## Associations

| association pairing | times |
|---|---|
| ENG vs ESP | 7948 |
| ENG vs GER | 5389 |
| ENG vs ITA | 5345 |
| ESP vs ITA | 5308 |
| ESP vs GER | 5269 |
| ESP vs FRA | 3998 |
| GER vs ITA | 3888 |
| ENG vs FRA | 3870 |
| FRA vs GER | 2841 |
| FRA vs ITA | 2839 |
| ENG vs POR | 2822 |
| ENG vs NED | 2488 |

## Associations faced (total times)

| association | times |
|---|---|
| ENG | 40000 |
| ESP | 40000 |
| ITA | 32000 |
| GER | 32000 |
| FRA | 24000 |
| NED | 16000 |
| POR | 16000 |
| TUR | 16000 |
| NOR | 16000 |
| GRE | 8000 |
| AUT | 8000 |
| CZE | 8000 |
| SVK | 8000 |
| BEL | 8000 |
| AZE | 8000 |
| UKR | 8000 |

The full association-by-association matrix is in `statistics.json`.
