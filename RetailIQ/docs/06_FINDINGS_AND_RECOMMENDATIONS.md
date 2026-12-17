# Findings and recommendations

Question: which markets and months contribute most to net booked invoice value (EUR), and where should a commercial manager investigate credits? Coverage 1 Dec 2009 – 9 Dec 2011. Build `00c586d7649e`; every figure is reproduced by the independent SQL check.

## Headline

* Net booked value **€22,045,266.66** = gross €23.75M − credits €1.70M; credit share **7.17%**; **40,077** positive invoices.
* Complete months only (excluding the 9-day December 2011): net €21,539,268, credit share 6.36%.

## Markets

| Market | Net EUR | Share of net | Credit EUR | Credit share | Positive invoices |
|---|---|---|---|---|---|
| United Kingdom | €18,722,862 | 84.9% | €1,475,628 | 7.31% | 36535 |
| EIRE | €704,591 | 3.2% | €56,387 | 7.41% | 626 |
| Netherlands | €635,472 | 2.9% | €6,628 | 1.03% | 228 |
| Germany | €477,205 | 2.2% | €15,170 | 3.08% | 789 |
| France | €372,820 | 1.7% | €33,329 | 8.21% | 622 |
| Australia | €193,394 | 0.9% | €3,295 | 1.68% | 95 |
| Switzerland | €114,863 | 0.5% | €1,491 | 1.28% | 93 |
| Spain | €104,874 | 0.5% | €19,888 | 15.94% | 154 |
| Sweden | €101,176 | 0.5% | €4,763 | 4.50% | 105 |
| Denmark | €74,256 | 0.3% | €4,745 | 6.01% | 43 |

The United Kingdom provides 84.9% of net value. Ireland (EIRE) and the Netherlands lead the other markets; the Netherlands combines high value with a low credit share. The ranking is unchanged from the original baseline.

## Months (EUR and underlying GBP)

| Month | Net EUR | Net GBP | Credit EUR | Positive invoices |
|---|---|---|---|---|
| 2009-12 | €887,634 | £799,847 | €28,617 | 1682 |
| 2010-01 | €706,120 | £624,033 | €32,716 | 1105 |
| 2010-02 | €608,719 | £533,091 | €23,524 | 1202 |
| 2010-03 | €850,080 | £765,849 | €75,408 | 1681 |
| 2010-04 | €737,040 | £644,175 | €42,761 | 1462 |
| 2010-05 | €717,514 | £615,323 | €52,046 | 1500 |
| 2010-06 | €822,226 | £679,787 | €87,370 | 1645 |
| 2010-07 | €740,986 | £619,268 | €37,603 | 1529 |
| 2010-08 | €796,803 | £656,776 | €49,234 | 1425 |
| 2010-09 | €1,013,610 | £853,650 | €83,560 | 1839 |
| 2010-10 | €1,237,442 | £1,084,094 | €93,271 | 2301 |
| 2010-11 | €1,664,759 | £1,422,655 | €55,604 | 2747 |
| 2010-12 | €886,459 | £748,957 | €88,369 | 1559 |
| 2011-01 | €663,226 | £560,000 | €156,213 | 1086 |
| 2011-02 | €588,769 | £498,063 | €30,287 | 1100 |
| 2011-03 | €787,273 | £683,267 | €39,480 | 1454 |
| 2011-04 | €558,903 | £493,207 | €50,721 | 1246 |
| 2011-05 | €824,581 | £723,334 | €53,565 | 1681 |
| 2011-06 | €778,864 | £691,123 | €79,574 | 1533 |
| 2011-07 | €770,588 | £681,300 | €43,086 | 1475 |
| 2011-08 | €792,052 | £693,743 | €62,003 | 1360 |
| 2011-09 | €1,169,868 | £1,019,688 | €44,616 | 1837 |
| 2011-10 | €1,230,847 | £1,070,705 | €96,771 | 2040 |
| 2011-11 | €1,704,906 | £1,461,756 | €55,677 | 2769 |
| 2011-12 (partial) | €505,998 | £433,686 | €240,149 | 819 |

November is the strongest complete month in both years (€1.66M in 2010, €1.70M in 2011). November 2011 vs 2010: EUR +2.4%, GBP +2.7%, so the change is not a currency effect. Two years are not enough to call this a seasonal law. December 2011 covers 9 days (€0.51M) and is excluded from full-month comparisons.

**Rate-driven vs underlying movement.** Same month a year earlier, complete months:

| Month vs a year earlier | Net EUR change | Net GBP change | Rate effect (pp) |
|---|---|---|---|
| 2010-12 | -0.1% | -6.4% | +6.2 |
| 2011-01 | -6.1% | -10.3% | +4.2 |
| 2011-02 | -3.3% | -6.6% | +3.3 |
| 2011-03 | -7.4% | -10.8% | +3.4 |
| 2011-04 | -24.2% | -23.4% | -0.7 |
| 2011-05 | +14.9% | +17.6% | -2.6 |
| 2011-06 | -5.3% | +1.7% | -6.9 |
| 2011-07 | +4.0% | +10.0% | -6.0 |
| 2011-08 | -0.6% | +5.6% | -6.2 |
| 2011-09 | +15.4% | +19.5% | -4.0 |
| 2011-10 | -0.5% | -1.2% | +0.7 |
| 2011-11 | +2.4% | +2.7% | -0.3 |

December 2010 looks flat in EUR (-0.1%) but fell in GBP (-6.4%): the euro weakened against the pound, so the EUR view hid an underlying decline. Read EUR comparisons together with GBP.

**What EUR enables, and its limit.** EUR puts all markets and months on the currency of a euro-based reader. Movements in EUR mix trading with exchange-rate changes, so every comparison is also shown in GBP; the dashboard states the rate effect in percentage points for the selected month against the same month a year earlier.

## Credits

| Line type | Credit lines | Credit EUR | Share of credits |
|---|---|---|---|
| merchandise | 17974 | €839,153 | 49.3% |
| manual | 534 | €487,196 | 28.6% |
| fees_charges | 115 | €333,313 | 19.6% |
| postage_carriage | 238 | €17,650 | 1.0% |
| discount | 168 | €15,401 | 0.9% |
| samples | 99 | €7,033 | 0.4% |
| adjustment | 31 | €2,374 | 0.1% |
| gift_voucher | 1 | €78 | 0.0% |
| test | 4 | €26 | 0.0% |

* About half of credit value is merchandise credit; manual adjustments and marketplace/bank fees (AMAZONFEE, BANK CHARGES) make up most of the rest.
* Two bulk orders credited back within minutes (80,995 and 74,215 units) account for €290k (17% of credits) and explain the 32.2% credit share of the partial December 2011.
* Spain: 15.94% on €125k gross (€20k credits), 11.42% for Jan–Nov 2011.
* Singapore, Hong Kong and Norway show very high shares, mostly from fee and manual lines on small bases.

## Recommendations

| # | Metric and comparison | Action | Owner | Evidence still needed |
|---|---|---|---|---|
| 1 | UK manual credits (€366k) vs merchandise credits | Ask finance for the reason behind each large 'Manual' credit note; separate genuine refunds from corrections | Commercial manager with finance | Reason codes for manual credits |
| 2 | UK marketplace and bank fees (€333k) | Report fees as cost, not returns; check fee terms per marketplace | Commercial manager | Marketplace fee contracts and settlement data |
| 3 | Two bulk reversals (€290k) | Confirm they were order-entry errors; exclude such pairs from return-rate KPIs | Operations | Order-entry logs |
| 4 | Ireland and Netherlands net value and credit share vs other non-UK markets | Assess as next markets for commercial review | Commercial manager | Margin, shipping cost and current demand by market |
| 5 | Spain credit share (15.94% full, 11.42% Jan–Nov 2011) | Review its credit invoices individually before any policy change | Commercial manager | Return reasons for Spanish orders |

Not supported by this evidence: profit, cash collected, verified returns, causes of the patterns, and anything about today's market.
