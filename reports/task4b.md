# Task 4b reduced grid

## Config status

1 of 30 configs complete. Completion requires a saved exact-solve record and every requested seed and pipeline. Smoke-test rows count toward completion.

`c1_10_0_1_w_B4.json`

## Gaps as a percentage of z_disc

Each row uses the smallest multiplier with a proven feasible ground state for all five instances. Percentages use each instance’s own z_disc. Seed percentages are averaged within instance, then defined instance means receive equal weight.

| B | Penalty | Multiplier | Solver | Pipeline | G_disc (%) | G_pen (%) | G_solv (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | slack | None established |  |  |  |  |  |
| 2 | unbalanced | None established |  |  |  |  |  |
| 3 | slack | None established |  |  |  |  |  |
| 3 | unbalanced | None established |  |  |  |  |  |
| 4 | slack | None established |  |  |  |  |  |
| 4 | unbalanced | None established |  |  |  |  |  |
| 5 | slack | None established |  |  |  |  |  |
| 5 | unbalanced | None established |  |  |  |  |  |
| 6 | slack | None established |  |  |  |  |  |
| 6 | unbalanced | None established |  |  |  |  |  |

## Ten-unit results

Ground-state counts cover distinct instances with saved runs in each row. An exact solve without a proof counts as unproven. G_disc and G_pen use one observation per instance. Solver-dependent gaps use one observation per defined instance–seed pair. The intervals are two-sided 95% Student t intervals at the stated observation level. A singleton has a mean and a blank interval. Feasibility rate is the mean fraction of feasible samples per seed. The last column counts instance–seed pairs with no feasible sample.

| B | Penalty | Multiplier | Solver | Pipeline | Feasible | Infeasible | Unproven | G_disc mean | 95% CI | n | G_pen mean | 95% CI | n | G_solv mean | 95% CI | n | z_S − z_disc mean | 95% CI | n | E_S − E_Q mean | 95% CI | n | Mean feasibility rate | Seeds with no feasible sample |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3 | slack | 8 | SA | +ED | 0 | 1 | 0 | 3181.603 |  | 1 |  |  | 0 |  |  | 0 | 108210.9 | [97479.07, 118942.8] | 3 | 109797.3 | [99065.47, 120529.2] | 3 | 0.06666667 | 0 |
| 3 | slack | 8 | SA | raw | 0 | 1 | 0 | 3181.603 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 453865.6 | [426950.3, 480780.9] | 3 | 0 | 3 |
| 3 | slack | 8 | SB | +ED | 0 | 1 | 0 | 3181.603 |  | 1 |  |  | 0 |  |  | 0 | 107908.3 | [104237.6, 111579] | 3 | 109494.7 | [105824, 113165.4] | 3 | 0.1145833 | 0 |
| 3 | slack | 8 | SB | raw | 0 | 1 | 0 | 3181.603 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 3.174272e+07 | [3.147468e+07, 3.201076e+07] | 3 | 0 | 3 |
| 3 | slack | 512 | SA | +ED | 1 | 0 | 0 | 3181.603 |  | 1 | 0 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 0 | 3 |
| 3 | slack | 512 | SA | raw | 1 | 0 | 0 | 3181.603 |  | 1 | 0 |  | 1 |  |  | 0 |  |  | 0 | 972675.5 | [945491.2, 999859.7] | 3 | 0 | 3 |
| 3 | slack | 512 | SB | +ED | 1 | 0 | 0 | 3181.603 |  | 1 | 0 |  | 1 | 111755.7 | [95958.9, 127552.5] | 3 | 111755.7 | [95958.9, 127552.5] | 3 | 111755.7 | [95958.9, 127552.5] | 3 | 0.01822917 | 0 |
| 3 | slack | 512 | SB | raw | 1 | 0 | 0 | 3181.603 |  | 1 | 0 |  | 1 |  |  | 0 |  |  | 0 | 1.99963e+09 | [1.887567e+09, 2.111693e+09] | 3 | 0 | 3 |
| 3 | unbalanced | 8 | SA | +ED | 0 | 1 | 0 | 3181.603 |  | 1 |  |  | 0 |  |  | 0 | 99613.53 | [32946.45, 166280.6] | 2 | 100541.8 | [23084.31, 177999.3] | 2 | 0.006666667 | 1 |
| 3 | unbalanced | 8 | SA | raw | 0 | 1 | 0 | 3181.603 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 345538.1 | [301588.4, 389487.9] | 3 | 0 | 3 |
| 3 | unbalanced | 8 | SB | +ED | 0 | 1 | 0 | 3181.603 |  | 1 |  |  | 0 |  |  | 0 | 112108.3 |  | 1 | 111963.4 |  | 1 | 0.002604167 | 2 |
| 3 | unbalanced | 8 | SB | raw | 0 | 1 | 0 | 3181.603 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 5366276 | [5147261, 5585292] | 3 | 0 | 3 |
| 3 | unbalanced | 512 | SA | +ED | 1 | 0 | 0 | 3181.603 |  | 1 | 10029.24 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 0 | 3 |
| 3 | unbalanced | 512 | SA | raw | 1 | 0 | 0 | 3181.603 |  | 1 | 10029.24 |  | 1 |  |  | 0 |  |  | 0 | 1162554 | [1116164, 1208943] | 3 | 0 | 3 |
| 3 | unbalanced | 512 | SB | +ED | 1 | 0 | 0 | 3181.603 |  | 1 | 10029.24 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 0 | 3 |
| 3 | unbalanced | 512 | SB | raw | 1 | 0 | 0 | 3181.603 |  | 1 | 10029.24 |  | 1 |  |  | 0 |  |  | 0 | 3.148149e+08 | [2.975804e+08, 3.320495e+08] | 3 | 0 | 3 |
| 4 | slack | 1 | SA | +ED | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 | 121243.9 | [119483.7, 123004] | 10 | 124041.3 | [122281.1, 125801.4] | 10 | 0.905 | 0 |
| 4 | slack | 1 | SA | raw | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 252036 | [246594.2, 257477.8] | 10 | 0 | 10 |
| 4 | slack | 8 | SA | +ED | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 | 106601 | [103636.3, 109565.6] | 10 | 107370.8 | [104406.2, 110335.5] | 10 | 0.03 | 0 |
| 4 | slack | 8 | SA | raw | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 547727.3 | [541248.2, 554206.3] | 10 | 0 | 10 |
| 4 | slack | 8 | SB | +ED | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 | 115637.2 | [108440.1, 122834.4] | 3 | 116407.1 | [109209.9, 123604.2] | 3 | 0.1640625 | 0 |
| 4 | slack | 8 | SB | raw | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 8.427627e+07 | [7.931855e+07, 8.923399e+07] | 3 | 0 | 3 |
| 4 | slack | 64 | SA | +ED | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 |  |  | 0 | 0 | 10 |
| 4 | slack | 64 | SA | raw | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 931070.8 | [892508.4, 969633.3] | 10 | 0 | 10 |
| 4 | slack | 512 | SA | +ED | 1 | 0 | 0 | 1413.379 |  | 1 | 0 |  | 1 | 111643.9 | [91282.99, 132004.7] | 2 | 111643.9 | [91282.99, 132004.7] | 2 | 111643.9 | [91282.99, 132004.7] | 2 | 0.002 | 8 |
| 4 | slack | 512 | SA | raw | 1 | 0 | 0 | 1413.379 |  | 1 | 0 |  | 1 |  |  | 0 |  |  | 0 | 1088715 | [1056454, 1120976] | 10 | 0 | 10 |
| 4 | slack | 512 | SB | +ED | 1 | 0 | 0 | 1413.379 |  | 1 | 0 |  | 1 | 113925.9 | [107439.9, 120412] | 3 | 113925.9 | [107439.9, 120412] | 3 | 113925.9 | [107439.9, 120412] | 3 | 0.08854167 | 0 |
| 4 | slack | 512 | SB | raw | 1 | 0 | 0 | 1413.379 |  | 1 | 0 |  | 1 |  |  | 0 |  |  | 0 | 5.270858e+09 | [5.047884e+09, 5.493832e+09] | 3 | 0 | 3 |
| 4 | slack | 4096 | SA | +ED | 1 | 0 | 0 | 1413.379 |  | 1 | 0 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 0 | 10 |
| 4 | slack | 4096 | SA | raw | 1 | 0 | 0 | 1413.379 |  | 1 | 0 |  | 1 |  |  | 0 |  |  | 0 | 1166689 | [1144702, 1188676] | 10 | 0 | 10 |
| 4 | unbalanced | 1 | SA | +ED | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 | 111522.6 | [109784, 113261.1] | 10 | 112803.2 | [111068.3, 114538.1] | 10 | 0.835 | 0 |
| 4 | unbalanced | 1 | SA | raw | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 176003.5 | [171883.2, 180123.8] | 10 | 0 | 10 |
| 4 | unbalanced | 8 | SA | +ED | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 | 104464.5 |  | 1 | 105545.4 |  | 1 | 0.001 | 9 |
| 4 | unbalanced | 8 | SA | raw | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 449913.2 | [427921, 471905.5] | 10 | 0 | 10 |
| 4 | unbalanced | 8 | SB | +ED | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 | 117763.7 | [92122.87, 143404.6] | 2 | 119095.2 | [97101.99, 141088.4] | 2 | 0.005208333 | 1 |
| 4 | unbalanced | 8 | SB | raw | 0 | 1 | 0 | 1413.379 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 1.597742e+07 | [1.536044e+07, 1.659441e+07] | 3 | 0 | 3 |
| 4 | unbalanced | 64 | SA | +ED | 1 | 0 | 0 | 1413.379 |  | 1 | 4462.341 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 0 | 10 |
| 4 | unbalanced | 64 | SA | raw | 1 | 0 | 0 | 1413.379 |  | 1 | 4462.341 |  | 1 |  |  | 0 |  |  | 0 | 921001.8 | [881591.8, 960411.9] | 10 | 0 | 10 |
| 4 | unbalanced | 512 | SA | +ED | 1 | 0 | 0 | 1413.379 |  | 1 | 6122.558 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 0 | 10 |
| 4 | unbalanced | 512 | SA | raw | 1 | 0 | 0 | 1413.379 |  | 1 | 6122.558 |  | 1 |  |  | 0 |  |  | 0 | 1289051 | [1272561, 1305540] | 10 | 0 | 10 |
| 4 | unbalanced | 512 | SB | +ED | 1 | 0 | 0 | 1413.379 |  | 1 | 6122.558 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 0 | 3 |
| 4 | unbalanced | 512 | SB | raw | 1 | 0 | 0 | 1413.379 |  | 1 | 6122.558 |  | 1 |  |  | 0 |  |  | 0 | 9.692793e+08 | [9.034355e+08, 1.035123e+09] | 3 | 0 | 3 |
| 4 | unbalanced | 4096 | SA | +ED | 1 | 0 | 0 | 1413.379 |  | 1 | 7112.731 |  | 1 |  |  | 0 |  |  | 0 |  |  | 0 | 0 | 10 |
| 4 | unbalanced | 4096 | SA | raw | 1 | 0 | 0 | 1413.379 |  | 1 | 7112.731 |  | 1 |  |  | 0 |  |  | 0 | 2354537 | [2288874, 2420199] | 10 | 0 | 10 |
