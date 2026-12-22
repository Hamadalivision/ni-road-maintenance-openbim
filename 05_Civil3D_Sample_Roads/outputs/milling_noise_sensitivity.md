# Milling and noise-floor sensitivity (70 overlay samples, mid width, base rule)

Check: base-rule factor recomputed here vs published, max abs difference 0.074 (floor redrawn with a new seed).

## Geometry factor (overlay tonnes / length x width x depth), median by road type

|                                |   dual |   motorway |   roundabout_slip |   single |   all (median) | all (IQR)   |
|:-------------------------------|-------:|-----------:|------------------:|---------:|---------------:|:------------|
| factor | no milling (base)     |  1.101 |      1.106 |             1.215 |    1.148 |          1.135 | 1.080-1.214 |
| factor | milling up to 20 mm   |  1.054 |      1.053 |             1.135 |    1.094 |          1.076 | 1.032-1.135 |
| factor | milling up to 40 mm   |  1.029 |      1.028 |             1.071 |    1.046 |          1.034 | 1.013-1.093 |
| factor | cut = fill (balanced) |  1.028 |      1.027 |             1.058 |    1.039 |          1.033 | 1.021-1.055 |
| factor | iid floor             |  1.113 |      1.114 |             1.249 |    1.208 |          1.154 | 1.097-1.252 |

## Median planing depth (mm, average over the carriageway) and noise floors (mm)

|                                    |   median |
|:-----------------------------------|---------:|
| planing_mm | no milling (base)     |      0   |
| floor_mm | no milling (base)       |      2   |
| planing_mm | milling up to 20 mm   |      2.6 |
| floor_mm | milling up to 20 mm     |      0.5 |
| planing_mm | milling up to 40 mm   |      6.2 |
| floor_mm | milling up to 40 mm     |      0.2 |
| planing_mm | cut = fill (balanced) |      4.4 |
| floor_mm | cut = fill (balanced)   |      0.5 |